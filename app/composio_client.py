from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

import httpx

from .config import Settings

logger = logging.getLogger(__name__)

OFFICE_TOOLKITS: dict[str, str] = {
    "googledrive": "گوگل درایو",
    "gmail": "جیمیل",
    "telegram": "تلگرام",
    "github": "گیت‌هاب",
    "youtube": "یوتیوب",
    "facebook": "فیسبوک",
}

DASHBOARD_URL = "https://dashboard.composio.dev"


class ComposioError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        code: str = "",
        hint: str = "",
        raw: str = "",
    ):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.hint = hint
        self.raw = raw


@dataclass
class Connection:
    toolkit: str
    account_id: str = ""
    status: str = ""
    user_id: str = ""
    auth_scheme: str = ""

    @property
    def connected(self) -> bool:
        return bool(self.account_id) and self.status == "ACTIVE"

    def public(self) -> dict[str, Any]:
        return {
            "toolkit": self.toolkit,
            "label": OFFICE_TOOLKITS.get(self.toolkit, self.toolkit),
            "account_id": self.account_id,
            "status": self.status,
            "connected": self.connected,
        }


class ComposioClient:
    """Thin async client for the Composio v3 REST API."""

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None):
        self.settings = settings
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(60.0, connect=15.0),
            headers={
                "x-api-key": settings.composio_api_key,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        self.execution_available: bool | None = None
        self.permission_error = ""
        self.last_error = ""
        self._connections_cache: tuple[float, dict[str, Connection]] | None = None
        self._status_cache: tuple[float, dict[str, Any]] | None = None
        self._resolve_cache: str = ""

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    # --------------------------- low level ---------------------------

    @property
    def configured(self) -> bool:
        return bool(self.settings.composio_api_key)

    async def _request(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> Any:
        if not self.configured:
            raise ComposioError(
                "کلید COMPOSIO_API_KEY تنظیم نشده است. آن را در Secrets یا فایل .env قرار دهید.",
                code="missing_key",
                hint=f"کلید را از {DASHBOARD_URL} بگیرید.",
            )
        url = f"{self.settings.composio_base_url}{path}"
        try:
            response = await self._client.request(method, url, json=body)
        except httpx.HTTPError as exc:
            raise ComposioError(
                "ارتباط با Composio برقرار نشد. اتصال شبکه را بررسی کنید.",
                code="network",
                raw=str(exc),
            ) from exc

        payload: Any
        try:
            payload = response.json()
        except ValueError:
            payload = None

        if response.status_code >= 400:
            raise self._map_error(response.status_code, payload, path)
        return payload

    def _map_error(self, status: int, payload: Any, path: str) -> ComposioError:
        error = payload.get("error") if isinstance(payload, dict) else None
        if isinstance(error, str):
            error = {"message": error}
        error = error or {}
        raw_message = str(error.get("message") or payload or "")[:400]
        slug = str(error.get("slug") or error.get("code") or "")
        err_code = error.get("code")

        if err_code == 812 or "InsufficientPermissions" in slug:
            if "tool_execution" in raw_message:
                message = (
                    "کلید Composio مجوز اجرای ابزارها (tool_execution) را ندارد؛ "
                    "به همین دلیل دستور اجرا نشد."
                )
                self.execution_available = False
                self.permission_error = message
                hint = (
                    "در داشبورد Composio، بخش API Keys، دسترسی tool_execution را روی write قرار دهید. "
                    f"داشبورد: {DASHBOARD_URL}"
                )
                return ComposioError(message, status=status, code="permission", hint=hint, raw=raw_message)
            if "connected_accounts" in raw_message:
                message = (
                    "کلید Composio فقط اجازهٔ خواندن حساب‌های متصل را دارد و نمی‌تواند حساب جدید وصل کند."
                )
                hint = f"دسترسی connected_accounts را در داشبورد Composio روی write بگذارید: {DASHBOARD_URL}"
                return ComposioError(message, status=status, code="permission", hint=hint, raw=raw_message)
            message = "کلید Composio برای این عملیات مجوز کافی ندارد."
            hint = f"دسترسی‌های کلید را در {DASHBOARD_URL} بررسی کنید."
            return ComposioError(message, status=status, code="permission", hint=hint, raw=raw_message)

        if status == 404:
            return ComposioError(
                "ابزار یا حساب درخواستی در Composio پیدا نشد.",
                status=status,
                code="not_found",
                hint="اتصال حساب و نام ابزار را بررسی کنید.",
                raw=raw_message,
            )
        if "connect" in raw_message.lower() and "account" in raw_message.lower():
            return ComposioError(
                "حساب موردنیاز در Composio متصل نیست.",
                status=status,
                code="not_connected",
                hint="از دکمهٔ «اتصال» در پنل ابزارها استفاده کنید.",
                raw=raw_message,
            )
        return ComposioError(
            f"Composio خطا برگرداند: {raw_message}",
            status=status,
            code="api_error",
            raw=raw_message,
        )

    # --------------------------- reads ---------------------------

    async def list_connected_accounts(self) -> list[dict[str, Any]]:
        payload = await self._request("GET", "/connected_accounts?limit=100")
        items = payload.get("items", []) if isinstance(payload, dict) else []
        return [item for item in items if isinstance(item, dict)]

    async def get_connections(self, force: bool = False) -> dict[str, Connection]:
        if not self.configured:
            return {}
        if not force and self._connections_cache:
            ts, cached = self._connections_cache
            if time.monotonic() - ts < 30:
                return cached
        accounts = await self.list_connected_accounts()
        result: dict[str, Connection] = {}
        for account in accounts:
            toolkit = str((account.get("toolkit") or {}).get("slug") or "")
            if not toolkit:
                continue
            candidate = Connection(
                toolkit=toolkit,
                account_id=str(account.get("id") or ""),
                status=str(account.get("status") or ""),
                user_id=str(account.get("user_id") or ""),
                auth_scheme=str(account.get("authScheme") or ""),
            )
            existing = result.get(toolkit)
            if existing is None or (candidate.connected and not existing.connected):
                result[toolkit] = candidate
            if candidate.connected and not self._resolve_cache:
                self._resolve_cache = candidate.user_id
        self._connections_cache = (time.monotonic(), result)
        return result

    async def get_connection(self, toolkit: str) -> Connection | None:
        if not toolkit:
            return None
        connections = await self.get_connections()
        return connections.get(toolkit)

    async def resolve_user_id(self) -> str:
        if self.settings.composio_user_id:
            return self.settings.composio_user_id
        if self._resolve_cache:
            return self._resolve_cache
        try:
            await self.get_connections()
        except ComposioError:
            pass
        return self._resolve_cache or "office-rahmatullah"

    async def list_toolkit_tools(self, toolkit: str, limit: int = 40) -> list[dict[str, Any]]:
        payload = await self._request(
            "GET", f"/tools?toolkit_slug={toolkit}&limit={limit}&include_deprecated=false"
        )
        items = payload.get("items", []) if isinstance(payload, dict) else []
        return [item for item in items if isinstance(item, dict)]

    # --------------------------- actions ---------------------------

    async def _execute_raw(
        self,
        slug: str,
        arguments: dict[str, Any],
        *,
        connected_account_id: str = "",
        user_id: str = "",
    ) -> Any:
        uid = user_id or await self.resolve_user_id()
        body: dict[str, Any] = {"user_id": uid, "arguments": arguments or {}}
        if connected_account_id:
            body["connected_account_id"] = connected_account_id
        payload = await self._execute_request(slug, body)
        if isinstance(payload, dict):
            if payload.get("successful") is False or payload.get("error"):
                error = payload.get("error")
                message = error.get("message") if isinstance(error, dict) else str(error)
                raise ComposioError(
                    f"اجرای ابزار {slug} ناموفق بود: {str(message)[:300]}",
                    code="tool_failed",
                    raw=str(message)[:400],
                )
            if "data" in payload:
                return payload["data"]
        return payload

    async def _execute_request(self, slug: str, body: dict[str, Any]) -> Any:
        if not self.configured:
            raise ComposioError(
                "کلید COMPOSIO_API_KEY تنظیم نشده است.", code="missing_key"
            )
        url = f"{self.settings.composio_base_url}/tools/execute/{slug}"
        try:
            response = await self._client.post(url, json=body)
        except httpx.HTTPError as exc:
            raise ComposioError(
                "ارتباط با Composio برقرار نشد.", code="network", raw=str(exc)
            ) from exc
        try:
            payload = response.json()
        except ValueError:
            payload = None
        if response.status_code >= 400:
            raise self._map_error(response.status_code, payload, f"/tools/execute/{slug}")
        self.execution_available = True
        return payload

    async def execute(
        self,
        toolkit: str,
        slug: str,
        arguments: dict[str, Any],
    ) -> Any:
        connection = await self.get_connection(toolkit)
        if connection is None or not connection.connected:
            label = OFFICE_TOOLKITS.get(toolkit, toolkit)
            raise ComposioError(
                f"حساب {label} در Composio متصل نیست؛ برای اجرا ابتدا آن را وصل کنید.",
                code="not_connected",
                hint="از پنل «ابزارها و اتصال‌ها» دکمهٔ اتصال را بزنید یا در داشبورد Composio حساب را متصل کنید.",
            )
        try:
            result = await self._execute_raw(
                slug,
                arguments,
                connected_account_id=connection.account_id,
                user_id=connection.user_id or "",
            )
        except ComposioError as exc:
            self.last_error = exc.message
            raise
        self.last_error = ""
        return result

    async def link(self, toolkit: str, callback_url: str = "") -> dict[str, Any]:
        uid = await self.resolve_user_id()
        body: dict[str, Any] = {"toolkit_slug": toolkit, "user_id": uid}
        if callback_url:
            body["callback_url"] = callback_url
        payload = await self._request("POST", "/connected_accounts/link", body)
        return payload if isinstance(payload, dict) else {}

    async def probe_execution(self) -> bool | None:
        if not self.configured:
            return None
        try:
            await self._execute_raw("COMPOSIO_LIST_TOOLKITS", {})
            self.execution_available = True
            return True
        except ComposioError as exc:
            if exc.code == "permission":
                self.execution_available = False
                self.permission_error = exc.message
                return False
            self.last_error = exc.message
            return self.execution_available
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("Composio probe failed: %s", exc)
            return self.execution_available

    # --------------------------- summary ---------------------------

    async def status(self, force: bool = False) -> dict[str, Any]:
        if not self.configured:
            return {
                "configured": False,
                "reachable": False,
                "execution_available": None,
                "user_id": "",
                "connections": {
                    slug: {
                        "toolkit": slug,
                        "label": label,
                        "connected": False,
                        "status": "",
                        "account_id": "",
                    }
                    for slug, label in OFFICE_TOOLKITS.items()
                },
                "connected_toolkits": [],
                "hint": "کلید COMPOSIO_API_KEY را در Secrets تنظیم کنید.",
                "dashboard_url": DASHBOARD_URL,
            }

        if not force and self._status_cache:
            ts, cached = self._status_cache
            if time.monotonic() - ts < 45:
                return cached

        status: dict[str, Any] = {
            "configured": True,
            "reachable": False,
            "execution_available": self.execution_available,
            "user_id": "",
            "connections": {},
            "connected_toolkits": [],
            "hint": "",
            "dashboard_url": DASHBOARD_URL,
            "error": "",
        }
        try:
            connections = await self.get_connections(force=force)
            status["reachable"] = True
            status["user_id"] = await self.resolve_user_id()
            for slug, label in OFFICE_TOOLKITS.items():
                connection = connections.get(slug)
                if connection:
                    status["connections"][slug] = connection.public()
                else:
                    status["connections"][slug] = {
                        "toolkit": slug,
                        "label": label,
                        "connected": False,
                        "status": "",
                        "account_id": "",
                    }
            status["connected_toolkits"] = sorted(
                slug for slug, conn in connections.items() if conn.connected
            )
        except ComposioError as exc:
            status["error"] = exc.message
            status["hint"] = exc.hint

        if status["reachable"] and self.execution_available is None:
            await self.probe_execution()
            status["execution_available"] = self.execution_available

        if self.execution_available is False:
            status["execution_available"] = False
            status["hint"] = self.permission_error or (
                "کلید Composio مجوز اجرای ابزار (tool_execution) ندارد. "
                f"آن را در {DASHBOARD_URL} روی write بگذارید."
            )

        self._status_cache = (time.monotonic(), status)
        return status
