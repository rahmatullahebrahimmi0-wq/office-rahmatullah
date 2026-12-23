from __future__ import annotations

import base64
import json
from dataclasses import replace

import httpx
import pytest

from app.bamyan import BamyanClient
from app.composio_client import ComposioError
from app.scheduler import Scheduler
from app.store import Store
from app.tools import ToolContext, run_tool
from tests.fakes import FakeBamyan, FakeComposio


def _http(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


class ScriptedComposio:
    def __init__(self, responses: dict[str, object]):
        self.responses = responses
        self.calls: list[tuple[str, str, dict]] = []

    async def execute(self, toolkit: str, slug: str, arguments: dict):
        self.calls.append((toolkit, slug, arguments))
        value = self.responses.get(slug)
        if isinstance(value, Exception):
            raise value
        return value if value is not None else {"ok": True}


class FakeOrchestrator:
    def __init__(self):
        self.started: list[str] = []
        self.bus = None

    def start(self, prompt: str) -> dict:
        self.started.append(prompt)
        return {"id": "tsk_sched", "prompt": prompt, "status": "queued"}


@pytest.mark.asyncio
async def test_github_publish_falls_back_to_token_api(settings, tmp_path):
    resolved = replace(settings, github_token="gh-token", github_owner="")
    created: list[str] = []
    uploaded: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if request.method == "GET" and path == "/user":
            return httpx.Response(200, json={"login": "rahmat"})
        if request.method == "POST" and path == "/user/repos":
            created.append(json.loads(request.content)["name"])
            return httpx.Response(
                201,
                json={
                    "full_name": "rahmat/demo-project",
                    "html_url": "https://github.com/rahmat/demo-project",
                },
            )
        if request.method == "PUT" and "/contents/" in path:
            body = json.loads(request.content)
            decoded = base64.b64decode(body["content"]).decode("utf-8")
            assert decoded
            uploaded.append(path.split("/contents/", 1)[1])
            return httpx.Response(201, json={"content": {"path": uploaded[-1]}})
        return httpx.Response(404, json={"message": "not found"})

    project = resolved.workspace_dir / "task-test" / "project"
    project.mkdir(parents=True)
    (project / "main.py").write_text("print('hello')\n", encoding="utf-8")
    (project / "README.md").write_text("# Demo\n", encoding="utf-8")
    (project / ".env").write_text("SECRET=value\n", encoding="utf-8")

    ctx = ToolContext(
        settings=resolved,
        task_id="task-test",
        composio=FakeComposio(
            execute_error=ComposioError(
                "حساب گیت‌هاب در Composio متصل نیست.",
                code="not_connected",
                hint="حساب را وصل کنید.",
            )
        ),
        http=_http(handler),
    )
    outcome = await run_tool(
        "github_publish_project",
        {"repo": "demo-project", "description": "پروژه آزمایشی", "folder": "project"},
        ctx,
    )

    assert outcome.ok is True
    assert created == ["demo-project"]
    assert outcome.payload["source"] == "api"
    assert set(uploaded) == {"main.py", "README.md"}
    assert ".env" not in uploaded
    assert "rahmat/demo-project" in outcome.summary


@pytest.mark.asyncio
async def test_github_publish_uses_composio_and_base64(settings):
    composio = ScriptedComposio(
        {
            "GITHUB_CREATE_A_REPOSITORY_FOR_THE_AUTHENTICATED_USER": {
                "full_name": "rahmat/office-demo",
                "html_url": "https://github.com/rahmat/office-demo",
                "owner": {"login": "rahmat"},
            },
            "GITHUB_CREATE_OR_UPDATE_FILE_CONTENTS": {"content": {"path": "main.py"}},
        }
    )
    project = settings.workspace_dir / "task-test" / "app"
    project.mkdir(parents=True)
    (project / "main.py").write_text("print(1)\n", encoding="utf-8")

    ctx = ToolContext(
        settings=settings,
        task_id="task-test",
        composio=composio,
        http=_http(lambda request: httpx.Response(500)),
    )
    outcome = await run_tool(
        "github_publish_project",
        {"repo": "office-demo", "folder": "app"},
        ctx,
    )

    assert outcome.ok is True
    assert outcome.payload["source"] == "composio"
    upload_calls = [
        call for call in composio.calls if call[1] == "GITHUB_CREATE_OR_UPDATE_FILE_CONTENTS"
    ]
    main_call = next(call for call in upload_calls if call[2]["path"] == "main.py")
    assert main_call[2]["owner"] == "rahmat"
    assert base64.b64decode(main_call[2]["content"]).decode() == "print(1)\n"
    assert any(call[2]["path"] == "README.md" for call in upload_calls)


@pytest.mark.asyncio
async def test_cinema_tools_create_series_and_publish(settings):
    posts: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/api/health":
            return httpx.Response(200, json={"ok": True, "version": "2.6.0", "projects": 1})
        if path == "/api/dashboard":
            return httpx.Response(200, json={"total_projects": 1, "queue": []})
        if request.method == "POST" and path == "/api/projects":
            body = json.loads(request.content)
            posts.append(body)
            return httpx.Response(200, json={"project": {"id": f"p{len(posts)}", "status": "queued"}})
        if request.method == "POST" and path == "/api/projects/p1/publish/youtube":
            return httpx.Response(200, json={"ok": True, "link": "https://youtu.be/abc"})
        return httpx.Response(404, json={"detail": "missing"})

    bamyan = BamyanClient(settings, client=_http(handler))
    ctx = ToolContext(
        settings=settings,
        task_id="task-test",
        composio=FakeComposio(),
        http=_http(handler),
        bamyan=bamyan,
    )

    status = await run_tool("cinema_status", {}, ctx)
    assert status.ok is True
    assert "پروژه" in status.summary

    series = await run_tool(
        "cinema_create_series",
        {"prompt": "داستان سه قسمتی دربارهٔ تاریخ بامیان", "episodes": 2, "target_seconds": 45},
        ctx,
    )
    assert series.ok is True
    assert len(posts) == 2
    assert "قسمت 1 از 2" in posts[0]["prompt"]
    assert posts[1]["target_seconds"] == 45

    published = await run_tool(
        "cinema_publish",
        {"project_id": "p1", "target": "youtube", "title": "تست"},
        ctx,
    )
    assert published.ok is True
    assert "https://youtu.be/abc" in published.summary


@pytest.mark.asyncio
async def test_social_tools_use_defaults(settings):
    resolved = replace(
        settings,
        facebook_page_id="page-123",
        telegram_chat_id="@rahmat_channel",
    )
    composio = FakeComposio(execute_data={"id": "post-1", "url": "https://social/x"})
    ctx = ToolContext(
        settings=resolved,
        task_id="task-test",
        composio=composio,
        http=_http(lambda request: httpx.Response(500)),
    )

    facebook = await run_tool("facebook_post", {"message": "سلام دنیا"}, ctx)
    assert facebook.ok is True
    assert composio.calls[0][1] == "FACEBOOK_CREATE_POST"
    assert composio.calls[0][2]["page_id"] == "page-123"

    telegram = await run_tool("telegram_send", {"text": "پیام تست"}, ctx)
    assert telegram.ok is True
    assert composio.calls[1][2]["chat_id"] == "@rahmat_channel"

    youtube = await run_tool(
        "youtube_upload",
        {
            "video_path": "https://cdn.example.com/v.mp4",
            "title": "قسمت اول",
            "description": "توضیح",
            "tags": "سریال، بامیان",
        },
        ctx,
    )
    assert youtube.ok is True
    call = composio.calls[2]
    assert call[1] == "YOUTUBE_UPLOAD_VIDEO"
    assert call[2]["videoFilePath"].endswith("v.mp4")
    assert call[2]["tags"] == ["سریال", "بامیان"]


@pytest.mark.asyncio
async def test_schedule_job_tool_creates_real_schedule(settings, tmp_path):
    scheduler = Scheduler(
        store=Store(tmp_path / "schedule.db"),
        orchestrator=FakeOrchestrator(),
        settings=settings,
    )
    ctx = ToolContext(
        settings=settings,
        task_id="task-test",
        composio=FakeComposio(),
        http=_http(lambda request: httpx.Response(500)),
        scheduler=scheduler,
    )

    outcome = await run_tool(
        "schedule_job",
        {
            "name": "انتشار روزانه",
            "prompt": "هر روز ویدیو بساز و منتشر کن",
            "time": "18:00",
            "days": "۶,۷",
        },
        ctx,
    )

    assert outcome.ok is True
    schedules = scheduler.store.list_schedules()
    assert len(schedules) == 1
    assert schedules[0]["days"] == [6, 7]
    assert "اجرای بعدی" in outcome.summary

    listing = await run_tool("list_schedules", {}, ctx)
    assert listing.ok is True
    assert "انتشار روزانه" in listing.detail


@pytest.mark.asyncio
async def test_bamyan_unavailable_is_reported(settings):
    ctx = ToolContext(
        settings=settings,
        task_id="task-test",
        composio=FakeComposio(),
        http=_http(lambda request: httpx.Response(500)),
        bamyan=FakeBamyan(reachable=False),
    )
    outcome = await run_tool("cinema_status", {}, ctx)
    assert outcome.ok is False
    assert "در دسترس نیست" in outcome.summary
