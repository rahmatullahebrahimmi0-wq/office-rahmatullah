from __future__ import annotations

import json
from dataclasses import replace

import httpx
import pytest

from app.llm import LLMClient


def _completion(text: str) -> dict:
    return {
        "id": "test",
        "choices": [{"message": {"role": "assistant", "content": text}}],
    }


def _client(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


@pytest.mark.asyncio
async def test_429_on_groq_switches_to_venice_at_once(settings):
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.url.host == "api.groq.com":
            return httpx.Response(429, json={"error": {"message": "rate limit"}})
        if request.url.host == "api.venice.ai":
            return httpx.Response(200, json=_completion("پاسخ Venice"))
        return httpx.Response(500, text="unexpected host")

    llm = LLMClient(
        replace(settings, groq_api_key="gsk-a", venice_api_key="vn-secret"),
        client=_client(handler),
        retry_delay=0,
    )

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.provider == "venice"
    assert reply.text == "پاسخ Venice"
    assert reply.model == "venice-uncensored"
    hosts = [request.url.host for request in calls]
    assert hosts == ["api.groq.com", "api.venice.ai"]
    venice_call = calls[1]
    assert venice_call.url.path == "/api/v1/chat/completions"
    assert venice_call.headers["authorization"] == "Bearer vn-secret"
    assert json.loads(venice_call.content)["model"] == "venice-uncensored"


@pytest.mark.asyncio
async def test_429_on_first_groq_key_uses_second_key(settings):
    keys: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        key = request.headers["authorization"].removeprefix("Bearer ")
        keys.append(key)
        if key == "gsk-limited":
            return httpx.Response(429, text="quota")
        return httpx.Response(200, json=_completion("پاسخ کلید دوم"))

    llm = LLMClient(
        replace(settings, groq_api_key="gsk-limited, gsk-healthy"),
        client=_client(handler),
        retry_delay=0,
    )

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.provider == "groq"
    assert keys == ["gsk-limited", "gsk-healthy"]


@pytest.mark.asyncio
async def test_venice_and_gemini_limits_fall_through_to_openrouter(settings):
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.url.host in {"api.venice.ai", "generativelanguage.googleapis.com"}:
            return httpx.Response(429, text="too many requests")
        return httpx.Response(200, json=_completion("پاسخ OpenRouter"))

    llm = LLMClient(
        replace(
            settings,
            venice_api_key="vn-secret",
            gemini_api_key="gm-secret",
            openrouter_api_key="or-secret",
        ),
        client=_client(handler),
        retry_delay=0,
    )

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.provider == "openrouter"
    assert hosts == [
        "api.venice.ai",
        "generativelanguage.googleapis.com",
        "openrouter.ai",
    ]


@pytest.mark.asyncio
async def test_gemini_uses_openai_compatible_endpoint(settings):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=_completion("پاسخ Gemini"))

    llm = LLMClient(
        replace(settings, gemini_api_key="gm-secret"),
        client=_client(handler),
        retry_delay=0,
    )

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.provider == "gemini"
    request = seen[0]
    assert str(request.url) == (
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    )
    assert request.headers["authorization"] == "Bearer gm-secret"
    assert json.loads(request.content)["model"] == "gemini-2.5-flash"


@pytest.mark.asyncio
async def test_rejected_key_moves_to_the_next_provider(settings):
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.url.host == "api.groq.com":
            return httpx.Response(401, json={"error": {"message": "invalid api key"}})
        return httpx.Response(200, json=_completion("پاسخ جایگزین"))

    llm = LLMClient(
        replace(settings, groq_api_key="gsk-bad", venice_api_key="vn-secret"),
        client=_client(handler),
        retry_delay=0,
    )

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.provider == "venice"
    assert hosts.count("api.groq.com") == 1


@pytest.mark.asyncio
async def test_rate_limited_key_is_skipped_on_the_next_request(settings):
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.url.host == "api.groq.com":
            return httpx.Response(429, text="rate limit", headers={"Retry-After": "30"})
        return httpx.Response(200, json=_completion("پاسخ Venice"))

    llm = LLMClient(
        replace(settings, groq_api_key="gsk-a", venice_api_key="vn-secret"),
        client=_client(handler),
        retry_delay=0,
    )

    first = await llm.complete([{"role": "user", "content": "سلام"}])
    second = await llm.complete([{"role": "user", "content": "دوباره"}])

    assert first.provider == second.provider == "venice"
    assert hosts == ["api.groq.com", "api.venice.ai", "api.venice.ai"]
    assert llm.status()["cooling_down"] == [{"provider": "groq", "key_index": 1}]


@pytest.mark.asyncio
async def test_stream_switches_provider_after_429(settings):
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.url.host == "api.groq.com":
            return httpx.Response(429, text="rate limit")
        body = (
            'data: {"choices":[{"delta":{"content":"سلام "}}]}\n\n'
            'data: {"choices":[{"delta":{"content":"دنیا"}}]}\n\n'
            "data: [DONE]\n\n"
        )
        return httpx.Response(200, text=body, headers={"content-type": "text/event-stream"})

    llm = LLMClient(
        replace(settings, groq_api_key="gsk-a", openrouter_api_key="or-secret"),
        client=_client(handler),
        retry_delay=0,
    )

    tokens = [token async for token in llm.stream([{"role": "user", "content": "سلام"}])]

    assert "".join(tokens) == "سلام دنیا"
    assert hosts == ["api.groq.com", "openrouter.ai"]


@pytest.mark.asyncio
async def test_transcribe_uses_the_next_groq_key_after_rate_limit(settings):
    keys: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        key = request.headers["authorization"].removeprefix("Bearer ")
        keys.append(key)
        if key == "gsk-limited":
            return httpx.Response(429, text="quota")
        return httpx.Response(200, json={"text": "گزارش دوم"})

    llm = LLMClient(
        replace(settings, groq_api_key="gsk-limited,gsk-healthy"),
        client=_client(handler),
        retry_delay=0,
    )

    result = await llm.transcribe(b"fake-webm")

    assert result.text == "گزارش دوم"
    assert keys == ["gsk-limited", "gsk-healthy"]


def test_status_reports_the_whole_failover_chain(settings):
    llm = LLMClient(
        replace(
            settings,
            groq_api_key="gsk-a,gsk-b",
            venice_api_key="vn-secret",
            gemini_api_key="gm-secret",
            openrouter_api_key="or-secret",
        ),
        client=_client(lambda request: httpx.Response(200)),
    )

    status = llm.status()

    assert status["failover_chain"] == [
        "groq",
        "venice",
        "gemini",
        "openrouter",
        "pollinations",
    ]
    assert status["key_counts"] == {
        "groq": 2,
        "venice": 1,
        "gemini": 1,
        "openrouter": 1,
    }
    assert status["failover_configured"] == 4
    assert status["venice_configured"] is True
    assert status["gemini_configured"] is True


def _unknown_model(model: str) -> httpx.Response:
    return httpx.Response(
        404,
        json={
            "error": {
                "message": f"model '{model}' not found in available models",
                "code": "MODEL_NOT_FOUND",
            }
        },
    )


@pytest.mark.asyncio
async def test_unknown_venice_model_uses_the_next_listed_model(settings):
    models: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        model = json.loads(request.content)["model"]
        models.append(model)
        if model == "venice-uncensored":
            return _unknown_model(model)
        return httpx.Response(200, json=_completion("پاسخ مدل جایگزین"))

    llm = LLMClient(
        replace(settings, groq_api_key="", venice_api_key="vn-secret"),
        client=_client(handler),
        retry_delay=0,
    )

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert models == ["venice-uncensored", "venice-uncensored-1-2"]
    assert reply.provider == "venice"
    assert reply.model == "venice-uncensored-1-2"
    assert reply.text == "پاسخ مدل جایگزین"
    status = llm.status()
    assert status["venice_active_model"] == "venice-uncensored-1-2"
    assert "venice-uncensored-1-2" in status["venice_fallback_models"]


@pytest.mark.asyncio
async def test_dead_venice_model_is_skipped_on_the_next_call(settings):
    models: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        model = json.loads(request.content)["model"]
        models.append(model)
        if model == "venice-uncensored":
            return _unknown_model(model)
        return httpx.Response(200, json=_completion("ادامه"))

    llm = LLMClient(
        replace(settings, groq_api_key="", venice_api_key="vn-secret"),
        client=_client(handler),
        retry_delay=0,
    )

    await llm.complete([{"role": "user", "content": "یک"}])
    await llm.complete([{"role": "user", "content": "دو"}])

    assert models == ["venice-uncensored", "venice-uncensored-1-2", "venice-uncensored-1-2"]


@pytest.mark.asyncio
async def test_all_venice_models_missing_moves_to_the_next_provider(settings):
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.url.host == "api.venice.ai":
            return _unknown_model(json.loads(request.content)["model"])
        if request.url.host == "generativelanguage.googleapis.com":
            return httpx.Response(200, json=_completion("پاسخ Gemini"))
        return httpx.Response(500, text="unexpected host")

    llm = LLMClient(
        replace(
            settings,
            groq_api_key="",
            venice_api_key="vn-secret",
            gemini_api_key="gm-secret",
        ),
        client=_client(handler),
        retry_delay=0,
    )

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert reply.provider == "gemini"
    assert hosts == [
        "api.venice.ai",
        "api.venice.ai",
        "api.venice.ai",
        "generativelanguage.googleapis.com",
    ]


@pytest.mark.asyncio
async def test_venice_rate_limit_switches_provider_not_model(settings):
    models: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.venice.ai":
            models.append(json.loads(request.content)["model"])
            return httpx.Response(429, json={"error": {"message": "rate limit"}})
        return httpx.Response(200, json=_completion("پاسخ امن"))

    llm = LLMClient(
        replace(settings, groq_api_key="", venice_api_key="vn-secret"),
        client=_client(handler),
        retry_delay=0,
    )

    reply = await llm.complete([{"role": "user", "content": "سلام"}])

    assert models == ["venice-uncensored"]
    assert reply.provider == "pollinations"
