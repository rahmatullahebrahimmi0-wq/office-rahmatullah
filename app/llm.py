from __future__ import annotations

import asyncio
import json
import logging
import re
import threading
import time
from dataclasses import dataclass
from typing import Any

import httpx

from .config import Settings

logger = logging.getLogger(__name__)

MODEL_ERRORS = (
    "decommission",
    "not found",
    "does not exist",
    "no such model",
    "invalid model",
    "unsupported model",
    "not supported",
)
PROVIDER_ORDER = ("groq", "venice", "gemini", "openrouter", "pollinations")
KEYED_PROVIDERS = frozenset({"groq", "venice", "gemini", "openrouter"})
RATE_LIMIT_STATUSES = frozenset({402, 429})
OPENROUTER_REFERER = "https://github.com/rahmatullahebrahimmi0-wq/office-rahmatullah"


class LLMError(RuntimeError):
    pass


class _ModelUnavailable(LLMError):
    """The provider rejected the model name, so the next model can be tried."""


class _RateLimited(LLMError):
    """Quota or rate limit hit: the next key is tried at once, without retrying."""

    def __init__(self, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after


class _KeyRejected(LLMError):
    """The key was not accepted (401/403), so retrying it is pointless."""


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
    """Groq, then Venice, then Gemini, then OpenRouter, then free Pollinations.

    Each provider may hold several comma-separated keys. A rate-limited or rejected
    key is skipped immediately so the next configured key answers the request.
    """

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
        self._venice_active_model = ""
        self._venice_dead_models: set[str] = set()
        self._groq_active_model = ""
        self._cooldowns: dict[tuple[str, str], float] = {}
        self._cooldown_lock = threading.Lock()
        self.last_used: tuple[str, str] | None = None
        self.last_latency_ms: int | None = None

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    # ------------------------------ status ------------------------------

    def _keys_for(self, provider: str) -> list[str]:
        raw = {
            "groq": self.settings.groq_api_key,
            "venice": self.settings.venice_api_key,
            "gemini": self.settings.gemini_api_key,
            "openrouter": self.settings.openrouter_api_key,
        }.get(provider, "")
        return _split_keys(raw)

    def _providers(self) -> list[str]:
        providers = [
            provider
            for provider in PROVIDER_ORDER
            if provider == "pollinations" or self._keys_for(provider)
        ]
        return providers or ["pollinations"]

    def _model_for(self, provider: str) -> str:
        if provider == "groq":
            return self._groq_active_model or self.settings.groq_model
        if provider == "venice":
            return self._venice_active_model or self.settings.venice_model
        if provider == "gemini":
            return self.settings.gemini_model
        if provider == "openrouter":
            return self.settings.openrouter_model
        return self.settings.pollinations_model

    def groq_models(self) -> list[str]:
        models: list[str] = []
        for model in (self.settings.groq_model, *self.settings.groq_fallback_models):
            if model and model not in models:
                models.append(model)
        return models

    def venice_models(self) -> list[str]:
        models: list[str] = []
        for model in (self.settings.venice_model, *self.settings.venice_fallback_models):
            if model and model not in models:
                models.append(model)
        return models

    def status(self) -> dict[str, Any]:
        providers = self._providers()
        primary = providers[0]
        key_counts = {name: len(self._keys_for(name)) for name in KEYED_PROVIDERS}
        return {
            "provider": primary,
            "model": self._model_for(primary),
            "fast": primary == "groq",
            "failover_chain": providers,
            "failover_configured": sum(1 for count in key_counts.values() if count),
            "key_counts": key_counts,
            "cooling_down": [
                {"provider": name, "key_index": self._key_index(name, key)}
                for name, key in self._cooldown_snapshot()
                if self._cooldown_left((name, key)) > 0
            ],
            "groq_configured": bool(key_counts["groq"]),
            "groq_model": self.settings.groq_model,
            "groq_active_model": self._groq_active_model,
            "groq_fallback_models": list(self.settings.groq_fallback_models),
            "groq_stt_model": self.settings.groq_stt_model,
            "groq_stt_configured": bool(key_counts["groq"]),
            "venice_configured": bool(key_counts["venice"]),
            "venice_model": self.settings.venice_model,
            "venice_active_model": self._venice_active_model or self.settings.venice_model,
            "venice_fallback_models": list(self.settings.venice_fallback_models),
            "gemini_configured": bool(key_counts["gemini"]),
            "gemini_model": self.settings.gemini_model,
            "openrouter_configured": bool(key_counts["openrouter"]),
            "openrouter_model": self.settings.openrouter_model,
            "pollinations_model": self.settings.pollinations_model,
            "last_used": (
                {"provider": self.last_used[0], "model": self.last_used[1]}
                if self.last_used
                else None
            ),
            "last_latency_ms": self.last_latency_ms,
        }

    def _key_index(self, provider: str, key: str) -> int:
        keys = self._keys_for(provider)
        return keys.index(key) + 1 if key in keys else 0

    async def warmup(self) -> None:
        """Pick a Groq model the account really serves, before the first request."""
        keys = self._keys_for("groq")
        if not keys:
            return
        try:
            response = await self._client.get(
                f"{self.settings.groq_base_url}/models",
                headers={"Authorization": f"Bearer {keys[0]}"},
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

    # --------------------------- routing ---------------------------

    def _routes(self, providers: list[str] | None = None) -> list[tuple[str, str]]:
        order = self._providers() if providers is None else providers
        routes: list[tuple[str, str]] = []
        for provider in order:
            name = str(provider or "").strip().lower()
            if name == "pollinations":
                if ("pollinations", "") not in routes:
                    routes.append(("pollinations", ""))
                continue
            if name not in KEYED_PROVIDERS:
                continue
            for api_key in self._keys_for(name):
                route = (name, api_key)
                if route not in routes:
                    routes.append(route)
        if not routes:
            return [("pollinations", "")]
        ready = [route for route in routes if self._cooldown_left(route) <= 0]
        return ready or routes

    def _cooldown_snapshot(self) -> list[tuple[str, str]]:
        with self._cooldown_lock:
            return list(self._cooldowns)

    def _cooldown_left(self, route: tuple[str, str]) -> float:
        return max(0.0, self._cooldowns.get(route, 0.0) - time.monotonic())

    def _cool_down(self, route: tuple[str, str], retry_after: float | None = None) -> None:
        seconds = (
            retry_after
            if retry_after and retry_after > 0
            else self.settings.llm_key_cooldown_seconds
        )
        with self._cooldown_lock:
            self._cooldowns[route] = time.monotonic() + min(max(seconds, 0.0), 300.0)

    # ------------------------------ chat ------------------------------

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.6,
        max_tokens: int = 1400,
        providers: list[str] | None = None,
    ) -> LLMReply:
        errors: list[str] = []
        for provider, api_key in self._routes(providers):
            attempts = 1 if provider == "pollinations" else 2
            for attempt in range(attempts):
                try:
                    reply = await self._call(
                        provider, messages, temperature, max_tokens, api_key=api_key
                    )
                    self.last_used = (reply.provider, reply.model)
                    self.last_latency_ms = reply.latency_ms
                    return reply
                except _RateLimited as exc:
                    errors.append(f"{provider}: {exc}")
                    logger.warning(
                        "LLM key for %s is rate limited; switching to the next key at once: %s",
                        provider,
                        exc,
                    )
                    self._cool_down((provider, api_key), exc.retry_after)
                    break
                except _KeyRejected as exc:
                    errors.append(f"{provider}: {exc}")
                    logger.warning("LLM key for %s was rejected; trying the next key", provider)
                    self._cool_down((provider, api_key), None)
                    break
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
        errors: list[str] = []
        for provider, api_key in self._routes(providers):
            produced = False
            try:
                async for token in self._stream_once(
                    provider, messages, temperature, max_tokens, api_key=api_key
                ):
                    produced = True
                    yield token
                if produced:
                    return
            except _RateLimited as exc:
                errors.append(f"{provider}: {exc}")
                logger.warning("LLM stream is rate limited on %s; next key: %s", provider, exc)
                self._cool_down((provider, api_key), exc.retry_after)
                if produced:
                    raise LLMError(f"جریان پاسخ {provider} قطع شد: {exc}") from exc
            except _ModelUnavailable as exc:
                errors.append(f"{provider}: {exc}")
                logger.warning("Model unavailable on %s: %s", provider, exc)
                if produced:
                    raise LLMError(f"جریان پاسخ {provider} قطع شد: {exc}") from exc
            except (httpx.HTTPError, LLMError, ValueError) as exc:
                errors.append(f"{provider}: {exc}")
                logger.warning("LLM stream failed on %s: %s", provider, exc)
                if produced:
                    raise LLMError(f"جریان پاسخ {provider} قطع شد: {exc}") from exc
        raise LLMError(
            "هیچ‌کدام از مدل‌های هوش مصنوعی جریان پاسخ ندادند. "
            f"جزئیات: {' | '.join(errors[-3:])}"
        )

    # --------------------------- provider calls ---------------------------

    def _request_spec(
        self, provider: str, api_key: str, model: str = ""
    ) -> tuple[str, str, dict[str, str]]:
        if provider == "groq":
            return (
                f"{self.settings.groq_base_url}/chat/completions",
                model or self._groq_active_model or self.settings.groq_model,
                {"Authorization": f"Bearer {api_key}"},
            )
        if provider == "venice":
            return (
                f"{self.settings.venice_base_url}/chat/completions",
                model or self._venice_active_model or self.settings.venice_model,
                {"Authorization": f"Bearer {api_key}"},
            )
        if provider == "gemini":
            return (
                f"{self.settings.gemini_base_url}/chat/completions",
                model or self.settings.gemini_model,
                {"Authorization": f"Bearer {api_key}"},
            )
        if provider == "openrouter":
            return (
                f"{self.settings.openrouter_base_url}/chat/completions",
                model or self.settings.openrouter_model,
                {
                    "Authorization": f"Bearer {api_key}",
                    "HTTP-Referer": OPENROUTER_REFERER,
                    "X-Title": "Office Rahmatullah",
                },
            )
        return (
            self.settings.pollinations_endpoint,
            model or self.settings.pollinations_model,
            {},
        )

    async def _call(
        self,
        provider: str,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        *,
        api_key: str = "",
    ) -> LLMReply:
        if provider == "pollinations":
            async with self._pollinations_lock:
                return await self._call_once(provider, messages, temperature, max_tokens)
        if provider == "venice":
            return await self._call_venice(messages, temperature, max_tokens, api_key=api_key)
        if provider != "groq":
            return await self._call_once(
                provider, messages, temperature, max_tokens, api_key=api_key
            )
        return await self._call_groq(messages, temperature, max_tokens, api_key=api_key)

    async def _call_venice(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        *,
        api_key: str,
    ) -> LLMReply:
        errors: list[str] = []
        for model in self.venice_models():
            if model in self._venice_dead_models:
                continue
            try:
                reply = await self._call_once(
                    "venice", messages, temperature, max_tokens, model=model, api_key=api_key
                )
            except _ModelUnavailable as exc:
                self._venice_dead_models.add(model)
                errors.append(f"{model}: {exc}")
                logger.info("Venice model %s is unavailable, trying the next one", model)
                continue
            self._venice_active_model = model
            return reply
        raise LLMError(
            "مدل‌های Venice در دسترس نیستند. "
            + (" | ".join(errors[-2:]) if errors else "همهٔ مدل‌ها رد شده‌اند.")
        )

    async def _call_groq(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        *,
        api_key: str,
    ) -> LLMReply:
        errors: list[str] = []
        for model in self.groq_models():
            if model in self._groq_dead_models:
                continue
            try:
                reply = await self._call_once(
                    "groq", messages, temperature, max_tokens, model=model, api_key=api_key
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

    async def _stream_once(
        self,
        provider: str,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        *,
        api_key: str = "",
    ) -> Any:
        url, model, headers = self._request_spec(provider, api_key)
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
                _raise_for_status(provider, model, response.status_code, body, response)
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

    async def _call_once(
        self,
        provider: str,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        *,
        model: str = "",
        api_key: str = "",
    ) -> LLMReply:
        started = time.perf_counter()
        url, model, headers = self._request_spec(provider, api_key, model)
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if provider == "pollinations":
            payload["referrer"] = "office-rahmatullah"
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
            _raise_for_status(
                provider, model, response.status_code, response.text[:220], response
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

    # ------------------------------ speech ------------------------------

    async def transcribe(
        self,
        audio: bytes,
        filename: str = "voice.webm",
        language: str = "fa",
        content_type: str = "audio/webm",
    ) -> Transcription:
        keys = self._keys_for("groq")
        if not keys:
            raise LLMError("برای تبدیل گفتار به متن، کلید GROQ_API_KEY لازم است.")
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
        errors: list[str] = []
        response: httpx.Response | None = None
        for api_key in keys:
            try:
                response = await self._client.post(
                    url,
                    headers={"Authorization": f"Bearer {api_key}"},
                    data=data,
                    files={"file": (filename, audio, content_type or "audio/webm")},
                )
            except httpx.HTTPError as exc:
                errors.append(str(exc))
                continue
            if response.status_code in RATE_LIMIT_STATUSES:
                errors.append(f"کد {response.status_code}")
                logger.warning("Groq speech key is rate limited; switching to the next key")
                self._cool_down(("groq", api_key), _retry_after_header(response))
                continue
            break
        if response is None:
            raise LLMError(
                f"ارتباط با Groq برای تبدیل گفتار برقرار نشد: {' | '.join(errors[-2:])}"
            )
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


def _split_keys(raw: str) -> list[str]:
    keys: list[str] = []
    for part in (raw or "").replace("\n", ",").split(","):
        key = part.strip()
        if key and key not in keys:
            keys.append(key)
    return keys


def _raise_for_status(
    provider: str,
    model: str,
    status: int,
    body: str,
    response: httpx.Response | None = None,
) -> None:
    if status in RATE_LIMIT_STATUSES:
        raise _RateLimited(
            f"کد {status} از {provider}: {body}",
            retry_after=_retry_after_header(response) if response is not None else None,
        )
    if status in {401, 403}:
        raise _KeyRejected(f"کلید {provider} رد شد (کد {status}): {body}")
    if provider != "pollinations" and _is_model_error(status, body):
        raise _ModelUnavailable(f"مدل {model} در {provider} در دسترس نیست: {body}")
    raise LLMError(f"کد {status} از {provider}: {body}")


def _is_model_error(status: int, body: str) -> bool:
    if status not in {400, 404, 422}:
        return False
    lowered = body.lower()
    return "model" in lowered and any(word in lowered for word in MODEL_ERRORS)


def _retry_after_header(response: httpx.Response) -> float | None:
    raw = response.headers.get("retry-after", "").strip()
    if not raw:
        return None
    try:
        return max(0.0, float(raw))
    except ValueError:
        return None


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
