from __future__ import annotations

import json

from dataclasses import replace

import httpx
import pytest

from app.mobilerun import MobileRunClient, MobileRunError


def _client(settings, handler, *, key: str = "dr_sk_test") -> MobileRunClient:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return MobileRunClient(replace(settings, mobilerun_api_key=key), client=client)


@pytest.mark.asyncio
async def test_status_without_key_reports_missing(settings):
    client = MobileRunClient(settings)
    status = await client.status()
    assert status["configured"] is False
    assert status["device_count"] == 0
    assert "MOBILERUN_API_KEY" in status["hint"]
    await client.aclose()


@pytest.mark.asyncio
async def test_list_devices_parses_items(settings):
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        assert request.headers["authorization"] == "Bearer dr_sk_test"
        return httpx.Response(
            200,
            json={
                "items": [
                    {"id": "dev_1", "model": "Pixel 9", "platform": "android", "status": "ready"}
                ]
            },
        )

    client = _client(settings, handler)
    devices = await client.list_devices()
    assert devices == [
        {"id": "dev_1", "name": "Pixel 9", "platform": "android", "status": "ready"}
    ]
    assert seen[0].startswith("https://api.mobilerun.ai/v1/devices")
    await client.aclose()


@pytest.mark.asyncio
async def test_run_task_posts_and_polls_until_success(settings, monkeypatch):
    monkeypatch.setattr("app.mobilerun.asyncio.sleep", _no_sleep)
    requests: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else {}
        requests.append((request.method, request.url.path, body))
        if request.url.path.endswith("/tasks"):
            return httpx.Response(200, json={"id": "task_1", "status": "queued"})
        return httpx.Response(
            200,
            json={
                "status": "completed",
                "succeeded": True,
                "output": "پست منتشر شد",
                "message": "done",
            },
        )

    client = _client(settings, handler)
    result = await client.run_task("پست جدید را منتشر کن", device_id="dev_1", wait_seconds=5)

    assert result["id"] == "task_1"
    assert result["succeeded"] is True
    assert result["output"] == "پست منتشر شد"
    post = requests[0]
    assert post[0] == "POST"
    assert post[2]["deviceId"] == "dev_1"
    assert post[2]["llmModel"] == "mobilerun/mobile-agent-fast"
    assert requests[1][1] == "/v1/tasks/task_1/status"
    await client.aclose()


@pytest.mark.asyncio
async def test_run_task_without_devices_raises_hint(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"items": [], "pagination": {"total": 0}})

    client = _client(settings, handler)
    with pytest.raises(MobileRunError) as excinfo:
        await client.run_task("یک سایت را باز کن")
    assert excinfo.value.code == "no_device"
    assert "cloud.mobilerun.ai" in excinfo.value.hint
    await client.aclose()


@pytest.mark.asyncio
async def test_auth_error_is_mapped(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": {"message": "invalid api key"}})

    client = _client(settings, handler, key="dr_sk_bad")
    status = await client.status()
    assert status["reachable"] is False
    assert "invalid api key" in status["error"]
    assert status["hint"]
    await client.aclose()


async def _no_sleep(_seconds: float) -> None:
    return None


@pytest.mark.asyncio
async def test_power_on_resumes_stopped_device_and_waits_until_ready(settings, monkeypatch):
    monkeypatch.setattr("app.mobilerun.asyncio.sleep", _no_sleep)
    calls: list[tuple[str, str]] = []
    state = {"value": "stopped"}

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        if request.url.path.endswith("/resume"):
            state["value"] = "ready"
            return httpx.Response(204)
        return httpx.Response(200, json={"id": "dev_1", "name": "Pixel", "state": state["value"]})

    client = _client(settings, handler)
    result = await client.power_on("dev_1", timeout=5)

    assert result["action"] == "started"
    assert result["state"] == "ready"
    assert calls[0] == ("GET", "/v1/devices/dev_1")
    assert calls[1] == ("POST", "/v1/devices/dev_1/resume")
    assert calls[-1] == ("GET", "/v1/devices/dev_1")
    await client.aclose()


@pytest.mark.asyncio
async def test_power_on_is_idempotent_when_device_is_ready(settings):
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        return httpx.Response(200, json={"id": "dev_1", "name": "Pixel", "state": "ready"})

    client = _client(settings, handler)
    result = await client.power_on("dev_1")

    assert result["action"] == "already_on"
    assert calls == ["/v1/devices/dev_1"]
    await client.aclose()


@pytest.mark.asyncio
async def test_power_off_stops_ready_device_and_waits(settings, monkeypatch):
    monkeypatch.setattr("app.mobilerun.asyncio.sleep", _no_sleep)
    calls: list[tuple[str, str]] = []
    state = {"value": "ready"}

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        if request.url.path.endswith("/stop"):
            state["value"] = "stopped"
            return httpx.Response(204)
        return httpx.Response(200, json={"id": "dev_1", "name": "Pixel", "state": state["value"]})

    client = _client(settings, handler)
    result = await client.power_off("dev_1", timeout=5)

    assert result["action"] == "stopped"
    assert result["state"] == "stopped"
    assert calls[1] == ("POST", "/v1/devices/dev_1/stop")
    await client.aclose()


@pytest.mark.asyncio
async def test_power_off_is_idempotent_when_device_is_stopped(settings):
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        return httpx.Response(200, json={"id": "dev_1", "state": "stopped"})

    client = _client(settings, handler)
    result = await client.power_off("dev_1")

    assert result["action"] == "already_off"
    assert calls == ["/v1/devices/dev_1"]
    await client.aclose()


@pytest.mark.asyncio
async def test_power_on_rejects_terminated_device(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"id": "dev_1", "state": "terminated"})

    client = _client(settings, handler)
    with pytest.raises(MobileRunError) as excinfo:
        await client.power_on("dev_1")
    assert excinfo.value.code == "power_blocked"
    await client.aclose()


@pytest.mark.asyncio
async def test_failed_boot_is_powered_off_again(settings, monkeypatch):
    monkeypatch.setattr("app.mobilerun.asyncio.sleep", _no_sleep)
    calls: list[tuple[str, str]] = []
    state = {"value": "stopped"}

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        if request.url.path.endswith("/resume"):
            state["value"] = "rebooting"
            return httpx.Response(204)
        if request.url.path.endswith("/stop"):
            state["value"] = "stopped"
            return httpx.Response(204)
        return httpx.Response(200, json={"id": "dev_1", "state": state["value"]})

    client = _client(settings, handler)
    with pytest.raises(MobileRunError) as excinfo:
        await client.power_on("dev_1", timeout=0)

    assert excinfo.value.code == "power_timeout"
    assert ("POST", "/v1/devices/dev_1/stop") in calls
    await client.aclose()
