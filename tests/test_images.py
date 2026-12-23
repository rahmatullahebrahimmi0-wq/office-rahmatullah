from __future__ import annotations

import base64
from dataclasses import replace

import httpx
import pytest

from app.images import ImageError, ImageStudio

PNG_BYTES = b"\x89PNG\r\n\x1a\nfake-png"


def _studio(settings, handler, **overrides) -> ImageStudio:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return ImageStudio(replace(settings, **overrides), client=client)


@pytest.mark.asyncio
async def test_cloudflare_generates_base64_image(settings):
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.host)
        assert request.url.path.endswith(
            "/ai/run/@cf/black-forest-labs/flux-1-schnell"
        )
        assert request.headers["authorization"] == "Bearer cf-token"
        return httpx.Response(
            200,
            json={
                "success": True,
                "result": {"image": base64.b64encode(PNG_BYTES).decode()},
            },
        )

    studio = _studio(
        settings,
        handler,
        cloudflare_api_token="cf-token",
        cloudflare_account_id="acct-1",
    )
    result = await studio.generate("gold office", width=768, height=768)

    assert result.provider == "cloudflare"
    assert result.content == PNG_BYTES
    assert result.model == "@cf/black-forest-labs/flux-1-schnell"
    assert calls == ["api.cloudflare.com"]
    assert studio.status()["provider"] == "cloudflare"
    assert studio.status()["cloudflare_available"] is True


@pytest.mark.asyncio
async def test_cloudflare_binary_response_is_saved(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, content=PNG_BYTES, headers={"content-type": "image/png"}
        )

    studio = _studio(
        settings,
        handler,
        cloudflare_api_token="cf-token",
        cloudflare_account_id="acct-1",
        cloudflare_image_model="@cf/stabilityai/stable-diffusion-xl-base-1.0",
    )
    result = await studio.generate("navy desk")

    assert result.content == PNG_BYTES
    assert result.content_type == "image/png"


@pytest.mark.asyncio
async def test_cloudflare_auth_error_falls_back_to_pollinations(settings):
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.url.host == "api.cloudflare.com":
            return httpx.Response(
                401, json={"success": False, "errors": [{"message": "Authentication error"}]}
            )
        return httpx.Response(
            200, content=PNG_BYTES, headers={"content-type": "image/png"}
        )

    studio = _studio(
        settings,
        handler,
        cloudflare_api_token="cf-token",
        cloudflare_account_id="acct-1",
    )
    result = await studio.generate("gold office")

    assert result.provider == "pollinations"
    assert hosts == ["api.cloudflare.com", "image.pollinations.ai"]
    status = studio.status()
    assert status["cloudflare_available"] is False
    assert "Workers AI" in status["hint"]


@pytest.mark.asyncio
async def test_pollinations_is_used_without_cloudflare_keys(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "image.pollinations.ai"
        return httpx.Response(
            200, content=PNG_BYTES, headers={"content-type": "image/png"}
        )

    studio = _studio(settings, handler)
    result = await studio.generate("gold office")

    assert result.provider == "pollinations"
    assert studio.status()["configured"] is False


@pytest.mark.asyncio
async def test_both_providers_failing_raises_persian_error(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="boom")

    studio = _studio(
        settings,
        handler,
        cloudflare_api_token="cf-token",
        cloudflare_account_id="acct-1",
    )
    with pytest.raises(ImageError) as excinfo:
        await studio.generate("gold office")
    assert "ساخت تصویر با هیچ سرویسی" in str(excinfo.value)


@pytest.mark.asyncio
async def test_check_marks_cloudflare_unavailable_without_generating(settings):
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        return httpx.Response(
            401, json={"success": False, "errors": [{"message": "Authentication error"}]}
        )

    studio = _studio(
        settings,
        handler,
        cloudflare_api_token="cf-token",
        cloudflare_account_id="acct-1",
    )
    status = await studio.check()
    assert status["cloudflare_available"] is False
    assert status["provider"] == "pollinations"
    assert status["last_error"] == "Authentication error"

    await studio.check()
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_check_probes_on_a_fresh_machine(settings, monkeypatch):
    """A low monotonic clock (fresh container) must not skip the first probe."""
    monkeypatch.setattr("app.images.time.monotonic", lambda: 5.0)
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        return httpx.Response(
            401, json={"success": False, "errors": [{"message": "Authentication error"}]}
        )

    studio = _studio(
        settings,
        handler,
        cloudflare_api_token="cf-token",
        cloudflare_account_id="acct-1",
    )
    status = await studio.check()
    assert calls and status["cloudflare_available"] is False
