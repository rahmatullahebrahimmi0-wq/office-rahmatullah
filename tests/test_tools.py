from __future__ import annotations

import httpx
import pytest

from app.composio_client import ComposioError
from app.images import ImageStudio
from app.tools import ToolContext, catalog_for, parse_bing_results, run_tool
from tests.conftest import bing_html
from tests.fakes import FakeComposio, FakeMobile


def _ctx(settings, handler=None) -> ToolContext:
    def fallback(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, text="not found")

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler or fallback))
    return ToolContext(
        settings=settings,
        task_id="task-test",
        composio=FakeComposio(),
        http=http,
        images=ImageStudio(settings, client=http),
    )


def test_parse_bing_results_decodes_urls():
    html = bing_html(
        [
            {"title": "عنوان یک", "url": "https://example.com/one", "snippet": "خلاصه یک"},
            {"title": "عنوان دو", "url": "https://example.com/two", "snippet": "خلاصه دو"},
        ]
    )
    results = parse_bing_results(html, limit=5)
    assert [item["url"] for item in results] == [
        "https://example.com/one",
        "https://example.com/two",
    ]
    assert results[0]["title"] == "عنوان یک"


@pytest.mark.asyncio
async def test_web_search_returns_sources(settings):
    html = bing_html(
        [{"title": f"نتیجه {index}", "url": f"https://example.com/{index}", "snippet": "توضیح"} for index in range(3)]
    )

    def handler(request: httpx.Request) -> httpx.Response:
        assert "bing.com" in request.url.host
        return httpx.Response(200, text=html)

    outcome = await run_tool("web_search", {"query": "هوش مصنوعی", "limit": 3}, _ctx(settings, handler))
    assert outcome.ok
    assert "۳" in outcome.summary or "3" in outcome.summary
    assert "example.com/0" in outcome.detail
    assert outcome.payload[0]["title"] == "نتیجه 0"


@pytest.mark.asyncio
async def test_web_search_reports_empty_results(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html><body>no results</body></html>")

    outcome = await run_tool("web_search", {"query": "چیزی که نیست"}, _ctx(settings, handler))
    assert outcome.ok is False
    assert "نتیجه‌ای" in outcome.summary


@pytest.mark.asyncio
async def test_web_fetch_blocks_private_addresses(settings):
    outcome = await run_tool("web_fetch", {"url": "http://127.0.0.1/secret"}, _ctx(settings))
    assert outcome.ok is False
    assert "خصوصی یا محلی" in str(outcome.detail) or "خصوصی یا محلی" in outcome.summary


@pytest.mark.asyncio
async def test_save_read_and_list_files(settings):
    ctx = _ctx(settings)
    saved = await run_tool(
        "save_file",
        {"path": "reports/note.md", "content": "سلام دنیا"},
        ctx,
    )
    assert saved.ok
    assert (ctx.settings.workspace_dir / "task-test" / "reports" / "note.md").read_text(
        encoding="utf-8"
    ) == "سلام دنیا"
    assert saved.payload["url"] == "/files/task-test/reports/note.md"

    read = await run_tool("read_file", {"path": "reports/note.md"}, ctx)
    assert read.ok
    assert "سلام دنیا" in read.detail

    listing = await run_tool("list_files", {}, ctx)
    assert listing.ok
    assert "reports/note.md" in listing.detail


@pytest.mark.asyncio
async def test_save_file_rejects_path_traversal(settings):
    ctx = _ctx(settings)
    outcome = await run_tool("save_file", {"path": "../escape.md", "content": "x"}, ctx)
    assert outcome.ok is False
    assert not (ctx.settings.workspace_dir / "escape.md").exists()


@pytest.mark.asyncio
async def test_generate_image_saves_file(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "image.pollinations.ai"
        return httpx.Response(
            200,
            content=b"\xff\xd8\xff\xe0fake-jpeg",
            headers={"content-type": "image/jpeg"},
        )

    outcome = await run_tool(
        "generate_image",
        {"prompt": "minimal gold office, dark background", "size": "512x512"},
        _ctx(settings, handler),
    )
    assert outcome.ok
    path = settings.workspace_dir / "task-test" / outcome.payload["path"]
    assert path.exists()
    assert outcome.payload["url"].startswith("/files/task-test/")
    assert "![تصویر" in outcome.detail


@pytest.mark.asyncio
async def test_composio_tool_without_connection_returns_persian_hint(settings):
    ctx = _ctx(settings)
    ctx.composio = FakeComposio(
        execute_error=ComposioError(
            "حساب جیمیل در Composio متصل نیست.",
            code="not_connected",
            hint="از دکمهٔ اتصال استفاده کنید.",
        )
    )
    outcome = await run_tool(
        "gmail_send",
        {"to": "user@example.com", "subject": "سلام", "body": "متن"},
        ctx,
    )
    assert outcome.ok is False
    assert "جیمیل" in outcome.summary
    assert "راهنما" in outcome.detail
    assert outcome.meta["code"] == "not_connected"


@pytest.mark.asyncio
async def test_composio_tool_maps_arguments(settings):
    fake = FakeComposio(execute_data={"id": "msg-1", "threadId": "th-1"})
    ctx = _ctx(settings)
    ctx.composio = fake

    outcome = await run_tool(
        "gmail_send",
        {"to": "user@example.com", "subject": "گزارش", "body": "سلام"},
        ctx,
    )
    assert outcome.ok
    toolkit, slug, arguments = fake.calls[0]
    assert toolkit == "gmail"
    assert slug == "GMAIL_SEND_EMAIL"
    assert arguments["recipient_email"] == "user@example.com"
    assert arguments["subject"] == "گزارش"


def test_catalog_is_scoped_to_employee():
    researcher_tools = {item["id"] for item in catalog_for("researcher")}
    social_tools = {item["id"] for item in catalog_for("social")}
    assert {"gmail_send", "gmail_inbox", "web_search"} <= researcher_tools
    assert {"telegram_send", "facebook_post", "schedule_job"} <= social_tools
    assert "generate_image" not in social_tools
    assert {"mobile_power_on", "mobile_power_off"} <= social_tools
    assert {"mobile_power_on", "mobile_power_off"} <= researcher_tools


@pytest.mark.asyncio
async def test_mobile_power_tools_call_the_client(settings):
    mobile = FakeMobile()
    ctx = _ctx(settings)
    ctx.mobile = mobile

    on = await run_tool("mobile_power_on", {}, ctx)
    off = await run_tool("mobile_power_off", {"device_id": "dev_test"}, ctx)

    assert on.ok and off.ok
    assert mobile.calls == [("power_on", ""), ("power_off", "dev_test")]
    assert "روشن" in on.summary
    assert "خاموش" in off.summary
