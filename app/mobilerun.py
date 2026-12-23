from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

import httpx

from .config import Settings

logger = logging.getLogger(__name__)

CONSOLE_URL = "https://cloud.mobilerun.ai"
TERMINAL_STATUSES = {
    "completed",
    "succeeded",
    "success",
    "done",
    "failed",
    "error",
    "cancelled",
    "canceled",
    "timeout",
    "timed_out",
}
READY_STATUSES = {"ready", "online", "idle", "available", "running"}


class MobileRunError(RuntimeError):
    def __init__(self, message: str, *, code: str = "", hint: str = "", status: int | None = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.hint = hint
        self.status = status


class MobileRunClient:
    """Runs tasks on a real phone through the mobilerun v1 REST API."""

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None):
        self.settings = settings
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(45.0, connect=15.0),
            headers={
                "Authorization": f"Bearer {settings.mobilerun_api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        self._status_cache: tuple[float, dict[str, Any]] | None = None
        self.last_task: dict[str, Any] | None = None

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    @property
    def configured(self) -> bool:
        return bool(self.settings.mobilerun_api_key)

    # ------------------------------ HTTP ------------------------------

    async def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        if not self.configured:
            raise MobileRunError(
                "کلید MOBILERUN_API_KEY تنظیم نشده است.",
                code="missing_key",
                hint=f"کلید را از {CONSOLE_URL}/api-keys بگیرید.",
            )
        url = f"{self.settings.mobilerun_base_url}{path}"
        headers = {
            "Authorization": f"Bearer {self.settings.mobilerun_api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        try:
            response = await self._client.request(method, url, json=body, headers=headers)
        except httpx.HTTPError as exc:
            raise MobileRunError(
                "ارتباط با MobileRun برقرار نشد. اتصال شبکه را بررسی کنید.",
                code="network",
            ) from exc
        payload: Any = None
        if response.content:
            try:
                payload = response.json()
            except ValueError:
                payload = response.text[:300]
        if response.status_code >= 400:
            raise self._map_error(response.status_code, payload)
        return payload

    def _map_error(self, status: int, payload: Any) -> MobileRunError:
        message = ""
        if isinstance(payload, dict):
            error = payload.get("error")
            if isinstance(error, dict):
                message = str(error.get("message") or error.get("code") or "")
            elif error:
                message = str(error)
            message = message or str(payload.get("message") or payload.get("detail") or "")
        elif isinstance(payload, str):
            message = payload
        message = message[:300] or f"کد {status}"
        if status in {401, 403}:
            return MobileRunError(
                f"MobileRun این کلید را نپذیرفت (کد {status}): {message}",
                code="auth",
                hint=f"کلید را در {CONSOLE_URL}/api-keys بررسی کنید.",
                status=status,
            )
        if status == 404:
            return MobileRunError(
                f"گوشی یا کار درخواستی در MobileRun پیدا نشد: {message}",
                code="not_found",
                hint="شناسهٔ گوشی را در پنل MobileRun بررسی کنید.",
                status=status,
            )
        return MobileRunError(
            f"MobileRun خطا برگرداند (کد {status}): {message}",
            code="api_error",
            status=status,
        )

    # ------------------------------ devices ------------------------------

    async def list_devices(self) -> list[dict[str, Any]]:
        payload = await self._request("GET", "/devices?pageSize=50")
        items: list[Any] = []
        if isinstance(payload, dict):
            items = payload.get("items") or payload.get("data") or []
        elif isinstance(payload, list):
            items = payload
        devices: list[dict[str, Any]] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            devices.append(
                {
                    "id": str(item.get("id") or item.get("deviceId") or ""),
                    "name": str(item.get("name") or item.get("model") or item.get("id") or "گوشی"),
                    "platform": str(item.get("platform") or item.get("os") or ""),
                    "status": str(item.get("status") or item.get("state") or ""),
                }
            )
        return devices

    async def resolve_device_id(self, device_id: str = "") -> str:
        if device_id:
            return device_id
        if self.settings.mobilerun_device_id:
            return self.settings.mobilerun_device_id
        devices = await self.list_devices()
        if not devices:
            raise MobileRunError(
                "هیچ گوشی‌ای در حساب MobileRun وجود ندارد.",
                code="no_device",
                hint=f"در {CONSOLE_URL} یک گوشی بسازید یا گوشی خودتان را وصل کنید.",
            )
        ready = [d for d in devices if d["status"].lower() in READY_STATUSES]
        return (ready or devices)[0]["id"]

    # ------------------------------ tasks ------------------------------

    async def run_task(
        self,
        task: str,
        *,
        device_id: str = "",
        model: str = "",
        max_steps: int = 0,
        wait_seconds: float | None = None,
    ) -> dict[str, Any]:
        task = (task or "").strip()
        if len(task) < 3:
            raise MobileRunError("متن کار برای گوشی خیلی کوتاه است.", code="invalid_task")
        resolved_device = await self.resolve_device_id(device_id)
        body: dict[str, Any] = {"deviceId": resolved_device, "task": task}
        chosen_model = model or self.settings.mobilerun_model
        if chosen_model:
            body["llmModel"] = chosen_model
        steps = max_steps or self.settings.mobilerun_max_steps
        if steps:
            body["maxSteps"] = int(steps)

        payload = await self._request("POST", "/tasks", body)
        task_id = _task_id(payload)
        if not task_id:
            raise MobileRunError(
                "MobileRun کار را ثبت کرد اما شناسه‌ای برنگرداند.",
                code="no_task_id",
            )
        wait = self.settings.mobilerun_wait_seconds if wait_seconds is None else wait_seconds
        result = {
            "id": task_id,
            "device_id": resolved_device,
            "status": str(_deep_get(payload, "status") or "queued"),
            "succeeded": None,
            "output": "",
            "message": "",
            "waited": 0.0,
        }
        if wait <= 0:
            self.last_task = result
            return result

        deadline = time.monotonic() + wait
        while time.monotonic() < deadline:
            await asyncio.sleep(2.0)
            status_payload = await self.task_status(task_id)
            result.update(
                {
                    "status": str(status_payload.get("status") or result["status"]),
                    "succeeded": status_payload.get("succeeded"),
                    "output": _stringify(status_payload.get("output")),
                    "message": str(status_payload.get("message") or ""),
                    "waited": round(wait - max(0.0, deadline - time.monotonic()), 1),
                }
            )
            if _is_terminal(status_payload):
                break
        self.last_task = result
        return result

    async def task_status(self, task_id: str) -> dict[str, Any]:
        payload = await self._request("GET", f"/tasks/{task_id}/status")
        if isinstance(payload, dict):
            data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
            return {
                "id": task_id,
                "status": str(data.get("status") or ""),
                "succeeded": data.get("succeeded"),
                "output": data.get("output"),
                "message": str(data.get("message") or ""),
            }
        return {"id": task_id, "status": "", "succeeded": None, "output": payload, "message": ""}

    # ------------------------------ status ------------------------------

    async def status(self, force: bool = False) -> dict[str, Any]:
        if not self.configured:
            return {
                "configured": False,
                "reachable": False,
                "devices": [],
                "device_count": 0,
                "default_device_id": self.settings.mobilerun_device_id,
                "model": self.settings.mobilerun_model,
                "error": "",
                "hint": "کلید MOBILERUN_API_KEY را در Secrets تنظیم کنید.",
                "console_url": CONSOLE_URL,
                "last_task": self.last_task,
            }
        if not force and self._status_cache:
            ts, cached = self._status_cache
            if time.monotonic() - ts < 45:
                return cached

        status: dict[str, Any] = {
            "configured": True,
            "reachable": False,
            "devices": [],
            "device_count": 0,
            "default_device_id": self.settings.mobilerun_device_id,
            "model": self.settings.mobilerun_model,
            "error": "",
            "hint": "",
            "console_url": CONSOLE_URL,
            "last_task": self.last_task,
        }
        try:
            devices = await self.list_devices()
            status["reachable"] = True
            status["devices"] = devices
            status["device_count"] = len(devices)
            if not devices:
                status["hint"] = (
                    f"کلید فعال است اما گوشی‌ای ثبت نشده؛ در {CONSOLE_URL} یک گوشی بسازید "
                    "تا کنترل مرورگر، فیسبوک و یوتیوب کار کند."
                )
            elif not status["default_device_id"]:
                ready = [d for d in devices if d["status"].lower() in READY_STATUSES]
                status["default_device_id"] = (ready or devices)[0]["id"]
        except MobileRunError as exc:
            status["error"] = exc.message
            status["hint"] = exc.hint

        self._status_cache = (time.monotonic(), status)
        return status


def _task_id(payload: Any) -> str:
    if isinstance(payload, dict):
        for key in ("id", "taskId", "task_id"):
            if payload.get(key):
                return str(payload[key])
        for key in ("task", "data"):
            nested = payload.get(key)
            if isinstance(nested, dict):
                found = _task_id(nested)
                if found:
                    return found
    return ""


def _deep_get(payload: Any, key: str) -> Any:
    if isinstance(payload, dict):
        if key in payload:
            return payload[key]
        for value in payload.values():
            found = _deep_get(value, key)
            if found is not None:
                return found
    return None


def _is_terminal(payload: dict[str, Any]) -> bool:
    status = str(payload.get("status") or "").lower()
    if status in TERMINAL_STATUSES:
        return True
    return payload.get("succeeded") is True


def _stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    import json

    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        return str(value)
