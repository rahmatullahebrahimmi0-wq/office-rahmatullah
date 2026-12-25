from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.employees import (
    CONVERSATION_MEMORY_GUIDE,
    EMPLOYEES,
    MANAGER,
    PERSIAN_STYLE_GUIDE,
)
from app.main import create_app
from tests.fakes import FakeBamyan, FakeComposio, ScriptedLLM


def test_manager_and_every_employee_ship_the_style_and_memory_guides():
    assert len(EMPLOYEES) == 7
    assert MANAGER.id == "manager"
    assert {employee.id for employee in EMPLOYEES} == {
        "manager",
        "engineer",
        "cinema",
        "social",
        "researcher",
        "writer",
        "archivist",
    }

    for employee in EMPLOYEES:
        system = employee.system_prompt()
        assert system.startswith(f"تو {employee.name} هستی؛")
        assert employee.department in system
        assert PERSIAN_STYLE_GUIDE in system
        assert CONVERSATION_MEMORY_GUIDE in system
        assert "ساختار روشن" in system
        assert "خلاصهٔ گفتگوی قبلی" in system
        assert len(employee.prompt) > 250


def test_style_guide_asks_for_structured_and_accurate_persian():
    assert "فارسی معیار" in PERSIAN_STYLE_GUIDE
    assert "تیتر کوتاه" in PERSIAN_STYLE_GUIDE
    assert "از خودت نساز" in PERSIAN_STYLE_GUIDE
    assert "انجام نشد" in PERSIAN_STYLE_GUIDE
    assert "خلاصهٔ گفتگوی قبلی" in CONVERSATION_MEMORY_GUIDE
    assert "ناسازگار" in CONVERSATION_MEMORY_GUIDE


def _client(settings, replies: list[str]) -> tuple[TestClient, ScriptedLLM]:
    llm = ScriptedLLM(replies)
    app = create_app(
        settings=settings,
        llm=llm,
        composio=FakeComposio(),
        bamyan=FakeBamyan(),
    )
    return TestClient(app), llm


def test_employee_chat_sends_the_upgraded_system_prompt(settings):
    client, llm = _client(settings, ["آماده‌ام."])
    with client:
        response = client.post(
            "/api/employees/researcher/chat",
            json={"content": "وضعیت پژوهش‌های امروز چطور است؟", "mode": "instant"},
        )

    assert response.status_code == 200
    system = llm.calls[-1][0]
    assert system["role"] == "system"
    content = system["content"]
    assert "تو جستجوگر وب هستی؛" in content
    assert "دپارتمان «پژوهش»" in content
    assert PERSIAN_STYLE_GUIDE in content
    assert CONVERSATION_MEMORY_GUIDE in content
    assert "وضعیت فعلی:" in content


def test_manager_chat_sends_the_upgraded_system_prompt(settings):
    client, llm = _client(settings, ["پاسخ مدیر"])
    with client:
        conversation_id = client.post("/api/conversations", json={}).json()["conversation"]["id"]
        response = client.post(
            f"/api/conversations/{conversation_id}/messages",
            json={"content": "برنامهٔ امروز دفتر را بگو", "mode": "instant"},
        )

    assert response.status_code == 200
    content = llm.calls[-1][0]["content"]
    assert "تو مدیر دفتر هستی؛" in content
    assert PERSIAN_STYLE_GUIDE in content
    assert CONVERSATION_MEMORY_GUIDE in content


def test_voice_chat_sends_the_upgraded_system_prompt(settings):
    client, llm = _client(settings, ["سلام، در خدمتم."])
    with client:
        response = client.post(
            "/api/chat/instant",
            json={"message": "سلام", "history": []},
        )

    assert response.status_code == 200
    content = llm.calls[-1][0]["content"]
    assert PERSIAN_STYLE_GUIDE in content
    assert "گفت‌وگوی صوتی زنده" in content


@pytest.mark.asyncio
async def test_orchestrator_reports_use_the_employee_system_prompt(settings, tmp_path):
    from app.orchestrator import EventBus, Orchestrator
    from app.store import Store
    from app.employees import get_employee

    llm = ScriptedLLM(["گزارش کارمند"])
    store = Store(tmp_path / "prompt.db")
    import httpx

    orch = Orchestrator(
        settings=settings,
        store=store,
        llm=llm,
        composio=FakeComposio(),
        bus=EventBus(),
        http=httpx.AsyncClient(transport=httpx.MockTransport(lambda request: httpx.Response(404))),
        mobile=None,
    )
    task = store.create_task("یک متن کوتاه بنویس")
    plan = orch._normalize_plan(
        {
            "summary": "نقشه",
            "steps": [
                {
                    "agent": "writer",
                    "title": "نگارش",
                    "instruction": "متن کوتاه بنویس",
                    "tool": "none",
                    "tool_input": {},
                }
            ],
        },
        task["prompt"],
    )

    report = await orch._agent_report(
        employee=get_employee("writer"),
        task=task,
        plan=plan,
        step=plan.steps[0],
        tool="",
        tool_outcome=None,
        reports=[],
    )

    assert report == "گزارش کارمند"
    system = llm.calls[-1][0]["content"]
    assert system.startswith("تو نویسنده، مترجم و تولیدکنندهٔ محتوا هستی؛")
    assert PERSIAN_STYLE_GUIDE in system
    assert CONVERSATION_MEMORY_GUIDE in system
