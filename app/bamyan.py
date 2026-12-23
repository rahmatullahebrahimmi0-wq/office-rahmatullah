from __future__ import annotations

import asyncio
import logging
import time
from typing import Any
from urllib.parse import quote

import httpx

from .config import Settings

logger = logging.getLogger(__name__)

PUBLISH_TARGETS = ("youtube", "gdrive", "telegram")
READY_STATES = {"done", "completed", "complete", "ready", "finished", "published", "success"}
FAILED_STATES = {"failed", "error", "cancelled", "canceled"}


class BamyanError(RuntimeError):
    def __init__(self, message: str, *, status: int | None = None, raw: str = ""):
        super().__init__(message)
        self.message = message
        self.status = status
        self.raw = raw


class BamyanClient:
    """Client for the user's Bamyan Cinema AI studio (https://bamyancinema.onrender.com)."""

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None):
        self.settings = settings
        self._owns_client = client is None
        headers = {"Accept": "application/json", "User-Agent": "office-rahmatullah/1.0"}
        if settings.bamyan_api_key:
            headers["Authorization"] = f"Bearer {settings.bamyan_api_key}"
        self._client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(settings.bamyan_timeout, connect=20.0),
            headers=headers,
        )
        self._status_cache: tuple[float, dict[str, Any]] | None = None

    @property
    def base_url(self) -> str:
        return self.settings.bamyan_api_url.rstrip("/")

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def _request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        *,
        timeout: float | None = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        try:
            response = await self._client.request(
                method, url, json=body, timeout=timeout or self.settings.bamyan_timeout
            )
        except httpx.HTTPError as exc:
            raise BamyanError(
                "ارتباط با استودیوی بامیان سینما برقرار نشد. "
                "ممکن است سرویس در حالت خواب باشد؛ چند لحظه بعد دوباره تلاش کنید.",
                raw=str(exc),
            ) from exc
        try:
            payload = response.json()
        except ValueError:
            payload = {"raw": response.text[:3000]}
        if response.status_code >= 400:
            detail = ""
            if isinstance(payload, dict):
                detail = str(payload.get("detail") or payload.get("error") or payload)[:300]
            raise BamyanError(
                f"استودیوی بامیان با کد {response.status_code} پاسخ داد: {detail}",
                status=response.status_code,
                raw=str(payload)[:600],
            )
        return payload

    async def health(self) -> dict[str, Any]:
        return await self._request("GET", "/api/health", timeout=20.0)

    async def dashboard(self) -> dict[str, Any]:
        return await self._request("GET", "/api/dashboard", timeout=30.0)

    async def list_projects(self) -> list[dict[str, Any]]:
        payload = await self._request("GET", "/api/projects", timeout=30.0)
        if isinstance(payload, list):
            return [item for item in payload if isinstance(item, dict)]
        if isinstance(payload, dict):
            for key in ("projects", "items", "data"):
                value = payload.get(key)
                if isinstance(value, list):
                    return [item for item in value if isinstance(item, dict)]
        return []

    async def create_project(
        self,
        *,
        prompt: str,
        language: str = "fa",
        aspect: str = "16:9",
        target_seconds: int = 96,
        style: str = "cinematic documentary",
        video_mode: str = "auto",
    ) -> dict[str, Any]:
        payload = {
            "prompt": prompt,
            "language": language,
            "aspect": aspect,
            "target_seconds": min(max(int(target_seconds), 15), 300),
            "style": style,
            "video_mode": video_mode,
        }
        return await self._request("POST", "/api/projects", payload, timeout=60.0)

    async def get_project(self, project_id: str) -> dict[str, Any]:
        payload = await self._request(
            "GET", f"/api/projects/{quote(project_id, safe='')}", timeout=30.0
        )
        return payload if isinstance(payload, dict) else {"raw": payload}

    async def publish(
        self, project_id: str, target: str, body: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if target not in PUBLISH_TARGETS:
            raise BamyanError(
                f"مقصد انتشار «{target}» در استودیو پشتیبانی نمی‌شود. "
                f"مقصدهای مجاز: {', '.join(PUBLISH_TARGETS)}"
            )
        payload = await self._request(
            "POST",
            f"/api/projects/{project_id}/publish/{target}",
            body or {},
            timeout=self.settings.bamyan_timeout,
        )
        return payload if isinstance(payload, dict) else {"raw": payload}

    async def wait_for_project(
        self, project_id: str, *, wait_seconds: int = 0
    ) -> dict[str, Any]:
        deadline = time.monotonic() + max(0, min(wait_seconds, 150))
        last: dict[str, Any] = {}
        while True:
            last = await self.get_project(project_id)
            status = project_status(last)
            if status in READY_STATES or status in FAILED_STATES:
                break
            if time.monotonic() >= deadline:
                last["_timed_out"] = wait_seconds > 0
                break
            await asyncio.sleep(8)
        return last

    async def status(self, force: bool = False) -> dict[str, Any]:
        if not force and self._status_cache:
            ts, cached = self._status_cache
            if time.monotonic() - ts < 45:
                return cached
        result: dict[str, Any] = {
            "configured": True,
            "reachable": False,
            "base_url": self.base_url,
            "version": "",
            "projects": 0,
            "queue": 0,
            "targets": list(PUBLISH_TARGETS),
            "error": "",
        }
        try:
            health = await self.health()
            result["reachable"] = True
            result["version"] = str(health.get("version") or "")
            result["projects"] = int(health.get("projects") or 0)
        except (BamyanError, ValueError) as exc:
            result["error"] = str(exc)[:300]

        if result["reachable"]:
            try:
                dashboard = await self.dashboard()
                result["projects"] = int(
                    dashboard.get("total_projects") or result["projects"]
                )
                queue = dashboard.get("queue")
                result["queue"] = len(queue) if isinstance(queue, list) else 0
            except (BamyanError, ValueError) as exc:
                result["error"] = str(exc)[:300]

        self._status_cache = (time.monotonic(), result)
        return result


def project_id(payload: dict[str, Any]) -> str:
    for keys in (payload, payload.get("project") if isinstance(payload.get("project"), dict) else {}):
        for key in ("id", "pid", "project_id"):
            if isinstance(keys, dict) and keys.get(key) not in (None, ""):
                return str(keys[key])
    found = _find(payload, {"id", "pid", "project_id", "slug"})
    return str(found) if found not in (None, "") else ""


def project_status(payload: dict[str, Any]) -> str:
    project = payload.get("project") if isinstance(payload.get("project"), dict) else payload
    for key in ("status", "state", "phase", "stage"):
        if isinstance(project, dict) and project.get(key):
            return str(project[key]).lower()
    found = _find(payload, {"status", "state", "phase"})
    return str(found or "").lower()


def project_link(payload: dict[str, Any]) -> str:
    project = payload.get("project") if isinstance(payload.get("project"), dict) else payload
    for key in ("link", "url", "video_url", "webViewLink", "youtube_url"):
        if isinstance(project, dict) and project.get(key):
            return str(project[key])
    found = _find(payload, {"link", "video_url", "webViewLink", "youtube_url"})
    return str(found or "")


def project_scenes(payload: dict[str, Any]) -> int:
    project = payload.get("project") if isinstance(payload.get("project"), dict) else payload
    found = project.get("scenes") if isinstance(project, dict) else None
    if isinstance(found, list):
        return len(found)
    found = _find(payload, {"scene_count", "total_scenes"})
    try:
        return int(found or 0)
    except (TypeError, ValueError):
        return 0


def _find(data: Any, keys: set[str]) -> Any:
    if isinstance(data, dict):
        for key in keys:
            value = data.get(key)
            if value not in (None, "", [], {}):
                return value
        for value in data.values():
            found = _find(value, keys)
            if found not in (None, "", [], {}):
                return found
    elif isinstance(data, list):
        for item in data:
            found = _find(item, keys)
            if found not in (None, "", [], {}):
                return found
    return None
