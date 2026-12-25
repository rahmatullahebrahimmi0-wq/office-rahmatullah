from __future__ import annotations

import base64
import logging
import time
import urllib.parse
from dataclasses import dataclass
from typing import Any

import httpx

from .config import Settings

logger = logging.getLogger(__name__)

CLOUDFLARE_CONSOLE = "https://dash.cloudflare.com"


class ImageError(RuntimeError):
    def __init__(self, message: str, *, provider: str = "", hint: str = ""):
        super().__init__(message)
        self.message = message
        self.provider = provider
        self.hint = hint


@dataclass
class ImageResult:
    content: bytes
    content_type: str
    provider: str
    model: str
    prompt: str


class ImageStudio:
    """Venice first when keyed, then Cloudflare Workers AI, then free Pollinations."""

    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
        *,
        cloudflare_cooldown: float = 300.0,
    ):
        self.settings = settings
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(180.0, connect=20.0),
            headers={"User-Agent": "office-rahmatullah/1.0"},
        )
        self._cooldown = cloudflare_cooldown
        self._cloudflare_blocked_until = 0.0
        self._venice_blocked_until = 0.0
        self._venice_probe_at: float | None = None
        self.cloudflare_error = ""
        self.venice_balance: dict[str, Any] = {}
        self.venice_hint = ""
        self._probe_at: float | None = None
        self.last_error = ""
        self.last_provider = ""

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    @property
    def cloudflare_configured(self) -> bool:
        return bool(self.settings.cloudflare_api_token and self.settings.cloudflare_account_id)

    @property
    def venice_configured(self) -> bool:
        return bool(self.settings.venice_api_key)

    def _venice_blocked(self) -> bool:
        return time.monotonic() < self._venice_blocked_until

    def status(self) -> dict[str, Any]:
        configured = self.cloudflare_configured
        blocked = time.monotonic() < self._cloudflare_blocked_until
        venice_ready = self.venice_configured and not self._venice_blocked()
        cloudflare_ready = configured and not blocked
        if venice_ready:
            preferred = "venice"
        elif cloudflare_ready:
            preferred = "cloudflare"
        else:
            preferred = "pollinations"
        if self.settings.image_provider in {"venice", "cloudflare", "pollinations"}:
            preferred = self.settings.image_provider
        active = preferred
        if preferred == "venice" and not venice_ready:
            active = "cloudflare" if cloudflare_ready else "pollinations"
        elif preferred == "cloudflare" and not cloudflare_ready:
            active = "pollinations"
        return {
            "configured": configured or self.venice_configured,
            "provider": self.last_provider or active,
            "preferred": preferred,
            "venice_configured": self.venice_configured,
            "venice_model": self.settings.venice_image_model,
            "venice_available": venice_ready,
            "venice_hint": self.venice_hint,
            "venice_balance": self.venice_balance,
            "cloudflare_model": self.settings.cloudflare_image_model,
            "cloudflare_available": cloudflare_ready,
            "cloudflare_error": self.cloudflare_error,
            "fallback": "pollinations",
            "last_error": self.last_error,
            "hint": (
                ""
                if (configured and not blocked) or venice_ready
                else (
                    "کلید تصویر تنظیم نشده؛ تصویر با Pollinations ساخته می‌شود."
                    if not configured and not self.venice_configured
                    else "Workers AI پاسخ نداد؛ فعلاً تصویر با Pollinations ساخته می‌شود. "
                    "مجوز Workers AI را روی توکن Cloudflare فعال کنید."
                )
            ),
            "console_url": CLOUDFLARE_CONSOLE,
        }

    async def _probe_venice(self) -> None:
        try:
            response = await self._client.get(
                f"{self.settings.venice_base_url}/api_keys/rate_limits",
                headers={"Authorization": f"Bearer {self.settings.venice_api_key}"},
                timeout=20.0,
            )
        except httpx.HTTPError as exc:
            self._mark_venice_failed(f"Venice در دسترس نیست: {exc}")
            return
        if response.status_code >= 400:
            self._mark_venice_failed(
                f"کلید Venice برای تصویر قابل استفاده نیست (کد {response.status_code}).",
                hint="کلید VENICE_API_KEY را بررسی کنید.",
            )
            return
        try:
            payload = response.json().get("data") or {}
        except ValueError:
            self._mark_venice_failed("پاسخ Venice نامعتبر بود.")
            return
        self.venice_balance = payload.get("balances") or {}
        if payload.get("accessPermitted") is False:
            self._mark_venice_failed(
                "کلید Venice معتبر است ولی اعتبار حساب صفر است (۴۰۲).",
                hint=(
                    "برای تصویر Venice اعتبار شارژ کنید یا IMAGE_PROVIDER=pollinations "
                    "بگذارید تا تصویر رایگان ساخته شود."
                ),
            )
            return
        self.venice_hint = ""
        self._venice_blocked_until = 0.0

    async def check(self, force: bool = False) -> dict[str, Any]:
        """Cheap probes: Venice balance, then an empty Cloudflare request."""
        if self.venice_configured and (
            force or self._venice_probe_at is None or time.monotonic() >= self._venice_probe_at + 600
        ):
            self._venice_probe_at = time.monotonic()
            await self._probe_venice()
        if not self.cloudflare_configured:
            return self.status()
        if (
            not force
            and self._probe_at is not None
            and time.monotonic() < self._probe_at + 600
        ):
            return self.status()
        self._probe_at = time.monotonic()
        url = (
            f"{self.settings.cloudflare_base_url}/accounts/"
            f"{self.settings.cloudflare_account_id}/ai/run/{self.settings.cloudflare_image_model}"
        )
        try:
            response = await self._client.post(
                url,
                json={"prompt": ""},
                headers={"Authorization": f"Bearer {self.settings.cloudflare_api_token}"},
                timeout=20.0,
            )
        except httpx.HTTPError as exc:
            self._mark_cloudflare_failed(f"Cloudflare در دسترس نیست: {exc}")
            return self.status()
        if response.status_code in {401, 403}:
            self._mark_cloudflare_failed(_cloudflare_error(response))
        else:
            self.last_error = ""
            self._cloudflare_blocked_until = 0.0
        return self.status()

    def _mark_cloudflare_failed(self, message: str) -> None:
        self.last_error = message[:300]
        self.cloudflare_error = message[:300]
        self._cloudflare_blocked_until = time.monotonic() + self._cooldown
        logger.warning("Cloudflare image generation failed: %s", message)

    def _use_cloudflare(self) -> bool:
        if not self.cloudflare_configured:
            return False
        if self.settings.image_provider == "pollinations":
            return False
        return time.monotonic() >= self._cloudflare_blocked_until

    def _use_venice(self) -> bool:
        if not self.venice_configured or self._venice_blocked():
            return False
        if self.settings.image_provider in {"cloudflare", "pollinations"}:
            return False
        return True

    def _mark_venice_failed(self, message: str, *, hint: str = "") -> None:
        self.last_error = message[:300]
        self.venice_hint = hint[:300]
        self._venice_blocked_until = time.monotonic() + self._cooldown
        logger.warning("Venice image generation failed: %s", message)

    async def _venice(self, prompt: str, width: int, height: int) -> ImageResult:
        model = self.settings.venice_image_model
        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "width": width,
            "height": height,
            "format": "webp",
            "safe_mode": bool(self.settings.venice_image_safe_mode),
            "hide_watermark": False,
        }
        response = await self._client.post(
            f"{self.settings.venice_base_url}/image/generate",
            json=payload,
            headers={"Authorization": f"Bearer {self.settings.venice_api_key}"},
            timeout=180.0,
        )
        if response.status_code == 402:
            raise ImageError(
                "کیف پول Venice خالی است (کد ۴۰۲).",
                provider="venice",
                hint="برای تصویر پولی، اعتبار Venice را شارژ کنید یا IMAGE_PROVIDER=pollinations بگذارید.",
            )
        if response.status_code in {401, 403}:
            raise ImageError(
                f"کلید Venice برای تصویر رد شد (کد {response.status_code}).",
                provider="venice",
                hint="کلید VENICE_API_KEY را بررسی کنید.",
            )
        if response.status_code >= 400:
            raise ImageError(
                f"Venice تصویر نساخت (کد {response.status_code}): {response.text[:180]}",
                provider="venice",
            )
        content_type = response.headers.get("content-type", "")
        content = b""
        if "application/json" in content_type:
            try:
                data = response.json()
            except ValueError as exc:
                raise ImageError("پاسخ Venice نامعتبر بود.", provider="venice") from exc
            images = data.get("images") if isinstance(data, dict) else None
            encoded = images[0] if isinstance(images, list) and images else ""
            if not encoded:
                raise ImageError("Venice تصویری برنگرداند.", provider="venice")
            try:
                content = base64.b64decode(encoded)
            except (ValueError, TypeError) as exc:
                raise ImageError("تصویر Venice قابل خواندن نبود.", provider="venice") from exc
        else:
            content = response.content
        if not content:
            raise ImageError("پاسخ Venice خالی بود.", provider="venice")

        self.last_provider = "venice"
        self.last_error = ""
        self.venice_hint = ""
        return ImageResult(
            content=content,
            content_type=_sniff_image_type(content) or "image/webp",
            provider="venice",
            model=model,
            prompt=prompt,
        )

    async def generate(self, prompt: str, width: int = 1024, height: int = 1024) -> ImageResult:
        errors: list[str] = []
        if self._use_venice():
            try:
                return await self._venice(prompt, width, height)
            except (httpx.HTTPError, ImageError) as exc:
                message = getattr(exc, "message", str(exc))
                hint = getattr(exc, "hint", "")
                errors.append(f"venice: {message}")
                self._mark_venice_failed(message, hint=hint)
        if self._use_cloudflare():
            try:
                return await self._cloudflare(prompt, width, height)
            except (httpx.HTTPError, ImageError) as exc:
                message = getattr(exc, "message", str(exc))
                errors.append(f"cloudflare: {message}")
                self._mark_cloudflare_failed(message)
        try:
            return await self._pollinations(prompt, width, height)
        except (httpx.HTTPError, ImageError) as exc:
            errors.append(f"pollinations: {getattr(exc, 'message', str(exc))}")
        raise ImageError(
            "ساخت تصویر با هیچ سرویسی انجام نشد. " + " | ".join(errors[-2:]),
            provider="none",
            hint=(
                "اتصال اینترنت و کلیدهای Venice/Cloudflare را بررسی کنید؛ "
                "Pollinations رایگان است و همیشه به‌عنوان آخرین گزینه امتحان می‌شود."
            ),
        )

    async def _cloudflare(self, prompt: str, width: int, height: int) -> ImageResult:
        model = self.settings.cloudflare_image_model
        url = (
            f"{self.settings.cloudflare_base_url}/accounts/"
            f"{self.settings.cloudflare_account_id}/ai/run/{model}"
        )
        payload: dict[str, Any] = {"prompt": prompt}
        if "flux" in model:
            payload["steps"] = max(1, min(self.settings.cloudflare_image_steps, 8))
        else:
            payload["width"] = width
            payload["height"] = height
            payload["num_steps"] = max(1, min(self.settings.cloudflare_image_steps, 20))

        response = await self._client.post(
            url,
            json=payload,
            headers={"Authorization": f"Bearer {self.settings.cloudflare_api_token}"},
        )
        if response.status_code >= 400:
            detail = _cloudflare_error(response)
            raise ImageError(
                f"Cloudflare Workers AI خطا داد (کد {response.status_code}): {detail}",
                provider="cloudflare",
                hint="مجوز Workers AI را روی توکن Cloudflare فعال کنید.",
            )

        content_type = response.headers.get("content-type", "")
        if "application/json" in content_type:
            try:
                data = response.json()
            except ValueError as exc:
                raise ImageError("پاسخ Cloudflare نامعتبر بود.", provider="cloudflare") from exc
            if isinstance(data, dict) and data.get("success") is False:
                raise ImageError(
                    "Cloudflare تصویر نساخت: " + _cloudflare_error(response),
                    provider="cloudflare",
                )
            result = data.get("result") if isinstance(data, dict) else None
            encoded = ""
            if isinstance(result, dict):
                encoded = str(result.get("image") or result.get("image_b64") or "")
            elif isinstance(result, str):
                encoded = result
            if not encoded:
                raise ImageError("Cloudflare تصویری برنگرداند.", provider="cloudflare")
            try:
                content = base64.b64decode(encoded)
            except (ValueError, TypeError) as exc:
                raise ImageError("تصویر Cloudflare قابل خواندن نبود.", provider="cloudflare") from exc
        else:
            content = response.content
            if not content:
                raise ImageError("پاسخ Cloudflare خالی بود.", provider="cloudflare")

        self.last_provider = "cloudflare"
        self.last_error = ""
        self.cloudflare_error = ""
        return ImageResult(
            content=content,
            content_type=content_type or "image/jpeg",
            provider="cloudflare",
            model=model,
            prompt=prompt,
        )

    async def _pollinations(self, prompt: str, width: int, height: int) -> ImageResult:
        endpoint = self.settings.pollinations_image_endpoint.rstrip("/")
        url = (
            f"{endpoint}/{urllib.parse.quote(prompt)}"
            f"?width={width}&height={height}&nologo=true&model=flux&seed={int(time.time()) % 100000}"
        )
        response = await self._client.get(url, timeout=150.0)
        if response.status_code >= 400:
            raise ImageError(
                f"Pollinations با کد {response.status_code} پاسخ داد: {response.text[:160]}",
                provider="pollinations",
            )
        content_type = response.headers.get("content-type", "")
        if "image" not in content_type or not response.content:
            raise ImageError(
                "پاسخ Pollinations تصویر معتبر نبود.",
                provider="pollinations",
            )
        self.last_provider = "pollinations"
        return ImageResult(
            content=response.content,
            content_type=content_type,
            provider="pollinations",
            model="flux",
            prompt=prompt,
        )


def _sniff_image_type(content: bytes) -> str:
    if content.startswith(b"\x89PNG"):
        return "image/png"
    if content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        return "image/webp"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    return ""


def _cloudflare_error(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return response.text[:200]
    errors = payload.get("errors") if isinstance(payload, dict) else None
    if isinstance(errors, list) and errors:
        first = errors[0]
        if isinstance(first, dict):
            return str(first.get("message") or first)[:200]
        return str(first)[:200]
    return str(payload)[:200]
