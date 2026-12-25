"""Venice as the first image provider, with honest fallback when the wallet is empty."""
from __future__ import annotations

import base64
import dataclasses
import json

import httpx
import pytest

from app.images import ImageError, ImageStudio

WEBP = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 24
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 24


def _studio(settings, handler, **overrides) -> ImageStudio:
    resolved = dataclasses.replace(settings, **overrides)
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return ImageStudio(resolved, client=client, cloudflare_cooldown=300.0)


def _venice_ok(request: httpx.Request) -> httpx.Response:
    payload = json.loads(request.content)
    assert request.url.host == "api.venice.ai"
    assert request.url.path == "/api/v1/image/generate"
    assert payload["safe_mode"] is True
    assert payload["format"] == "webp"
    return httpx.Response(
        200,
        json={"images": [base64.b64encode(WEBP).decode()]},
        headers={"content-type": "application/json"},
    )


async def test_venice_generates_first_with_safe_mode(settings):
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.host)
        return _venice_ok(request)

    studio = _studio(settings, handler, venice_api_key="vn-key", venice_image_model="flux-2-pro")
    result = await studio.generate("پرترهٔ اداری خانم با کت رسمی", 768, 1024)
    assert seen == ["api.venice.ai"]
    assert result.provider == "venice"
    assert result.model == "flux-2-pro"
    assert result.content_type == "image/webp"
    assert result.content == WEBP
    assert studio.status()["preferred"] == "venice"


async def test_empty_wallet_falls_back_to_free_pollinations(settings):
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.host)
        if request.url.host == "api.venice.ai":
            return httpx.Response(402, json={"error": "Insufficient balance"})
        if request.url.host == "image.pollinations.ai":
            return httpx.Response(200, content=PNG, headers={"content-type": "image/png"})
        raise AssertionError(f"unexpected host {request.url.host}")

    studio = _studio(settings, handler, venice_api_key="vn-key")
    result = await studio.generate("پرترهٔ اداری", 768, 1024)
    assert seen == ["api.venice.ai", "image.pollinations.ai"]
    assert result.provider == "pollinations"
    assert result.content == PNG

    status = studio.status()
    assert status["venice_available"] is False
    assert status["preferred"] == "pollinations"
    assert "Venice" in status["venice_hint"]


async def test_rejected_venice_key_does_not_block_the_batch(settings):
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.host)
        if request.url.host == "api.venice.ai":
            return httpx.Response(401, json={"error": "bad key"})
        return httpx.Response(200, content=PNG, headers={"content-type": "image/png"})

    studio = _studio(settings, handler, venice_api_key="wrong")
    first = await studio.generate("پرتره", 512, 512)
    second = await studio.generate("پرترهٔ دوم", 512, 512)
    assert first.provider == second.provider == "pollinations"
    assert calls.count("api.venice.ai") == 1
    assert calls.count("image.pollinations.ai") == 2


async def test_balance_probe_reports_zero_credit_without_spending(settings):
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        assert request.url.path == "/api/v1/api_keys/rate_limits"
        return httpx.Response(
            200,
            json={
                "data": {
                    "accessPermitted": False,
                    "balances": {"USD": 0, "DIEM": 0},
                }
            },
        )

    studio = _studio(settings, handler, venice_api_key="vn-key")
    status = await studio.check(force=True)
    assert paths == ["/api/v1/api_keys/rate_limits"]
    assert status["venice_available"] is False
    assert status["venice_balance"] == {"USD": 0, "DIEM": 0}
    assert "اعتبار" in status["venice_hint"]


async def test_balance_probe_keeps_venice_available_when_funded(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"data": {"accessPermitted": True, "balances": {"USD": 5}}}
        )

    studio = _studio(settings, handler, venice_api_key="vn-key")
    status = await studio.check(force=True)
    assert status["venice_available"] is True
    assert status["venice_hint"] == ""


async def test_image_provider_pollinations_skips_venice(settings):
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.host)
        return httpx.Response(200, content=PNG, headers={"content-type": "image/png"})

    studio = _studio(settings, handler, venice_api_key="vn-key", image_provider="pollinations")
    result = await studio.generate("پرتره", 512, 512)
    assert result.provider == "pollinations"
    assert seen == ["image.pollinations.ai"]


async def test_all_providers_failing_mentions_venice_and_pollinations(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="boom")

    studio = _studio(settings, handler, venice_api_key="vn-key")
    with pytest.raises(ImageError) as excinfo:
        await studio.generate("پرتره", 512, 512)
    assert "Venice" in excinfo.value.hint
    assert "Pollinations" in excinfo.value.hint


async def test_cloudflare_error_is_not_attributed_to_venice(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.venice.ai":
            return httpx.Response(402, json={"error": "Insufficient balance"})
        if request.url.host == "api.cloudflare.com":
            return httpx.Response(403, json={"errors": [{"message": "workers ai not enabled"}]})
        return httpx.Response(200, content=PNG, headers={"content-type": "image/png"})

    studio = _studio(
        settings,
        handler,
        venice_api_key="vn-key",
        cloudflare_api_token="cf-token",
        cloudflare_account_id="cf-account",
    )
    result = await studio.generate("پرتره", 512, 512)
    status = studio.status()
    assert result.provider == "pollinations"
    assert "Venice" in status["venice_hint"]
    assert "Venice" not in status["cloudflare_error"]
    assert "workers ai" in status["cloudflare_error"]


async def test_preferred_skips_providers_that_already_failed(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.venice.ai":
            return httpx.Response(402, json={"error": "Insufficient balance"})
        if request.url.host == "api.cloudflare.com":
            return httpx.Response(403, json={"errors": [{"message": "Authentication error"}]})
        return httpx.Response(200, content=PNG, headers={"content-type": "image/png"})

    studio = _studio(
        settings,
        handler,
        venice_api_key="vn-key",
        cloudflare_api_token="cf-token",
        cloudflare_account_id="cf-account",
    )
    await studio.generate("پرتره", 512, 512)
    status = studio.status()
    assert status["preferred"] == "pollinations"
    assert status["provider"] == "pollinations"
