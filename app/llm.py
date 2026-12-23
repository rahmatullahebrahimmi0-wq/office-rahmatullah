from __future__ import annotations

import asyncio
import logging
import re
import time
from dataclasses import dataclass
from typing import Any

import httpx

from .config import Settings

logger = logging.getLogger(__name__)


class LLMError(RuntimeError):
    pass


@dataclass
class LLMReply:
    text: str
    provider: str
    model: str
    latency_ms: int


class LLMClient:
    """Talks to OpenRouter when a key exists, otherwise to free Pollinations."""

    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
        retry_delay: float = 1.0,
    ):
        self.settings = settings
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(settings.request_timeout, connect=20.0),
            headers={"User-Agent": "office-rahmatullah/1.0"},
        )
        self._retry_delay = retry_delay
        self._pollinations_lock = asyncio.Lock()
        self._next_pollinations_at = 0.0
        self.last_used: tuple[str, str] | None = None

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    def status(self) -> dict[str, Any]:
        primary = "openrouter" if self.settings.openrouter_api_key else "pollinations"
        model = (
            self.settings.openrouter_model
            if primary == "openrouter"
            else self.settings.pollinations_model
        )
        return {
            "provider": primary,
            "model": model,
            "openrouter_configured": bool(self.settings.openrouter_api_key),
            "openrouter_model": self.settings.openrouter_model,
            "groq_configured": bool(self.settings.groq_api_key),
            "groq_model": self.settings.groq_model,
            "pollinations_model": self.settings.pollinations_model,
            "last_used": (
                {"provider": self.last_used[0], "model": self.last_used[1]}
                if self.last_used
                else None
            ),
        }

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.6,
        max_tokens: int = 1400,
        providers: list[str] | None = None,
    ) -> LLMReply:
        requested = providers or ["openrouter", "pollinations"]
        providers = []
        for provider in requested:
            if provider in {"groq", "openrouter"} and not self._key_for(provider):
                continue
            if provider not in {"groq", "openrouter", "pollinations"}:
                continue
            if provider not in providers:
                providers.append(provider)
        if not providers:
            providers = ["pollinations"]

        errors: list[str] = []
        for provider in providers:
            # Pollinations rate limits are handled (with waiting) inside _call_once.
            attempts = 2 if provider in {"openrouter", "groq"} else 1
            for attempt in range(attempts):
                try:
                    reply = await self._call(provider, messages, temperature, max_tokens)
                    self.last_used = (reply.provider, reply.model)
                    return reply
                except (httpx.HTTPError, LLMError, ValueError) as exc:
                    errors.append(f"{provider}: {exc}")
                    logger.warning("LLM attempt failed (%s/%s): %s", provider, attempt + 1, exc)
                    if attempt < attempts - 1:
                        await asyncio.sleep(self._retry_delay * (attempt + 1))

        raise LLMError(
            "هیچ‌کدام از مدل‌های هوش مصنوعی پاسخ ندادند. "
            "اتصال اینترنت و تنظیمات مدل را بررسی کنید. "
            f"جزئیات: {' | '.join(errors[-3:])}"
        )

    async def _call(
        self,
        provider: str,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> LLMReply:
        if provider == "pollinations":
            async with self._pollinations_lock:
                return await self._call_once(provider, messages, temperature, max_tokens)
        return await self._call_once(provider, messages, temperature, max_tokens)

    def _key_for(self, provider: str) -> str:
        if provider == "groq":
            return self.settings.groq_api_key
        if provider == "openrouter":
            return self.settings.openrouter_api_key
        return ""

    async def _call_once(
        self,
        provider: str,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> LLMReply:
        started = time.perf_counter()
        if provider == "groq":
            url = self.settings.groq_endpoint
            model = self.settings.groq_model
            headers = {
                "Authorization": f"Bearer {self.settings.groq_api_key}",
                "HTTP-Referer": "https://github.com/rahmatullahebrahimmi0-wq/office-rahmatullah",
                "X-Title": "Office Rahmatullah",
            }
        elif provider == "openrouter":
            url = "https://openrouter.ai/api/v1/chat/completions"
            model = self.settings.openrouter_model
            headers = {
                "Authorization": f"Bearer {self.settings.openrouter_api_key}",
                "HTTP-Referer": "https://github.com/rahmatullahebrahimmi0-wq/office-rahmatullah",
                "X-Title": "Office Rahmatullah",
            }
        else:
            url = self.settings.pollinations_endpoint
            model = self.settings.pollinations_model
            headers = {}

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if provider == "pollinations":
            payload["referrer"] = "office-rahmatullah"

        if provider == "pollinations":
            wait = self._next_pollinations_at - time.monotonic()
            if wait > 0:
                logger.info("Waiting %.1fs for the free Pollinations limit", wait)
                await asyncio.sleep(min(wait, 60))

        response = await self._client.post(url, json=payload, headers=headers)
        if provider == "pollinations" and response.status_code == 402:
            delay = _retry_after(response.text)
            logger.info("Pollinations free limit hit; waiting %ss", delay)
            await asyncio.sleep(min(delay + 2, 62))
            self._next_pollinations_at = time.monotonic() + self.settings.pollinations_min_interval
            started = time.perf_counter()
            response = await self._client.post(url, json=payload, headers=headers)

        if provider == "pollinations":
            self._next_pollinations_at = (
                time.monotonic() + self.settings.pollinations_min_interval
            )
        if response.status_code >= 400:
            raise LLMError(
                f"کد {response.status_code} از {provider}: {response.text[:220]}"
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise LLMError(f"پاسخ نامعتبر از {provider}") from exc

        text = _extract_text(data)
        if not text.strip():
            raise LLMError(f"پاسخ خالی از {provider}")

        latency = int((time.perf_counter() - started) * 1000)
        return LLMReply(text=text.strip(), provider=provider, model=model, latency_ms=latency)


def _retry_after(text: str) -> int:
    for pattern in (r"Retry after (\d+)s", r"wait (\d+) seconds"):
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return max(1, min(int(match.group(1)), 60))
    return 45


def _extract_text(data: dict[str, Any]) -> str:
    choices = data.get("choices") or []
    if not choices:
        return ""
    message = choices[0].get("message") or {}
    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") in {"text", "output_text"}:
                parts.append(str(item.get("text", "")))
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(parts)
    return str(content or "")
