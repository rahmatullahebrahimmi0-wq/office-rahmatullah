from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from dataclasses import dataclass
from typing import Any

import httpx

from .config import Settings

logger = logging.getLogger(__name__)

GROQ_MODEL_ERRORS = ("decommission", "not found", "does not exist", "no such model", "invalid model")


class LLMError(RuntimeError):
    pass


class _ModelUnavailable(LLMError):
    """The provider rejected the model name, so the next model can be tried."""


@dataclass
class LLMReply:
    text: str
    provider: str
    model: str
    latency_ms: int


@dataclass
class Transcription:
    text: str
    model: str
    latency_ms: int


class LLMClient:
    """Groq first (fast), then OpenRouter, then free Pollinations."""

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
        self._groq_dead_models: set[str] = set()
        self._groq_active_model = ""
        self.last_used: tuple[str, str] | None = None
        self.last_latency_ms: int | None = None

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    # ------------------------------ status ------------------------------

    def _providers(self) -> list[str]:
        providers: list[str] = []
        if self.settings.groq_api_key:
            providers.append("groq")
        if self.settings.openrouter_api_key:
            providers.append("openrouter")
        providers.append("pollinations")
        return providers

    def groq_models(self) -> list[str]:
        models: list[str] = []
        for model in (self.settings.groq_model, *self.settings.groq_fallback_models):
            if model and model not in models:
                models.append(model)
        return models

    def status(self) -> dict[str, Any]:
        primary = self._providers()[0]
        if primary == "groq":
            model = self._groq_active_model or self.settings.groq_model
        elif primary == "openrouter":
            model = self.settings.openrouter_model
        else:
            model = self.settings.pollinations_model
        return {
            "provider": primary,
            "model": model,
            "fast": primary == "groq",
            "groq_configured": bool(self.settings.groq_api_key),
            "groq_model": self.settings.groq_model,
            "groq_active_model": self._groq_active_model,
            "groq_fallback_models": list(self.settings.groq_fallback_models),
            "groq_stt_model": self.settings.groq_stt_model,
            "groq_stt_configured": bool(self.settings.groq_api_key),
            "openrouter_configured": bool(self.settings.openrouter_api_key),
            "openrouter_model": self.settings.openrouter_model,
            "pollinations_model": self.settings.pollinations_model,
            "last_used": (
                {"provider": self.last_used[0], "model": self.last_used[1]}
                if self.last_used
                else None
            ),
            "last_latency_ms": self.last_latency_ms,
        }

    async def warmup(self) -> None:
        """Pick a Groq model the account really serves, before the first request."""
        if not self.settings.groq_api_key:
            return
        try:
            response = await self._client.get(
                f"{self.settings.groq_base_url}/models",
                headers={"Authorization": f"Bearer {self.settings.groq_api_key}"},
                timeout=12.0,
            )
            if response.status_code >= 400:
                return
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.info("Groq warmup skipped: %s", exc)
            return
        available = {
            str(item.get("id"))
            for item in data.get("data", [])
            if isinstance(item, dict) and item.get("id")
        }
        if not available:
            return
        for model in self.groq_models():
            if model in available:
                self._groq_active_model = model
                self._groq_dead_models.update(
                    candidate
                    for candidate in self.groq_models()
                    if candidate not in available
                )
                return
        logger.warning("None of the configured Groq models are available")

    # ------------------------------ chat ------------------------------

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.6,
        max_tokens: int = 1400,
        providers: list[str] | None = None,
    ) -> LLMReply:
        if providers is not None:
            selected: list[str] = []
            for provider in providers:
                if provider in {"groq", "openrouter"} and not self._key_for(provider):
                    continue
                if provider not in {"groq", "openrouter", "pollinations"}:
                    continue
                if provider not in selected:
                    selected.append(provider)
            providers = selected or ["pollinations"]
        else:
            providers = self._providers()

        errors: list[str] = []
        for provider in providers:
            # Pollinations rate limits are handled (with waiting) inside _call_once.
            attempts = 2 if provider in {"groq", "openrouter"} else 1
            for attempt in range(attempts):
                try:
                    reply = await self._call(provider, messages, temperature, max_tokens)
                    self.last_used = (reply.provider, reply.model)
                    self.last_latency_ms = reply.latency_ms
                    return reply
                except _ModelUnavailable as exc:
                    errors.append(f"{provider}: {exc}")
                    logger.warning("Model unavailable on %s: %s", provider, exc)
                    break
                except (httpx.HTTPError, LLMError, ValueError) as exc:
                    errors.append(f"{provider}: {exc}")
                    logger.warning(
                        "LLM attempt failed (%s/%s): %s", provider, attempt + 1, exc
                    )
                    if attempt < attempts - 1:
                        await asyncio.sleep(self._retry_delay * (attempt + 1))

        raise LLMError(
            "هیچ‌کدام از مدل‌های هوش مصنوعی پاسخ ندادند. "
            "اتصال اینترنت و تنظیمات مدل را بررسی کنید. "
            f"جزئیات: {' | '.join(errors[-3:])}"
        )

    async def stream(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.6,
        max_tokens: int = 1400,
        providers: list[str] | None = None,
    ) -> Any:
        """Yield real provider tokens when streaming is supported, with safe fallback."""
        selected = providers or self._providers()
        errors: list[str] = []
        for provider in selected:
            produced = False
            try:
                async for token in self._stream_once(provider, messages, temperature, max_tokens):
                    produced = True
                    yield token
                if produced:
                    return
            except (httpx.HTTPError, LLMError, ValueError) as exc:
                errors.append(f"{provider}: {exc}")
                logger.warning("LLM stream failed on %s: %s", provider, exc)
                if produced:
                    raise LLMError(f"جریان پاسخ {provider} قطع شد: {exc}") from exc
        raise LLMError(
            "هیچ‌کدام از مدل‌های هوش مصنوعی جریان پاسخ ندادند. "
            f"جزئیات: {' | '.join(errors[-3:])}"
        )

    async def _stream_once(
        self,
        provider: str,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> Any:
        if provider == "groq":
            url = f"{self.settings.groq_base_url}/chat/completions"
            model = self._groq_active_model or self.settings.groq_model
            headers = {"Authorization": f"Bearer {self.settings.groq_api_key}"}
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
            "stream": True,
        }
        if provider == "pollinations":
            payload["referrer"] = "office-rahmatullah"
            wait = self._next_pollinations_at - time.monotonic()
            if wait > 0:
                await asyncio.sleep(min(wait, 60))

        async with self._client.stream("POST", url, json=payload, headers=headers) as response:
            if provider == "pollinations":
                self._next_pollinations_at = (
                    time.monotonic() + self.settings.pollinations_min_interval
                )
            if response.status_code >= 400:
                body = (await response.aread()).decode(errors="replace")[:220]
                if provider == "groq" and _is_model_error(response.status_code, body):
                    raise _ModelUnavailable(f"مدل {model} در دسترس نیست: {body}")
                raise LLMError(f"کد {response.status_code} از {provider}: {body}")
            async for line in response.aiter_lines():
                line = line.strip()
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if not data or data == "[DONE]":
                    continue
                try:
                    event = json.loads(data)
                except json.JSONDecodeError:
                    continue
                choices = event.get("choices") or []
                if not choices:
                    continue
                delta = choices[0].get("delta") or {}
                text = delta.get("content")
                if text:
                    yield text
        self.last_used = (provider, model)
        self.last_latency_ms = 0

    async def _call(
        self,
        provider: str,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> LLMReply:
        if provider == "groq":
            return await self._call_groq(messages, temperature, max_tokens)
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

    async def _call_groq(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> LLMReply:
        errors: list[str] = []
        for model in self.groq_models():
            if model in self._groq_dead_models:
                continue
            try:
                reply = await self._call_once(
                    "groq", messages, temperature, max_tokens, model=model
                )
            except _ModelUnavailable as exc:
                self._groq_dead_models.add(model)
                errors.append(f"{model}: {exc}")
                logger.info("Groq model %s is unavailable, trying the next one", model)
                continue
            self._groq_active_model = model
            return reply
        raise LLMError(
            "مدل‌های Groq در دسترس نیستند. "
            + (" | ".join(errors[-2:]) if errors else "همهٔ مدل‌ها رد شده‌اند.")
        )

    async def _call_once(
        self,
        provider: str,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        *,
        model: str = "",
    ) -> LLMReply:
        started = time.perf_counter()
        if provider == "groq":
            url = f"{self.settings.groq_base_url}/chat/completions"
            model = model or self.settings.groq_model
            headers = {"Authorization": f"Bearer {self.settings.groq_api_key}"}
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
            self._next_pollinations_at = (
                time.monotonic() + self.settings.pollinations_min_interval
            )
            started = time.perf_counter()
            response = await self._client.post(url, json=payload, headers=headers)

        if provider == "pollinations":
            self._next_pollinations_at = (
                time.monotonic() + self.settings.pollinations_min_interval
            )
        if response.status_code >= 400:
            body = response.text[:220]
            if provider == "groq" and _is_model_error(response.status_code, body):
                raise _ModelUnavailable(f"مدل {model} در دسترس نیست: {body}")
            raise LLMError(f"کد {response.status_code} از {provider}: {body}")

        try:
            data = response.json()
        except ValueError as exc:
            raise LLMError(f"پاسخ نامعتبر از {provider}") from exc

        text = _extract_text(data)
        if not text.strip():
            raise LLMError(f"پاسخ خالی از {provider}")

        latency = int((time.perf_counter() - started) * 1000)
        return LLMReply(text=text.strip(), provider=provider, model=model, latency_ms=latency)

    # ------------------------------ speech ------------------------------

    async def transcribe(
        self,
        audio: bytes,
        filename: str = "voice.webm",
        language: str = "fa",
        content_type: str = "audio/webm",
    ) -> Transcription:
        if not self.settings.groq_api_key:
            raise LLMError(
                "برای تبدیل گفتار به متن، کلید GROQ_API_KEY لازم است."
            )
        if not audio:
            raise LLMError("فایل صوتی خالی است.")
        started = time.perf_counter()
        url = f"{self.settings.groq_base_url}/audio/transcriptions"
        data = {
            "model": self.settings.groq_stt_model,
            "response_format": "json",
            "temperature": "0",
        }
        if language:
            data["language"] = language
        try:
            response = await self._client.post(
                url,
                headers={"Authorization": f"Bearer {self.settings.groq_api_key}"},
                data=data,
                files={"file": (filename, audio, content_type or "audio/webm")},
            )
        except httpx.HTTPError as exc:
            raise LLMError(f"ارتباط با Groq برای تبدیل گفتار برقرار نشد: {exc}") from exc
        if response.status_code >= 400:
            raise LLMError(
                f"Groq گفتار را تبدیل نکرد (کد {response.status_code}): {response.text[:200]}"
            )
        try:
            payload = response.json()
        except ValueError as exc:
            raise LLMError("پاسخ Groq برای گفتار نامعتبر بود.") from exc
        text = str(payload.get("text") or "").strip()
        if not text:
            raise LLMError("گفتاری در فایل صوتی شنیده نشد.")
        return Transcription(
            text=text,
            model=self.settings.groq_stt_model,
            latency_ms=int((time.perf_counter() - started) * 1000),
        )


def _is_model_error(status: int, body: str) -> bool:
    if status not in {400, 404}:
        return False
    lowered = body.lower()
    return "model" in lowered and any(word in lowered for word in GROQ_MODEL_ERRORS)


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
