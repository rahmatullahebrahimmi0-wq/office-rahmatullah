"""Media worker: persistent cloud execution for video jobs and publishing.

Runs two independent queues inside the server process:
- video composition (script -> images -> Edge-TTS -> FFmpeg -> MP4)
- publishing (YouTube / Facebook / Telegram / Google Drive)

Both queues are backed by SQLite, recover after a restart, and never depend on
the user's phone or an open browser connection.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any

from .config import Settings
from .publishing import PublishingQueue
from .store import Store
from .utils import new_id, now_iso
from .video_studio import VideoStudio

logger = logging.getLogger(__name__)


class MediaWorker:
    def __init__(
        self,
        *,
        store: Store,
        settings: Settings,
        studio: VideoStudio,
        publishing: PublishingQueue,
        version: str = "",
        interval: float | None = None,
        heartbeat_interval: float | None = None,
    ):
        self.store = store
        self.settings = settings
        self.studio = studio
        self.publishing = publishing
        self.version = version
        self.interval = max(
            float(interval or settings.media_worker_interval), 0.01
        )
        self.heartbeat_interval = max(
            float(heartbeat_interval or settings.media_worker_heartbeat_seconds), 1.0
        )
        self.worker_id = (
            os.getenv("RENDER_INSTANCE_ID", "").strip()
            or os.getenv("OFFICE_MEDIA_WORKER_ID", "").strip()
            or new_id("med_")
        )
        self.studio.worker_id = self.worker_id
        self.publishing.worker_id = self.worker_id
        self.started_at = ""
        self.last_recovery: dict[str, Any] = {}
        self._video_loop_task: asyncio.Task | None = None
        self._publish_loop_task: asyncio.Task | None = None
        self._heartbeat_task: asyncio.Task | None = None
        self._video_tasks: dict[str, asyncio.Task] = {}
        self._publish_tasks: dict[str, asyncio.Task] = {}

    @property
    def enabled(self) -> bool:
        return bool(self.settings.video_enabled or self.settings.publish_enabled)

    @property
    def running(self) -> bool:
        tasks = [self._video_loop_task, self._publish_loop_task]
        return any(task and not task.done() for task in tasks)

    # ----------------------------- lifecycle -----------------------------

    async def start(self) -> dict[str, Any]:
        if self.running:
            return self.status()
        if not self.enabled:
            self.store.set_media_worker_state(
                worker_id=self.worker_id,
                status="disabled",
                pid=os.getpid(),
                version=self.version,
                started_at="",
                heartbeat_at="",
            )
            return self.status()
        self.started_at = now_iso()
        self.store.set_media_worker_state(
            worker_id=self.worker_id,
            status="starting",
            pid=os.getpid(),
            version=self.version,
            started_at=self.started_at,
            heartbeat_at=self.started_at,
        )
        self.last_recovery = await self.recover()
        self.store.set_media_worker_state(
            status="online",
            heartbeat_at=now_iso(),
            last_recovery_json=json.dumps(self.last_recovery, ensure_ascii=False),
        )
        if self.settings.video_enabled and not self._video_loop_task:
            self._video_loop_task = asyncio.create_task(self._video_loop())
        if self.settings.publish_enabled and not self._publish_loop_task:
            self._publish_loop_task = asyncio.create_task(self._publish_loop())
        if not self._heartbeat_task:
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        logger.info(
            "Media worker started | id=%s video=%s publish=%s resumed=%s",
            self.worker_id,
            self.settings.video_enabled,
            self.settings.publish_enabled,
            len(self.last_recovery.get("resumed_video", []))
            + len(self.last_recovery.get("resumed_publish", [])),
        )
        return self.status()

    async def stop(self) -> None:
        self.studio.shutting_down = True
        self.publishing.shutting_down = True
        loops = [self._video_loop_task, self._publish_loop_task, self._heartbeat_task]
        for task in loops:
            if task:
                task.cancel()
        await asyncio.gather(*[task for task in loops if task], return_exceptions=True)
        children = list(self._video_tasks.values()) + list(self._publish_tasks.values())
        for task in children:
            task.cancel()
        if children:
            await asyncio.gather(*children, return_exceptions=True)
        self._video_loop_task = None
        self._publish_loop_task = None
        self._heartbeat_task = None
        self._video_tasks.clear()
        self._publish_tasks.clear()
        self.studio.shutting_down = False
        self.publishing.shutting_down = False
        try:
            self.store.set_media_worker_state(status="offline", heartbeat_at=now_iso())
        except Exception:  # noqa: BLE001 - shutdown must not raise
            logger.exception("Could not persist media worker offline state")

    async def _heartbeat_loop(self) -> None:
        while True:
            try:
                self.store.set_media_worker_state(status="online", heartbeat_at=now_iso())
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001 - heartbeat must keep running
                logger.exception("Media worker heartbeat failed")
            await asyncio.sleep(self.heartbeat_interval)

    async def recover(self) -> dict[str, Any]:
        resumed_video: list[str] = []
        failed_video: list[dict[str, str]] = []
        for job in self.store.list_incomplete_video_jobs():
            attempts = int(job.get("resumed_count", 0))
            if job["status"] == "running":
                attempts = self.store.bump_video_resumes(job["id"])
            if attempts > self.settings.video_max_resumes:
                message = (
                    "ساخت این ویدیو پس از چند ری‌استارت کامل نشد و برای جلوگیری از "
                    "حلقهٔ بی‌پایان متوقف شد."
                )
                self.store.update_video_job(
                    job["id"], status="failed", error=message, finished_at=now_iso()
                )
                failed_video.append({"job_id": job["id"], "error": message})
                continue
            self.store.update_video_job(
                job["id"], status="queued", error="", started_at=""
            )
            resumed_video.append(job["id"])

        resumed_publish: list[str] = []
        failed_publish: list[dict[str, str]] = []
        for job in self.store.list_incomplete_publish_jobs():
            if int(job["attempts"]) >= self.settings.publish_max_attempts:
                message = "این انتشار به سقف تلاش رسید و متوقف شد؛ برای تلاش دوباره retry کنید."
                self.store.update_publish_job(
                    job["id"], status="failed", last_error=message, finished_at=now_iso()
                )
                failed_publish.append({"job_id": job["id"], "error": message})
                continue
            self.store.update_publish_job(
                job["id"], status="queued", last_error="", started_at=""
            )
            resumed_publish.append(job["id"])

        self.last_recovery = {
            "at": now_iso(),
            "worker_id": self.worker_id,
            "resumed_video": resumed_video,
            "failed_video": failed_video,
            "resumed_publish": resumed_publish,
            "failed_publish": failed_publish,
        }
        return self.last_recovery

    # ------------------------------- loops -------------------------------

    async def _video_loop(self) -> None:
        while True:
            if not self.settings.video_enabled:
                await asyncio.sleep(self.interval)
                continue
            job = self.store.next_queued_video_job()
            if not job:
                await asyncio.sleep(self.interval)
                continue
            job_id = job["id"]
            self.store.update_video_job(
                job_id,
                status="running",
                worker_id=self.worker_id,
                heartbeat_at=now_iso(),
            )
            task = asyncio.create_task(self.studio.run(job_id))
            self._video_tasks[job_id] = task
            try:
                await asyncio.gather(task, return_exceptions=True)
            finally:
                self._video_tasks.pop(job_id, None)

    async def _publish_loop(self) -> None:
        while True:
            if not self.settings.publish_enabled:
                await asyncio.sleep(self.interval)
                continue
            job = self.store.next_queued_publish_job()
            if not job:
                await asyncio.sleep(self.interval)
                continue
            job_id = job["id"]
            self.store.update_publish_job(
                job_id,
                status="running",
                worker_id=self.worker_id,
                heartbeat_at=now_iso(),
            )
            task = asyncio.create_task(self.publishing.run(job_id))
            self._publish_tasks[job_id] = task
            try:
                await asyncio.gather(task, return_exceptions=True)
            finally:
                self._publish_tasks.pop(job_id, None)

    # ----------------------------- actions -----------------------------

    def create_video_job(self, **kwargs: Any) -> dict[str, Any]:
        return self.studio.create_job(**kwargs)

    def create_publish_job(self, **kwargs: Any) -> dict[str, Any]:
        return self.publishing.create_job(**kwargs)

    def cancel_video(self, job_id: str) -> dict[str, Any] | None:
        job = self.store.get_video_job(job_id)
        if not job:
            return None
        if job["status"] in {"completed", "failed", "cancelled"}:
            return job
        task = self._video_tasks.get(job_id)
        if task:
            task.cancel()
        self.store.update_video_job(
            job_id,
            status="cancelled",
            error="ساخت ویدیو به‌دست کاربر متوقف شد.",
            finished_at=now_iso(),
        )
        return self.store.get_video_job(job_id)

    def cancel_publish(self, job_id: str) -> dict[str, Any] | None:
        task = self._publish_tasks.get(job_id)
        if task:
            task.cancel()
        return self.publishing.cancel(job_id)

    def retry_publish(self, job_id: str) -> dict[str, Any] | None:
        return self.publishing.retry(job_id)

    # ----------------------------- status -----------------------------

    def status(self) -> dict[str, Any]:
        state = self.store.get_media_worker_state()
        online = self.running
        heartbeat_at = state.get("heartbeat_at", "")
        fresh = False
        parsed = _parse_iso(heartbeat_at)
        if parsed and online:
            fresh = datetime.now(timezone.utc) - parsed <= timedelta(
                seconds=self.heartbeat_interval * 3
            )
        video_counts = self.store.video_counts()
        publish_counts = self.store.publish_counts()
        return {
            "enabled": self.enabled,
            "online": online,
            "status": (
                "online"
                if online
                else ("disabled" if not self.enabled else "offline")
            ),
            "worker_id": self.worker_id,
            "pid": os.getpid(),
            "version": self.version,
            "started_at": self.started_at or state.get("started_at", ""),
            "heartbeat_at": heartbeat_at,
            "heartbeat_fresh": fresh,
            "heartbeat_interval_seconds": self.heartbeat_interval,
            "interval_seconds": self.interval,
            "video": {
                "counts": video_counts,
                "active": len(self._video_tasks),
                "queued": int(video_counts.get("queued", 0)),
                "running": int(video_counts.get("running", 0)),
                "completed": int(video_counts.get("completed", 0)),
                "failed": int(video_counts.get("failed", 0)),
            },
            "publish": {
                "counts": publish_counts,
                "active": len(self._publish_tasks),
                "queued": int(publish_counts.get("queued", 0)),
                "running": int(publish_counts.get("running", 0)),
                "published": int(publish_counts.get("published", 0)),
                "blocked": int(publish_counts.get("blocked", 0)),
                "failed": int(publish_counts.get("failed", 0)),
            },
            "studio": self.studio.capabilities(),
            "publishing": self.publishing.status(),
            "last_recovery": self.last_recovery or state.get("last_recovery", {}),
            "independent_of_client": True,
            "note": (
                "ساخت ویدیو و صف انتشار در سرور اجرا می‌شوند و به روشن بودن گوشی "
                "یا اتصال مرورگر وابسته نیستند."
            ),
        }


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed
