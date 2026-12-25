"""Image batch queue.

Heavy work never runs inside a request handler: ``POST /api/images/batch``
only writes a queued row, and this worker turns it into files one item at a
time. Every finished image is checkpointed in SQLite, so a restart resumes at
the first missing file instead of regenerating the whole batch.

Files land under ``settings.workspace_dir/images/<job_id>/`` and are served by
the existing ``/files`` mount. Provider keys stay in the server process.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from pathlib import Path
from typing import Any

from .config import Settings
from .store import Store
from .utils import new_id, now_iso

logger = logging.getLogger(__name__)

TERMINAL_STATUSES = {"completed", "failed", "cancelled"}
MAX_ITEMS = 24


class ImageQueue:
    def __init__(
        self,
        *,
        store: Store,
        settings: Settings,
        images: Any,
        interval: float = 1.0,
        max_items: int = MAX_ITEMS,
        worker_id: str = "",
    ):
        self.store = store
        self.settings = settings
        self.images = images
        self.interval = max(float(interval), 0.01)
        self.max_items = max(1, int(max_items))
        self.worker_id = worker_id or os.getenv("OFFICE_MEDIA_WORKER_ID", "").strip() or new_id("imgw_")
        self._loop_task: asyncio.Task | None = None
        self._tasks: dict[str, asyncio.Task] = {}
        self.last_recovery: dict[str, Any] = {}

    @property
    def running(self) -> bool:
        return bool(self._loop_task and not self._loop_task.done())

    # ----------------------------- lifecycle -----------------------------

    async def start(self) -> dict[str, Any]:
        if self.running:
            return self.status()
        self.last_recovery = self.recover()
        self._loop_task = asyncio.create_task(self._loop())
        logger.info(
            "Image queue started | id=%s resumed=%s",
            self.worker_id,
            len(self.last_recovery.get("resumed", [])),
        )
        return self.status()

    async def stop(self) -> None:
        for task in list(self._tasks.values()):
            task.cancel()
        self._tasks.clear()
        if self._loop_task:
            self._loop_task.cancel()
            try:
                await self._loop_task
            except asyncio.CancelledError:
                pass
            self._loop_task = None

    def recover(self) -> dict[str, Any]:
        """Put interrupted jobs back in the queue; their files decide where to resume."""
        resumed: list[str] = []
        for job in self.store.list_incomplete_image_jobs():
            self.store.update_image_job(
                job["id"],
                status="queued",
                worker_id="",
                error="",
            )
            self.store.bump_image_resumes(job["id"])
            resumed.append(job["id"])
        return {"resumed": resumed, "at": now_iso()}

    # ------------------------------- queue -------------------------------

    def create_job(
        self,
        prompts: list[str],
        *,
        label: str = "",
        width: int = 1024,
        height: int = 1024,
        meta: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        cleaned = [str(prompt).strip() for prompt in prompts if str(prompt).strip()]
        if not cleaned:
            raise ValueError("حداقل یک پرامپت لازم است")
        if len(cleaned) > self.max_items:
            raise ValueError(f"حداکثر {self.max_items} تصویر در هر کار مجاز است")
        return self.store.create_image_job(
            prompts=cleaned,
            label=label,
            width=min(max(int(width), 64), 2048),
            height=min(max(int(height), 64), 2048),
            meta=meta,
        )

    def cancel(self, job_id: str) -> dict[str, Any] | None:
        job = self.store.get_image_job(job_id)
        if not job:
            return None
        if job["status"] in TERMINAL_STATUSES:
            return job
        task = self._tasks.get(job_id)
        if task:
            task.cancel()
        self.store.update_image_job(
            job_id,
            status="cancelled",
            error="دستهٔ تصاویر به‌دست کاربر متوقف شد.",
            finished_at=now_iso(),
        )
        return self.store.get_image_job(job_id)

    async def _loop(self) -> None:
        while True:
            job = self.store.next_queued_image_job()
            if not job:
                await asyncio.sleep(self.interval)
                continue
            job_id = job["id"]
            self.store.update_image_job(
                job_id,
                status="running",
                worker_id=self.worker_id,
                heartbeat_at=now_iso(),
                started_at=job["started_at"] or now_iso(),
            )
            task = asyncio.create_task(self.run(job_id))
            self._tasks[job_id] = task
            try:
                await asyncio.gather(task, return_exceptions=True)
            finally:
                self._tasks.pop(job_id, None)

    # ------------------------------ execution ------------------------------

    def job_dir(self, job_id: str) -> Path:
        return self.settings.workspace_dir / "images" / job_id

    async def run(self, job_id: str) -> dict[str, Any] | None:
        job = self.store.get_image_job(job_id)
        if not job:
            return None
        directory = self.job_dir(job_id)
        directory.mkdir(parents=True, exist_ok=True)

        files = list(job["files"])
        errors = list(job["errors"])
        completed = len(files)
        failed = len(errors)
        started = time.monotonic()

        for index, prompt in enumerate(job["prompts"]):
            target = directory / f"{index + 1:02d}.png"
            if target.exists() and str(target) in files:
                continue
            try:
                result = await self.images.generate(
                    prompt, width=job["width"], height=job["height"]
                )
                target.write_bytes(result.content)
            except asyncio.CancelledError:
                self.store.update_image_job(
                    job_id,
                    status="cancelled",
                    completed=completed,
                    failed=failed,
                    files_json=json.dumps(files),
                    errors_json=json.dumps(errors, ensure_ascii=False),
                    finished_at=now_iso(),
                )
                raise
            except Exception as error:  # noqa: BLE001 - one bad prompt must not kill the batch
                logger.warning("image batch item failed | job=%s index=%s", job_id, index)
                errors.append(f"{index + 1}: {error}")
                failed += 1
                self.store.update_image_job(
                    job_id,
                    completed=completed,
                    failed=failed,
                    errors_json=json.dumps(errors, ensure_ascii=False),
                    heartbeat_at=now_iso(),
                )
                continue

            files.append(str(target))
            completed += 1
            self.store.update_image_job(
                job_id,
                completed=completed,
                files_json=json.dumps(files),
                heartbeat_at=now_iso(),
                error="",
            )

        status = "completed" if completed else "failed"
        self.store.update_image_job(
            job_id,
            status=status,
            completed=completed,
            failed=failed,
            files_json=json.dumps(files),
            errors_json=json.dumps(errors, ensure_ascii=False),
            error=(
                "بعضی تصاویر ساخته نشدند."
                if failed and completed
                else ("هیچ تصویری ساخته نشد." if failed else "")
            ),
            finished_at=now_iso(),
            duration_ms=int((time.monotonic() - started) * 1000),
        )
        return self.store.get_image_job(job_id)

    # ------------------------------- status -------------------------------

    def status(self) -> dict[str, Any]:
        counts = self.store.image_counts()
        return {
            "running": self.running,
            "worker_id": self.worker_id,
            "max_items": self.max_items,
            "queued": counts.get("queued", 0),
            "running_jobs": counts.get("running", 0),
            "completed": counts.get("completed", 0),
            "failed": counts.get("failed", 0),
            "last_recovery": self.last_recovery,
            "mode": "cloud-queue",
        }
