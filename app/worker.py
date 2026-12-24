"""Cloud worker: runs background/scheduled work server-side, independent of the phone.

The worker runs inside the web process (Render free tier has no separate worker
service), persists a heartbeat in SQLite, and recovers checkpointed tasks after a
restart. It never depends on a client connection or a powered-on phone.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import platform
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .config import Settings
from .store import Store
from .utils import new_id, now_iso

if TYPE_CHECKING:  # pragma: no cover
    from .orchestrator import Orchestrator

logger = logging.getLogger(__name__)


class CloudWorker:
    def __init__(
        self,
        *,
        store: Store,
        orchestrator: "Orchestrator",
        settings: Settings,
        version: str = "",
        heartbeat_interval: float | None = None,
    ):
        self.store = store
        self.orchestrator = orchestrator
        self.settings = settings
        self.version = version
        self.interval = max(float(heartbeat_interval or settings.worker_heartbeat_seconds), 1.0)
        self.worker_id = (
            os.getenv("RENDER_INSTANCE_ID", "").strip()
            or os.getenv("OFFICE_WORKER_ID", "").strip()
            or new_id("wrk_")
        )
        self.started_at = ""
        self.last_recovery: dict[str, Any] = {}
        self._task: asyncio.Task | None = None
        self.orchestrator.worker_id = self.worker_id

    @property
    def running(self) -> bool:
        return bool(self._task and not self._task.done())

    async def start(self) -> dict[str, Any]:
        if not self.settings.worker_enabled:
            interrupted = self.store.mark_interrupted_tasks()
            self.last_recovery = {
                "at": now_iso(),
                "worker_id": self.worker_id,
                "total": interrupted,
                "resumed": [],
                "failed": [],
                "disabled": True,
            }
            self.store.set_worker_state(
                worker_id=self.worker_id,
                status="disabled",
                pid=os.getpid(),
                version=self.version,
                started_at="",
                heartbeat_at="",
                last_recovery_json=json.dumps(self.last_recovery, ensure_ascii=False),
            )
            logger.info("Cloud worker disabled by configuration")
            return self.status()
        self.started_at = now_iso()
        self.store.set_worker_state(
            worker_id=self.worker_id,
            status="starting",
            pid=os.getpid(),
            version=self.version,
            started_at=self.started_at,
            heartbeat_at=self.started_at,
        )
        if self.settings.worker_recover_on_start:
            self.last_recovery = await self.recover()
        self.store.set_worker_state(
            status="online",
            heartbeat_at=now_iso(),
            last_recovery_json=json.dumps(self.last_recovery, ensure_ascii=False),
        )
        if not self.running:
            self._task = asyncio.create_task(self._heartbeat_loop())
        logger.info(
            "Cloud worker started | id=%s interval=%ss resumed=%s",
            self.worker_id,
            self.interval,
            len(self.last_recovery.get("resumed", [])),
        )
        return self.status()

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
            self._task = None
        try:
            self.store.set_worker_state(status="offline", heartbeat_at=now_iso())
        except Exception:  # noqa: BLE001 - shutdown must not raise
            logger.exception("Could not persist worker offline state")

    async def _heartbeat_loop(self) -> None:
        while True:
            try:
                self.store.set_worker_state(status="online", heartbeat_at=now_iso())
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001 - heartbeat must keep running
                logger.exception("Worker heartbeat failed")
            await asyncio.sleep(self.interval)

    async def recover(self) -> dict[str, Any]:
        """Resume every task left queued/running by a previous process.

        Tasks with a checkpoint continue after the last completed step. Tasks
        without a checkpoint are safely re-planned from scratch. A task that
        exceeds ``worker_max_resumes`` is failed honestly instead of looping.
        """
        incomplete = self.store.list_incomplete_tasks()
        resumed: list[str] = []
        failed: list[dict[str, str]] = []
        for task in incomplete:
            task_id = task["id"]
            checkpoint = self.store.get_checkpoint(task_id)
            if checkpoint:
                attempts = self.store.bump_checkpoint_resumes(task_id)
                if attempts > self.settings.worker_max_resumes:
                    message = (
                        "این کار پس از چند ری‌استارت پی‌درپی به پایان نرسید و "
                        "برای جلوگیری از حلقهٔ بی‌پایان متوقف شد."
                    )
                    self.store.update_task(
                        task_id,
                        status="failed",
                        error=message,
                        finished_at=now_iso(),
                    )
                    self.store.clear_checkpoint(task_id)
                    failed.append({"task_id": task_id, "error": message})
                    continue
            self.orchestrator.resume(task_id)
            resumed.append(task_id)
        self.last_recovery = {
            "at": now_iso(),
            "worker_id": self.worker_id,
            "total": len(incomplete),
            "resumed": resumed,
            "failed": failed,
        }
        if incomplete:
            logger.info(
                "Worker recovery: %s resumed, %s failed", len(resumed), len(failed)
            )
        return self.last_recovery

    def status(self) -> dict[str, Any]:
        state = self.store.get_worker_state()
        online = self.running
        heartbeat_at = state.get("heartbeat_at", "")
        heartbeat_fresh = False
        parsed = _parse_iso(heartbeat_at)
        if parsed and online:
            heartbeat_fresh = datetime.now(timezone.utc) - parsed <= timedelta(
                seconds=self.interval * 3
            )
        return {
            "enabled": bool(self.settings.worker_enabled),
            "online": online,
            "status": "online" if online else ("disabled" if not self.settings.worker_enabled else "offline"),
            "worker_id": self.worker_id,
            "pid": os.getpid(),
            "version": self.version,
            "started_at": self.started_at or state.get("started_at", ""),
            "heartbeat_at": heartbeat_at,
            "heartbeat_fresh": heartbeat_fresh,
            "heartbeat_interval_seconds": self.interval,
            "checkpointed_tasks": self.store.count_checkpoints("active"),
            "max_resumes": self.settings.worker_max_resumes,
            "last_recovery": self.last_recovery or state.get("last_recovery", {}),
            "independent_of_client": True,
            "note": (
                "کارهای پس‌زمینه و زمان‌بندی‌شده در سرور اجرا می‌شوند و به روشن بودن گوشی "
                "یا اتصال مرورگر وابسته نیستند."
            ),
        }


def deployment_report(
    settings: Settings,
    store: Store,
    worker_status: dict[str, Any],
    *,
    app_version: str,
    media_status: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Honest runtime/storage report, including Render free-tier limitations."""
    on_render = bool(
        os.getenv("RENDER") or os.getenv("RENDER_SERVICE_ID") or os.getenv("RENDER_SERVICE_NAME")
    )
    persistent = bool(settings.persistent_disk_path)
    db_path = Path(settings.db_path)
    db_size = db_path.stat().st_size if db_path.exists() else 0
    worker_online = bool(worker_status.get("online"))

    limitations: list[dict[str, str]] = []
    limitations.append(
        {
            "code": "free_tier_sleep",
            "severity": "high" if on_render else "info",
            "message": (
                "در پلن رایگان Render سرویس پس از حدود ۱۵ دقیقه بی‌فعالیتی به خواب می‌رود. "
                "در زمان خواب، کارگر پس‌زمینه و زمان‌بندی‌ها اجرا نمی‌شوند تا اولین درخواست بعدی "
                "سرویس را بیدار کند."
            ),
        }
    )
    if persistent:
        storage_message = (
            f"دیسک پایدار در «{settings.persistent_disk_path}» تنظیم شده است؛ "
            "فایل SQLite در ری‌استارت باقی می‌ماند."
        )
        storage_severity = "info"
    else:
        storage_message = (
            "دیسک پایدار تنظیم نشده است. روی پلن رایگان Render فایل‌سیستم موقتی است و "
            "فایل SQLite (data/office.db) با هر ری‌استارت یا دیپلوی پاک می‌شود؛ "
            "در این حالت checkpointها، تاریخچهٔ گفتگوها و حافظهٔ کارمندان از دست می‌رود."
        )
        storage_severity = "critical" if on_render else "high"
    limitations.append(
        {"code": "ephemeral_disk", "severity": storage_severity, "message": storage_message}
    )
    limitations.append(
        {
            "code": "restart_recovery",
            "severity": "info",
            "message": (
                "کارهای نیمه‌تمام بعد از هر گام در SQLite checkpoint می‌شوند و پس از ری‌استارت "
                "از همان‌جا ادامه می‌یابند، اما فقط اگر فایل دیتابیس باقی مانده باشد."
            ),
        }
    )
    limitations.append(
        {
            "code": "at_least_once_steps",
            "severity": "info",
            "message": (
                "checkpoint پس از پایان هر گام نوشته می‌شود؛ گامی که وسط اجرا قطع شود ممکن است "
                "یک‌بار دیگر اجرا شود (at-least-once)."
            ),
        }
    )
    limitations.append(
        {
            "code": "in_process_worker",
            "severity": "info",
            "message": (
                "کارگر پس‌زمینه داخل همان پروسهٔ وب اجرا می‌شود؛ روی پلن رایگان Render "
                "سرویس جداگانه‌ای برای worker وجود ندارد و خواب سرویس، worker را هم متوقف می‌کند."
            ),
        }
    )
    limitations.append(
        {
            "code": "sqlite_single_instance",
            "severity": "info",
            "message": (
                "SQLite برای یک نمونهٔ واحد مناسب است؛ اجرای هم‌زمان چند نمونه روی یک فایل "
                "مشترک توصیه نمی‌شود."
            ),
        }
    )
    media = media_status or {}
    studio = media.get("studio") or {}
    limitations.append(
        {
            "code": "media_worker_in_process",
            "severity": "high" if on_render and not persistent else "info",
            "message": (
                "کارگر رسانه (ساخت ویدیو و صف انتشار) داخل همان پروسهٔ وب اجرا می‌شود. "
                "خواب سرویس Render، ساخت ویدیو را هم متوقف می‌کند و پس از بیدار شدن "
                "از آخرین مرحلهٔ checkpoint ادامه می‌یابد."
            ),
        }
    )
    if not studio.get("ffmpeg"):
        limitations.append(
            {
                "code": "ffmpeg_missing",
                "severity": "high",
                "message": (
                    "FFmpeg روی این سرور پیدا نشد؛ ساخت MP4 شکست می‌خورد. "
                    "Dockerfile بستهٔ ffmpeg را نصب می‌کند."
                ),
            }
        )
    limitations.append(
        {
            "code": "gpu_text_to_video_unavailable",
            "severity": "info",
            "message": (
                "مدل GPU متن‌به‌ویدیو در این پروژه استفاده نمی‌شود؛ ویدیو از ترکیب "
                "تصاویر صحنهٔ تولیدشده، گفتار Edge-TTS و FFmpeg ساخته می‌شود."
            ),
        }
    )
    limitations.append(
        {
            "code": "publish_requires_composio",
            "severity": "info",
            "message": (
                "صف انتشار فقط با COMPOSIO_API_KEY و اتصال واقعی حساب هر شبکه اجرا می‌شود؛ "
                "در غیر این صورت کارها با وضعیت blocked می‌مانند و هرگز published گزارش نمی‌شوند."
            ),
        }
    )
    if not persistent:
        limitations.append(
            {
                "code": "video_storage_ephemeral",
                "severity": "critical" if on_render else "high",
                "message": (
                    "فایل‌های MP4 در data/videos ذخیره می‌شوند. بدون دیسک پایدار، "
                    "با ری‌استارت Render از بین می‌روند؛ متادیتای job در SQLite می‌ماند "
                    "اما فایل قابل دانلود نخواهد بود."
                ),
            }
        )

    return {
        "platform": "render" if on_render else "local",
        "service_id": os.getenv("RENDER_SERVICE_ID", ""),
        "service_name": os.getenv("RENDER_SERVICE_NAME", ""),
        "instance_id": os.getenv("RENDER_INSTANCE_ID", ""),
        "app_version": app_version,
        "python": platform.python_version(),
        "worker_online": worker_online,
        "storage": {
            "engine": "sqlite",
            "path": str(db_path),
            "size_bytes": db_size,
            "ephemeral": not persistent,
            "persistent_disk": persistent,
            "persistent_disk_path": settings.persistent_disk_path,
            "tables": {
                "tasks": store.count_tasks(),
                "checkpoints": store.count_checkpoints(),
                "conversations": store.count_conversations(),
                "video_jobs": store.count_video_jobs(),
                "publish_jobs": store.count_publish_jobs(),
            },
        },
        "worker": worker_status,
        "media_worker": media_status or {},
        "capabilities": _capabilities(
            settings, worker_status, on_render, persistent, media_status or {}
        ),
        "limitations": limitations,
        "checked_at": now_iso(),
    }


def _capabilities(
    settings: Settings,
    worker_status: dict[str, Any],
    on_render: bool,
    persistent: bool,
    media_status: dict[str, Any],
) -> list[dict[str, str]]:
    """Classify each feature from live configuration, never from guesses."""
    worker_online = bool(worker_status.get("online"))
    worker_enabled = bool(settings.worker_enabled)
    studio = media_status.get("studio") or {}
    ffmpeg = bool(studio.get("ffmpeg"))
    edge_tts = bool(studio.get("edge_tts"))
    video_enabled = bool(settings.video_enabled)
    publishing = media_status.get("publishing") or {}
    publish_ready = bool(publishing.get("configured"))

    def item(name: str, status: str, detail: str) -> dict[str, str]:
        return {"name": name, "status": status, "detail": detail}

    return [
        item("fastapi_api", "REAL", "FastAPI app serves the UI and all /api routes."),
        item("sqlite_store", "REAL", "Tasks, steps, schedules, memory and checkpoints persist in SQLite."),
        item(
            "cloud_worker",
            "REAL" if worker_online else ("DISABLED" if not worker_enabled else "WAITING"),
            "Background tasks run in the server process, not on the phone.",
        ),
        item(
            "scheduler",
            "REAL" if worker_online else ("DISABLED" if not worker_enabled else "WAITING"),
            "Scheduled jobs tick server-side and survive client disconnects.",
        ),
        item(
            "checkpoint_recovery",
            "REAL" if worker_enabled else "DISABLED",
            "Each finished step is checkpointed in SQLite and resumed after a restart.",
        ),
        item(
            "persistent_storage",
            "REAL" if persistent else "DISABLED",
            "Requires a mounted persistent disk; otherwise SQLite is lost on restart.",
        ),
        item(
            "jobs_while_service_asleep",
            "PARTIAL" if on_render and not persistent else "REAL",
            (
                "Render free tier sleeps after inactivity; jobs resume on the next request."
                if on_render
                else "No platform sleep on this host."
            ),
        ),
        item(
            "groq_voice",
            "REAL" if settings.groq_api_key else "DISABLED",
            "Voice transcription uses Groq Whisper when GROQ_API_KEY is set.",
        ),
        item(
            "mobilerun",
            "REAL" if settings.mobilerun_api_key else "DISABLED",
            "Cloud phone control requires MOBILERUN_API_KEY.",
        ),
        item(
            "composio",
            "REAL" if settings.composio_api_key else "DISABLED",
            "Toolkit actions require COMPOSIO_API_KEY and connected accounts.",
        ),
        item(
            "self_healing",
            "REAL" if settings.self_heal_enabled else "DISABLED",
            "Self-healing runs tests before any auto-fix is published.",
        ),
        item(
            "video_pipeline",
            (
                "DISABLED"
                if not video_enabled
                else ("REAL" if ffmpeg else "PARTIAL")
            ),
            (
                "FFmpeg + Edge-TTS + generated scene images composition."
                if ffmpeg
                else "Script and images work, but FFmpeg is missing so no MP4 can be produced."
            ),
        ),
        item(
            "video_ffmpeg",
            "REAL" if ffmpeg else "DISABLED",
            f"FFmpeg binary: {settings.video_ffmpeg_bin}.",
        ),
        item(
            "video_edge_tts",
            "REAL" if edge_tts else "DISABLED",
            "Edge-TTS narration; without it videos are produced silently.",
        ),
        item(
            "gpu_text_to_video",
            "DISABLED",
            "No GPU text-to-video model is used; this pipeline composes scene images instead.",
        ),
        item(
            "publishing_queue",
            (
                "DISABLED"
                if not settings.publish_enabled
                else ("REAL" if publish_ready else "PARTIAL")
            ),
            (
                "Persistent queue verifies Composio credentials before executing."
                if publish_ready
                else "Queue persists, but COMPOSIO_API_KEY is missing so jobs stay blocked."
            ),
        ),
        item(
            "persistent_video_storage",
            "REAL" if persistent else "DISABLED",
            "Videos are stored under the data directory; durable only with a persistent disk.",
        ),
        item(
            "facebook_video_upload",
            "PARTIAL",
            "The Facebook adapter publishes a text post with the title/description; it does not upload the MP4 as native video.",
        ),
        item("office_ui", "REAL", "2D and 3D office UI is served from /static."),
    ]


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
