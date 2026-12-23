from __future__ import annotations

import asyncio
import json
from dataclasses import replace

import httpx
import pytest

from app.composio_client import ComposioError
from app.healing import SelfHealingManager
from app.images import ImageStudio
from app.orchestrator import EventBus, Orchestrator
from app.store import Store
from tests.conftest import bing_html
from tests.fakes import FakeComposio, FakeMobile, ScriptedLLM


def _orchestrator(settings, tmp_path, llm, handler=None, composio=None, mobile=None) -> Orchestrator:
    def fallback(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, text="not found")

    store = Store(tmp_path / "office.db")
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler or fallback))
    return Orchestrator(
        settings=settings,
        store=store,
        llm=llm,
        composio=composio or FakeComposio(),
        bus=EventBus(),
        http=http,
        mobile=mobile,
    )


async def _run(orch: Orchestrator, prompt: str) -> tuple[str, list[dict]]:
    task = orch.start(prompt)
    queue = await orch.bus.subscribe(task["id"])
    runner = orch._running[task["id"]]
    await asyncio.wait_for(runner, timeout=10)
    events = []
    while not queue.empty():
        events.append(queue.get_nowait())
    return task["id"], events


def _plan(steps: list[dict], summary: str = "نقشهٔ آزمایشی") -> str:
    return json.dumps({"summary": summary, "steps": steps}, ensure_ascii=False)


@pytest.mark.asyncio
async def test_full_pipeline_with_search_and_reports(settings, tmp_path):
    html = bing_html(
        [
            {"title": "منبع یک", "url": "https://example.com/a", "snippet": "دربارهٔ هوش مصنوعی"},
            {"title": "منبع دو", "url": "https://example.com/b", "snippet": "روندهای ۲۰۲۶"},
        ]
    )

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=html)

    plan = _plan(
        [
            {
                "agent": "researcher",
                "title": "پژوهش زنده",
                "instruction": "دربارهٔ هوش مصنوعی جست‌وجو کن",
                "tool": "web_search",
                "tool_input": {"query": "هوش مصنوعی ۲۰۲۶", "limit": 2},
            },
            {
                "agent": "writer",
                "title": "نگارش گزارش",
                "instruction": "گزارش نهایی را بنویس",
                "tool": "none",
                "tool_input": {},
            },
        ]
    )
    llm = ScriptedLLM([plan, "گزارش پژوهش با دو منبع.", "گزارش نویسنده بر اساس پژوهش.", "پاسخ نهایی اتاق."])
    orch = _orchestrator(settings, tmp_path, llm, handler)

    task_id, events = await _run(orch, "دربارهٔ هوش مصنوعی گزارش بنویس")

    task = orch.store.get_task(task_id)
    steps = orch.store.list_steps(task_id)
    types = [event["type"] for event in events]

    assert task["status"] == "completed"
    assert task["final_answer"] == "پاسخ نهایی اتاق."
    assert len(steps) == 2
    assert steps[0]["tool"] == "web_search"
    assert steps[0]["tool_ok"] is True
    assert "example.com/a" in steps[0]["tool_detail"]
    assert steps[1]["status"] == "completed"
    assert "plan.created" in types
    assert types.count("step.started") == 2
    assert types.count("step.completed") == 2
    assert types[-1] == "task.completed"


@pytest.mark.asyncio
async def test_previous_report_placeholder_is_used_by_tool(settings, tmp_path):
    plan = _plan(
        [
            {
                "agent": "writer",
                "title": "تولید متن",
                "instruction": "متن گزارش را بنویس",
                "tool": "none",
                "tool_input": {},
            },
            {
                "agent": "archivist",
                "title": "ذخیرهٔ فایل",
                "instruction": "متن را در فایل ذخیره کن",
                "tool": "save_file",
                "tool_input": {"path": "report.md", "content": "{{previous_report}}"},
            },
        ]
    )
    llm = ScriptedLLM([plan, "متن تولیدشده برای ذخیره", "فایل ذخیره شد.", "نتیجهٔ نهایی"])
    orch = _orchestrator(settings, tmp_path, llm)

    task_id, _events = await _run(orch, "یک گزارش بنویس و ذخیره کن")

    steps = orch.store.list_steps(task_id)
    saved = settings.workspace_dir / task_id / "report.md"
    assert steps[1]["tool"] == "save_file"
    assert steps[1]["tool_ok"] is True
    assert saved.read_text(encoding="utf-8") == "متن تولیدشده برای ذخیره"
    assert "report.md" in steps[1]["report"] or "ذخیره" in steps[1]["report"]


@pytest.mark.asyncio
async def test_invalid_planner_output_falls_back_to_simple_plan(settings, tmp_path):
    llm = ScriptedLLM(["من JSON نمی‌دهم", "پاسخ کارمند", "پاسخ نهایی"])
    orch = _orchestrator(settings, tmp_path, llm)

    task_id, _events = await _run(orch, "یک متن کوتاه بنویس")

    task = orch.store.get_task(task_id)
    steps = orch.store.list_steps(task_id)
    assert task["status"] == "completed"
    assert task["plan"]["summary"].startswith("اجرای سادهٔ درخواست")
    assert len(steps) == 1
    assert steps[0]["agent_id"] == "writer"


@pytest.mark.asyncio
async def test_unknown_agent_and_tool_are_sanitized(settings, tmp_path):
    plan = _plan(
        [
            {
                "agent": "unknown-person",
                "title": "کار نامشخص",
                "instruction": "هر کاری",
                "tool": "telegram_send",
                "tool_input": {"chat_id": 1, "text": "x"},
            }
        ]
    )
    llm = ScriptedLLM([plan, "گزارش مدیر", "نهایی"])
    orch = _orchestrator(settings, tmp_path, llm)

    task_id, _events = await _run(orch, "یک کار")

    steps = orch.store.list_steps(task_id)
    assert steps[0]["agent_id"] == "manager"
    assert steps[0]["tool"] == ""
    assert steps[0]["status"] == "completed"


@pytest.mark.asyncio
async def test_tool_failure_is_reported_but_task_completes(settings, tmp_path):
    plan = _plan(
        [
            {
                "agent": "social",
                "title": "ارسال ایمیل",
                "instruction": "ایمیل را بفرست",
                "tool": "gmail_send",
                "tool_input": {
                    "to": "user@example.com",
                    "subject": "سلام",
                    "body": "متن",
                },
            }
        ]
    )
    composio = FakeComposio(
        execute_error=ComposioError(
            "حساب جیمیل در Composio متصل نیست؛ برای اجرا ابتدا آن را وصل کنید.",
            code="not_connected",
            hint="از دکمهٔ اتصال استفاده کنید.",
        )
    )
    llm = ScriptedLLM([plan, "ایمیل ارسال نشد؛ متن آماده است.", "نتیجه با محدودیت."])
    orch = _orchestrator(settings, tmp_path, llm, composio=composio)
    orch.healer = SelfHealingManager(
        settings=settings, store=orch.store, llm=llm, repo_dir=tmp_path
    )

    task_id, events = await _run(orch, "برای مدیر ایمیل بفرست")

    task = orch.store.get_task(task_id)
    steps = orch.store.list_steps(task_id)
    tool_events = [event for event in events if event["type"] == "step.tool"]

    assert task["status"] == "completed"
    assert steps[0]["tool_ok"] is False
    assert "متصل نیست" in steps[0]["tool_summary"]
    assert tool_events[0]["data"]["ok"] is False
    assert task["final_answer"] == "نتیجه با محدودیت."
    issues = orch.store.list_healing_issues()
    assert len(issues) == 1
    assert issues[0]["kind"] == "tool"
    assert issues[0]["status"] == "external"
    assert issues[0]["task_id"] == task_id


@pytest.mark.asyncio
async def test_unexpected_system_error_is_recorded_for_engineer(settings, tmp_path):
    llm = ScriptedLLM([])
    orch = _orchestrator(settings, tmp_path, llm)
    orch.healer = SelfHealingManager(
        settings=replace(settings, self_heal_enabled=False),
        store=orch.store,
        llm=llm,
        repo_dir=tmp_path,
    )

    async def boom(task):
        raise RuntimeError("خطای عمدی سیستم")

    orch._make_plan = boom
    task_id, _events = await _run(orch, "یک کار آزمایشی")

    task = orch.store.get_task(task_id)
    assert task["status"] == "failed"
    issues = orch.store.list_healing_issues()
    assert len(issues) == 1
    assert issues[0]["kind"] == "system"
    assert "خطای عمدی سیستم" in issues[0]["error"]
    assert issues[0]["task_id"] == task_id




@pytest.mark.asyncio
async def test_final_answer_gets_canonical_file_links(settings, tmp_path):
    plan = _plan(
        [
            {
                "agent": "writer",
                "title": "ساخت تصویر",
                "instruction": "تصویر قلم طلایی را بساز",
                "tool": "generate_image",
                "tool_input": {"prompt": "gold pen", "size": "512x512"},
            }
        ]
    )

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, content=b"\xff\xd8\xff\xe0fake-jpeg", headers={"content-type": "image/jpeg"}
        )

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    store = Store(tmp_path / "office.db")
    llm = ScriptedLLM([plan, "گزارش تصویر.", "تصویر در /files/tsk_madeup/pen.jpg ذخیره شد."])
    orch = Orchestrator(
        settings=settings,
        store=store,
        llm=llm,
        composio=FakeComposio(),
        bus=EventBus(),
        http=http,
        images=ImageStudio(settings, client=http),
    )

    task_id, _events = await _run(orch, "یک تصویر بساز")

    task = orch.store.get_task(task_id)
    steps = orch.store.list_steps(task_id)
    real_url = steps[0]["tool_detail"].split("](")[-1].rstrip(")")
    assert f"({real_url})" in task["final_answer"]
    assert "### فایل‌های تولیدشده" in task["final_answer"]
    assert f"/files/{task_id}/" in real_url


@pytest.mark.asyncio
async def test_mobile_action_powers_phone_on_then_off(settings, tmp_path):
    plan = _plan(
        [
            {
                "agent": "social",
                "title": "پست فیسبوک",
                "instruction": "در فیسبوک پست بگذار",
                "tool": "mobile_facebook",
                "tool_input": {"task": "یک پست کوتاه منتشر کن"},
            }
        ]
    )
    llm = ScriptedLLM([plan, "پست روی گوشی انجام شد.", "نتیجهٔ نهایی."])
    mobile = FakeMobile()
    orch = _orchestrator(settings, tmp_path, llm, mobile=mobile)

    task_id, events = await _run(orch, "در فیسبوک پست بگذار")

    task = orch.store.get_task(task_id)
    assert task["status"] == "completed"
    assert mobile.calls == [
        ("power_on", ""),
        ("run_task", "dev_test"),
        ("power_off", "dev_test"),
    ]
    power_events = [event for event in events if event["type"] == "mobile.power"]
    assert [event["data"]["action"] for event in power_events] == ["on", "off"]


@pytest.mark.asyncio
async def test_mobile_action_powers_phone_off_after_failure(settings, tmp_path):
    plan = _plan(
        [
            {
                "agent": "social",
                "title": "کار یوتیوب",
                "instruction": "در یوتیوب جستجو کن",
                "tool": "mobile_youtube",
                "tool_input": {"task": "یک ویدیو را جستجو کن"},
            }
        ]
    )
    llm = ScriptedLLM([plan, "گزارش خطا", "نتیجهٔ نهایی."])
    mobile = FakeMobile(run_error=RuntimeError("گوشی قطع شد"))
    orch = _orchestrator(settings, tmp_path, llm, mobile=mobile)

    task_id, _events = await _run(orch, "در یوتیوب جستجو کن")

    task = orch.store.get_task(task_id)
    steps = orch.store.list_steps(task_id)
    assert task["status"] == "completed"
    assert steps[0]["tool_ok"] is False
    assert mobile.calls[0] == ("power_on", "")
    assert mobile.calls[-1] == ("power_off", "dev_test")
    assert mobile.powered is False


@pytest.mark.asyncio
async def test_multiple_mobile_steps_share_one_power_cycle(settings, tmp_path):
    plan = _plan(
        [
            {
                "agent": "social",
                "title": "مرورگر",
                "instruction": "یک سایت را باز کن",
                "tool": "mobile_browser",
                "tool_input": {"task": "سایت را باز کن"},
            },
            {
                "agent": "social",
                "title": "یوتیوب",
                "instruction": "ویدیو را ببین",
                "tool": "mobile_youtube",
                "tool_input": {"task": "ویدیو را باز کن"},
            },
        ]
    )
    llm = ScriptedLLM([plan, "گزارش اول", "گزارش دوم", "نتیجهٔ نهایی"])
    mobile = FakeMobile()
    orch = _orchestrator(settings, tmp_path, llm, mobile=mobile)

    await _run(orch, "یک سایت را باز کن و در یوتیوب ویدیو ببین")

    assert mobile.calls == [
        ("power_on", ""),
        ("run_task", "dev_test"),
        ("run_task", "dev_test"),
        ("power_off", "dev_test"),
    ]


@pytest.mark.asyncio
async def test_mobile_power_failure_prevents_tool_and_credit_use(settings, tmp_path):
    plan = _plan(
        [
            {
                "agent": "researcher",
                "title": "مرورگر",
                "instruction": "سایت را باز کن",
                "tool": "mobile_browser",
                "tool_input": {"task": "سایت را باز کن"},
            }
        ]
    )
    llm = ScriptedLLM([plan, "گوشی آماده نشد.", "نتیجهٔ نهایی."])
    mobile = FakeMobile(power_error=RuntimeError("گوشی آفلاین است"))
    orch = _orchestrator(settings, tmp_path, llm, mobile=mobile)

    task_id, _events = await _run(orch, "سایت را باز کن")

    task = orch.store.get_task(task_id)
    steps = orch.store.list_steps(task_id)
    assert task["status"] == "completed"
    assert steps[0]["tool_ok"] is False
    assert "آماده نشد" in steps[0]["tool_summary"]
    assert mobile.calls == [("power_on", "")]
