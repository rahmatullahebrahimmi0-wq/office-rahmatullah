from __future__ import annotations

import json

import httpx
import pytest

from app.bamyan import (
    BamyanClient,
    BamyanError,
    project_id,
    project_link,
    project_scenes,
    project_status,
)


def _client(settings, handler) -> BamyanClient:
    return BamyanClient(
        settings, client=httpx.AsyncClient(transport=httpx.MockTransport(handler))
    )


@pytest.mark.asyncio
async def test_status_reads_health_and_dashboard(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/health":
            return httpx.Response(200, json={"ok": True, "version": "2.6.0", "projects": 2})
        if request.url.path == "/api/dashboard":
            return httpx.Response(200, json={"total_projects": 4, "queue": [{"id": 1}]})
        return httpx.Response(404, json={"detail": "missing"})

    status = await _client(settings, handler).status(force=True)
    assert status["reachable"] is True
    assert status["version"] == "2.6.0"
    assert status["projects"] == 4
    assert status["queue"] == 1
    assert status["targets"] == ["youtube", "gdrive", "telegram"]


@pytest.mark.asyncio
async def test_status_stays_reachable_when_dashboard_fails(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/health":
            return httpx.Response(200, json={"ok": True, "version": "2.6.0", "projects": 2})
        return httpx.Response(500, text="dashboard broken")

    status = await _client(settings, handler).status(force=True)
    assert status["reachable"] is True
    assert status["version"] == "2.6.0"
    assert status["projects"] == 2
    assert status["error"]


@pytest.mark.asyncio
async def test_status_degrades_when_studio_is_offline(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("asleep", request=request)

    status = await _client(settings, handler).status(force=True)
    assert status["reachable"] is False
    assert "بامیان" in status["error"]


@pytest.mark.asyncio
async def test_create_series_and_read_status(settings):
    created_payloads: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and request.url.path == "/api/projects":
            created_payloads.append(json.loads(request.content))
            index = len(created_payloads)
            return httpx.Response(
                200,
                json={"ok": True, "project": {"id": f"p{index}", "status": "queued"}},
            )
        if request.method == "GET" and request.url.path == "/api/projects/p1":
            return httpx.Response(
                200,
                json={
                    "project": {
                        "id": "p1",
                        "status": "done",
                        "scenes": [{}, {}],
                        "video_url": "https://cdn.example.com/p1.mp4",
                    }
                },
            )
        if request.method == "POST" and request.url.path == "/api/projects/p1/publish/youtube":
            return httpx.Response(
                200, json={"ok": True, "link": "https://youtu.be/demo"}
            )
        return httpx.Response(404, json={"detail": "missing"})

    bamyan = _client(settings, handler)
    first = await bamyan.create_project(prompt="داستان کوتاه دربارهٔ بامیان", target_seconds=60)
    second = await bamyan.create_project(prompt="قسمت دوم داستان بامیان", target_seconds=60)

    assert project_id(first) == "p1"
    assert project_id(second) == "p2"
    assert created_payloads[0]["language"] == "fa"
    assert created_payloads[0]["target_seconds"] == 60

    project = await bamyan.wait_for_project("p1", wait_seconds=0)
    assert project_status(project) == "done"
    assert project_scenes(project) == 2
    assert project_link(project).endswith("p1.mp4")

    published = await bamyan.publish("p1", "youtube", {"title": "تست"})
    assert published["ok"] is True
    assert published["link"] == "https://youtu.be/demo"


@pytest.mark.asyncio
async def test_publish_rejects_unknown_target(settings):
    bamyan = _client(settings, lambda request: httpx.Response(200, json={}))
    with pytest.raises(BamyanError, match="پشتیبانی نمی‌شود"):
        await bamyan.publish("p1", "facebook", {})
