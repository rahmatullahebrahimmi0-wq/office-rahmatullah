"""Persistent publishing queue for YouTube, Facebook, Telegram and Google Drive.

Every job is persisted in SQLite before execution. A worker picks it up and
verifies real Composio credentials and target configuration *before* calling
the provider. Statuses are explicit: ``queued`` never becomes ``published``
unless the provider call really succeeded.
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any

from .config import Settings
from .store import Store
from .utils import now_iso, truncate

logger = logging.getLogger(__name__)

TARGET_TOOLKITS = {
    "youtube": "youtube",
    "facebook": "facebook",
    "telegram": "telegram",
    "googledrive": "googledrive",
}
TARGET_LABELS = {
    "youtube": "یوتیوب",
    "facebook": "فیسبوک",
    "telegram": "تلگرام",
    "googledrive": "گوگل درایو",
}
TERMINAL_STATUSES = {"published", "failed", "cancelled", "blocked"}
BLOCKED_CODES = {
    "missing_key",
    "not_connected",
    "missing_config",
    "missing_source",
    "video_not_ready",
    "connection_error",
    "unsupported_target",
}


class PublishError(RuntimeError):
    def __init__(self, message: str, *, code: str = "", hint: str = ""):
        super().__init__(message)
        self.message = message
        self.code = code
        self.hint = hint


class PublishingQueue:
    def __init__(self, *, settings: Settings, store: Store, composio: Any):
        self.settings = settings
        self.store = store
        self.composio = composio
        self.worker_id = "inline"
        self.shutting_down = False

    # ----------------------------- public API -----------------------------

    def create_job(
        self,
        *,
        target: str,
        video_job_id: str = "",
        source_path: str = "",
        title: str = "",
        description: str = "",
        privacy: str = "",
        chat_id: str = "",
        page_id: str = "",
        folder_id: str = "",
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        target = (target or "").strip().lower()
        if target not in TARGET_TOOLKITS:
            raise PublishError(
                "مقصد انتشار باید youtube، facebook، telegram یا googledrive باشد.",
                code="unsupported_target",
            )
        resolved_source = (source_path or "").strip()
        if video_job_id:
            video = self.store.get_video_job(video_job_id)
            if not video:
                raise PublishError("ویدیوی درخواستی پیدا نشد.", code="video_not_ready")
            if video["status"] != "completed" or not video["video_path"]:
                raise PublishError(
                    "این ویدیو هنوز کامل نشده است؛ فقط ویدیوی completed قابل انتشار است.",
                    code="video_not_ready",
                )
            resolved_source = resolved_source or video["video_path"]
            title = title or video["title"] or "Office video"
            description = description or video["prompt"]
        return self.store.create_publish_job(
            target=target,
            video_job_id=video_job_id,
            source_path=resolved_source,
            title=title,
            description=description,
            privacy=privacy,
            chat_id=chat_id or self.settings.telegram_chat_id,
            page_id=page_id or self.settings.facebook_page_id,
            folder_id=folder_id or self.settings.drive_archive_folder_id,
            tags=tags,
        )

    async def verify(self, job: dict[str, Any]) -> dict[str, Any]:
        target = job["target"]
        if target not in TARGET_TOOLKITS:
            return _verdict(False, "unsupported_target", "مقصد انتشار پشتیبانی نمی‌شود.")
        if not getattr(self.composio, "configured", False):
            return _verdict(
                False,
                "missing_key",
                "کلید COMPOSIO_API_KEY تنظیم نشده است؛ انتشار انجام نمی‌شود.",
            )
        if target == "telegram" and not (job.get("chat_id") or "").strip():
            return _verdict(
                False,
                "missing_config",
                "برای انتشار در تلگرام، chat_id لازم است (TELEGRAM_CHAT_ID).",
            )
        if target == "facebook" and not (job.get("page_id") or "").strip():
            return _verdict(
                False,
                "missing_config",
                "برای انتشار در فیسبوک، page_id لازم است (FACEBOOK_PAGE_ID).",
            )
        source = (job.get("source_path") or "").strip()
        if source and not _source_allowed(source, self.settings):
            return _verdict(
                False,
                "missing_source",
                "مسیر فایل باید داخل پوشهٔ ویدیو یا فضای کار سرور باشد.",
            )
        if target in {"youtube", "googledrive"}:
            if not source or not Path(source).exists():
                return _verdict(
                    False,
                    "missing_source",
                    "فایل ویدیو برای انتشار در یوتیوب/درایو پیدا نشد.",
                )
        if target in {"telegram", "facebook"} and (job.get("video_job_id") or source):
            if not source or not Path(source).exists():
                return _verdict(
                    False,
                    "missing_source",
                    "فایل ویدیوی این کار پیدا نشد؛ انتشار متوقف شد تا پیام متنی جای ویدیو ارسال نشود.",
                )
        toolkit = TARGET_TOOLKITS[target]
        try:
            connection = await self.composio.get_connection(toolkit)
        except Exception as exc:  # noqa: BLE001 - credential check must be reported
            return _verdict(
                False,
                "connection_error",
                f"بررسی اتصال {TARGET_LABELS[target]} ناموفق بود: {truncate(str(exc), 200)}",
            )
        if connection is None or not getattr(connection, "connected", False):
            return _verdict(
                False,
                "not_connected",
                f"حساب {TARGET_LABELS[target]} در Composio متصل نیست؛ انتشار انجام نشد.",
            )
        return {
            "ok": True,
            "toolkit": toolkit,
            "account_id": getattr(connection, "account_id", ""),
            "label": TARGET_LABELS[target],
        }

    async def run(self, job_id: str) -> dict[str, Any]:
        job = self.store.get_publish_job(job_id)
        if not job:
            return {}
        if job["status"] in TERMINAL_STATUSES:
            return job
        started = time.perf_counter()
        attempts = int(job["attempts"]) + 1
        self.store.update_publish_job(
            job_id,
            status="running",
            attempts=attempts,
            worker_id=self.worker_id,
            started_at=job["started_at"] or now_iso(),
            heartbeat_at=now_iso(),
            last_error="",
        )
        job = self.store.get_publish_job(job_id) or job
        try:
            verification = await self.verify(job)
            if not verification["ok"]:
                code = str(verification.get("code") or "")
                status = "blocked" if code in BLOCKED_CODES else "failed"
                self.store.update_publish_job(
                    job_id,
                    status=status,
                    last_error=str(verification.get("message") or "بررسی اعتبار انجام نشد."),
                    finished_at=now_iso(),
                )
                return self.store.get_publish_job(job_id) or job

            result, slug = await self._execute(job, verification)
            link = _deep_find(result, {"url", "link", "webViewLink", "youtube_url", "permalink"})
            external_id = _deep_find(
                result, {"id", "video_id", "message_id", "file_id", "post_id"}
            )
            payload = {
                "slug": slug,
                "toolkit": verification["toolkit"],
                "account_id": verification.get("account_id", ""),
                "result": result,
                "verified_at": now_iso(),
                "elapsed_ms": int((time.perf_counter() - started) * 1000),
            }
            self.store.update_publish_job(
                job_id,
                status="published",
                link=str(link or ""),
                external_id=str(external_id or ""),
                result_json=json.dumps(payload, ensure_ascii=False),
                last_error="",
                finished_at=now_iso(),
            )
            return self.store.get_publish_job(job_id) or job
        except asyncio.CancelledError:
            if self.shutting_down:
                self.store.update_publish_job(
                    job_id,
                    status="queued",
                    last_error="سرور در حال راه‌اندازی مجدد است؛ انتشار پس از بازگشت ادامه می‌یابد.",
                    started_at="",
                )
            else:
                self.store.update_publish_job(
                    job_id,
                    status="cancelled",
                    last_error="انتشار به‌دست کاربر متوقف شد.",
                    finished_at=now_iso(),
                )
            raise
        except Exception as exc:  # noqa: BLE001 - job must land in an honest state
            logger.exception("Publish job %s failed", job_id)
            self.store.update_publish_job(
                job_id,
                status="failed",
                last_error=truncate(str(getattr(exc, "message", exc)), 800),
                finished_at=now_iso(),
            )
            return self.store.get_publish_job(job_id) or job

    async def _execute(
        self, job: dict[str, Any], verification: dict[str, Any]
    ) -> tuple[Any, str]:
        target = job["target"]
        title = job.get("title") or "Office video"
        description = job.get("description") or ""
        privacy = job.get("privacy") or self.settings.youtube_privacy or "unlisted"
        source = job.get("source_path") or ""
        tags = job.get("tags") or []

        if target == "youtube":
            slug = "YOUTUBE_UPLOAD_VIDEO"
            arguments = {
                "title": title,
                "description": description,
                "tags": tags or ["office", "rahmatullah"],
                "categoryId": "22",
                "privacyStatus": privacy if privacy in {"public", "private", "unlisted"} else "unlisted",
                "videoFilePath": source,
            }
        elif target == "facebook":
            slug = "FACEBOOK_CREATE_POST"
            arguments = {
                "page_id": job.get("page_id") or self.settings.facebook_page_id,
                "message": f"{title}\n\n{description}".strip(),
                "published": True,
            }
            link = job.get("link") or ""
            if link:
                arguments["link"] = link
        elif target == "telegram":
            chat_raw = job.get("chat_id") or self.settings.telegram_chat_id
            try:
                chat_id: int | str = int(str(chat_raw))
            except (TypeError, ValueError):
                chat_id = str(chat_raw)
            if source and Path(source).exists():
                slug = "TELEGRAM_SEND_VIDEO"
                arguments = {
                    "chat_id": chat_id,
                    "video": source,
                    "caption": f"{title}\n\n{description}".strip()[:1000],
                }
            else:
                slug = "TELEGRAM_SEND_MESSAGE"
                arguments = {
                    "chat_id": chat_id,
                    "text": f"{title}\n\n{description}".strip()[:3500],
                }
        else:  # googledrive
            slug = "GOOGLEDRIVE_UPLOAD_FILE"
            arguments = {
                "file_path": source,
                "file_name": f"{title}.mp4",
                "mime_type": "video/mp4",
            }
            folder = job.get("folder_id") or self.settings.drive_archive_folder_id
            if folder:
                arguments["parent_id"] = folder

        result = await self.composio.execute(verification["toolkit"], slug, arguments)
        if isinstance(result, dict) and result.get("successful") is False:
            raise PublishError(
                truncate(str(result.get("error") or "Composio reported a failed action"), 800),
                code="provider_error",
            )
        return result, slug

    def retry(self, job_id: str) -> dict[str, Any] | None:
        job = self.store.get_publish_job(job_id)
        if not job:
            return None
        if job["status"] == "published":
            raise PublishError("این انتشار قبلاً با موفقیت انجام شده است.", code="already_published")
        self.store.update_publish_job(
            job_id,
            status="queued",
            attempts=0,
            last_error="",
            started_at="",
            finished_at="",
        )
        return self.store.get_publish_job(job_id)

    def cancel(self, job_id: str) -> dict[str, Any] | None:
        job = self.store.get_publish_job(job_id)
        if not job:
            return None
        if job["status"] == "published":
            raise PublishError("انتشار انجام‌شده قابل لغو نیست.", code="already_published")
        self.store.update_publish_job(
            job_id, status="cancelled", last_error="لغو شد.", finished_at=now_iso()
        )
        return self.store.get_publish_job(job_id)

    def status(self) -> dict[str, Any]:
        counts = self.store.publish_counts()
        return {
            "enabled": bool(self.settings.publish_enabled),
            "provider": "composio",
            "configured": bool(self.settings.composio_api_key),
            "targets": list(TARGET_TOOLKITS),
            "counts": counts,
            "pending": int(counts.get("queued", 0)) + int(counts.get("running", 0)),
            "independent_of_client": True,
            "note": (
                "هر انتشار پیش از اجرا اتصال واقعی Composio و تنظیمات مقصد را بررسی می‌کند؛ "
                "کار در صف هرگز به‌عنوان completed گزارش نمی‌شود."
            ),
        }


def _verdict(ok: bool, code: str, message: str) -> dict[str, Any]:
    return {"ok": ok, "code": code, "message": message}


def _source_allowed(source: str, settings: Settings) -> bool:
    try:
        resolved = Path(source).resolve()
    except OSError:
        return False
    for root in (settings.videos_dir.resolve(), settings.workspace_dir.resolve()):
        if resolved == root or root in resolved.parents:
            return True
    return False


def _deep_find(data: Any, keys: set[str]) -> Any:
    if isinstance(data, dict):
        for key in keys:
            value = data.get(key)
            if value not in (None, "", [], {}):
                return value
        for value in data.values():
            found = _deep_find(value, keys)
            if found not in (None, "", [], {}):
                return found
    elif isinstance(data, list):
        for item in data:
            found = _deep_find(item, keys)
            if found not in (None, "", [], {}):
                return found
    return None
