from __future__ import annotations

import json
from dataclasses import replace

import httpx
import pytest

from app.llm import LLMClient, LLMError


def _completion(text: str) -> dict:
    return {
        "id": "test",
        "choices": [{"message": {"role": "assistant", "content": text}}],
    }


@pytest.mark.asyncio
async def test_openrouter_is_preferred_when_key_exists(settings):
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=_completion("پاسخ OpenRouter"))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = LLMClient(replace(settings, openrouter_api_key="or-secret"), client=client, retry_delay=0)

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.provider == "openrouter"
    assert reply.text == "پاسخ OpenRouter"
    assert str(requests[0].url).startswith("https://openrouter.ai/api/v1/chat/completions")
    assert requests[0].headers["authorization"] == "Bearer or-secret"
    assert json.loads(requests[0].content)["model"] == "test/free"


@pytest.mark.asyncio
async def test_pollinations_is_used_without_openrouter_key(settings):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=_completion("پاسخ رایگان"))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = LLMClient(settings, client=client, retry_delay=0)

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.provider == "pollinations"
    assert str(seen[0].url) == settings.pollinations_endpoint
    payload = json.loads(seen[0].content)
    assert payload["model"] == "openai-fast"
    assert payload["referrer"] == "office-rahmatullah"


@pytest.mark.asyncio
async def test_openrouter_failure_falls_back_to_pollinations(settings):
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        host = request.url.host
        calls.append(host)
        if host == "openrouter.ai":
            return httpx.Response(503, text="upstream unavailable")
        return httpx.Response(200, json=_completion("پاسخ جایگزین"))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = LLMClient(replace(settings, openrouter_api_key="or-secret"), client=client, retry_delay=0)

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.provider == "pollinations"
    assert reply.text == "پاسخ جایگزین"
    assert calls[-1] == "text.pollinations.ai"
    assert calls.count("text.pollinations.ai") == 1


@pytest.mark.asyncio
async def test_pollinations_waits_and_retries_after_free_limit(settings, monkeypatch):
    calls: list[str] = []
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        if len(calls) == 1:
            return httpx.Response(
                402, text='{"error":{"message":"Retry after 3s"}}'
            )
        return httpx.Response(200, json=_completion("پاسخ بعد از صبر"))

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    monkeypatch.setattr("app.llm.asyncio.sleep", fake_sleep)
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = LLMClient(settings, client=client, retry_delay=0)

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.text == "پاسخ بعد از صبر"
    assert len(calls) == 2
    assert sleeps and sleeps[0] >= 4


@pytest.mark.asyncio
async def test_all_providers_failing_raises_persian_error(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="boom")

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = LLMClient(settings, client=client, retry_delay=0)

    with pytest.raises(LLMError) as excinfo:
        await llm.complete([{"role": "user", "content": "سلام"}])

    assert "هیچ‌کدام از مدل‌های هوش مصنوعی" in str(excinfo.value)


@pytest.mark.asyncio
async def test_empty_completion_is_an_error(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_completion("   "))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = LLMClient(settings, client=client, retry_delay=0)

    with pytest.raises(LLMError):
        await llm.complete([{"role": "user", "content": "سلام"}])


def test_status_reports_active_provider(settings):
    llm = LLMClient(settings, client=httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200))))
    status = llm.status()
    assert status["provider"] == "pollinations"
    assert status["model"] == "openai-fast"
    assert status["openrouter_configured"] is False


@pytest.mark.asyncio
async def test_groq_is_preferred_when_key_exists(settings):
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=_completion("پاسخ سریع Groq"))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = LLMClient(replace(settings, groq_api_key="gsk-test"), client=client, retry_delay=0)

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.provider == "groq"
    assert reply.text == "پاسخ سریع Groq"
    assert requests[0].url.host == "api.groq.com"
    assert requests[0].url.path == "/openai/v1/chat/completions"
    assert requests[0].headers["authorization"] == "Bearer gsk-test"
    payload = json.loads(requests[0].content)
    assert payload["model"] == "llama-3.3-70b-versatile"
    status = llm.status()
    assert status["provider"] == "groq"
    assert status["fast"] is True
    assert status["groq_active_model"] == "llama-3.3-70b-versatile"
    assert status["last_latency_ms"] is not None


@pytest.mark.asyncio
async def test_groq_falls_back_to_available_model(settings):
    models: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        model = json.loads(request.content)["model"]
        models.append(model)
        if model == "llama-3.3-70b-versatile":
            return httpx.Response(
                404,
                json={
                    "error": {
                        "message": "The model `llama-3.3-70b-versatile` has been decommissioned",
                        "code": "model_decommissioned",
                    }
                },
            )
        return httpx.Response(200, json=_completion("پاسخ مدل جایگزین"))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = LLMClient(replace(settings, groq_api_key="gsk-test"), client=client, retry_delay=0)

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.provider == "groq"
    assert reply.model == "openai/gpt-oss-120b"
    assert models == ["llama-3.3-70b-versatile", "openai/gpt-oss-120b"]
    assert llm.status()["groq_active_model"] == "openai/gpt-oss-120b"


@pytest.mark.asyncio
async def test_groq_failure_falls_back_to_pollinations(settings):
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.url.host == "api.groq.com":
            return httpx.Response(503, text="overloaded")
        return httpx.Response(200, json=_completion("پاسخ پشتیبان"))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = LLMClient(replace(settings, groq_api_key="gsk-test"), client=client, retry_delay=0)

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.provider == "pollinations"
    assert hosts[-1] == "text.pollinations.ai"


@pytest.mark.asyncio
async def test_groq_failure_falls_back_to_openrouter_when_configured(settings):
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.url.host == "api.groq.com":
            return httpx.Response(500, text="boom")
        return httpx.Response(200, json=_completion("پاسخ OpenRouter"))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = LLMClient(
        replace(settings, groq_api_key="gsk-test", openrouter_api_key="or-secret"),
        client=client,
        retry_delay=0,
    )

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.provider == "openrouter"
    assert hosts[-1] == "openrouter.ai"


@pytest.mark.asyncio
async def test_transcribe_uses_groq_whisper(settings):
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"text": "سلام، گزارش امروز آماده است."})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = LLMClient(replace(settings, groq_api_key="gsk-test"), client=client, retry_delay=0)

    result = await llm.transcribe(b"fake-webm", filename="voice.webm")

    assert result.text == "سلام، گزارش امروز آماده است."
    assert result.model == "whisper-large-v3"
    request = requests[0]
    assert request.url.path == "/openai/v1/audio/transcriptions"
    assert request.headers["authorization"] == "Bearer gsk-test"
    body = request.content
    assert b"whisper-large-v3" in body
    assert b'name="file"' in body
    assert b'name="language"' in body


@pytest.mark.asyncio
async def test_transcribe_without_key_is_a_persian_error(settings):
    llm = LLMClient(settings, client=httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200))))
    with pytest.raises(LLMError) as excinfo:
        await llm.transcribe(b"fake")
    assert "GROQ_API_KEY" in str(excinfo.value)


@pytest.mark.asyncio
async def test_warmup_picks_a_served_groq_model(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/openai/v1/models"
        return httpx.Response(
            200,
            json={"data": [{"id": "openai/gpt-oss-120b"}, {"id": "whisper-large-v3"}]},
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = LLMClient(replace(settings, groq_api_key="gsk-test"), client=client, retry_delay=0)

    await llm.warmup()

    status = llm.status()
    assert status["model"] == "openai/gpt-oss-120b"
    assert status["groq_active_model"] == "openai/gpt-oss-120b"


@pytest.mark.asyncio
async def test_explicit_provider_list_uses_groq_for_engineer(settings):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=_completion("پچ پیشنهادی"))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    llm = LLMClient(
        replace(settings, groq_api_key="groq-secret", groq_model="llama-test"),
        client=client,
        retry_delay=0,
    )

    reply = await llm.complete(
        [{"role": "user", "content": "خطا را اصلاح کن"}],
        providers=["groq", "openrouter", "pollinations"],
    )

    assert reply.provider == "groq"
    assert str(seen[0].url) == f"{settings.groq_base_url}/chat/completions"
    assert seen[0].headers["authorization"] == "Bearer groq-secret"
    assert json.loads(seen[0].content)["model"] == "llama-test"
