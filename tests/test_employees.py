from __future__ import annotations

import json
import time
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app import presence
from app.main import create_app
from app.store import Store
from tests.fakes import FakeBamyan, FakeComposio, ScriptedLLM

PLAN = json.dumps(
    {
        "summary": "پاسخ آزمایشی",
        "steps": [
            {
                "agent": "writer",
                "title": "نگارش",
                "instruction": "یک متن کوتاه بنویس",
                "tool": "none",
                "tool_input": {},
            }
        ],
    },
    ensure_ascii=False,
)
REPORT = "گزارش کارمند نویسنده برای حافظه."
FINAL = "## نتیجه\nپاسخ نهایی آزمایشی."


def _wait(client: TestClient, task_id: str, timeout: float = 8.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        task = client.get(f"/api/tasks/{task_id}").json()["task"]
        if task["status"] in {"completed", "failed", "cancelled"}:
            return task
        time.sleep(0.03)
    raise AssertionError("task did not finish")


def test_presence_derives_each_real_status(settings, tmp_path):
    store = Store(tmp_path / "presence.db")
    now = datetime.now(timezone.utc)

    offline = presence.collect(store, worker_online=False, now=now)
    assert {item["status"] for item in offline.values()} == {presence.OFFLINE}

    task = store.create_task("کار در جریان")
    store.update_task(task["id"], status="running")
    working = store.create_step(
        task_id=task["id"], idx=1, agent_id="writer", agent_name="نویسنده", title="نگارش", instruction="دستور"
    )
    store.update_step(working["id"], status="running")
    store.create_step(
        task_id=task["id"], idx=2, agent_id="researcher", agent_name="پژوهشگر", title="جستجو", instruction="دستور"
    )
    store.create_step(
        task_id=task["id"], idx=3, agent_id="cinema", agent_name="سینما", title="ویدیو", instruction="دستور"
    )

    failed_task = store.create_task("کار خطادار")
    store.update_task(failed_task["id"], status="completed")
    failed = store.create_step(
        task_id=failed_task["id"], idx=1, agent_id="archivist", agent_name="بایگانی", title="ذخیره", instruction="دستور"
    )
    store.update_step(
        failed["id"], status="failed", error="اتصال درایو قطع شد", finished_at=now.isoformat()
    )

    idle_task = store.create_task("کار قدیمی")
    store.update_task(idle_task["id"], status="completed")
    idle_step = store.create_step(
        task_id=idle_task["id"], idx=1, agent_id="social", agent_name="انتشار", title="انتشار", instruction="دستور"
    )
    old = (now - timedelta(hours=2)).isoformat()
    store.update_step(idle_step["id"], status="completed", report="انجام شد", finished_at=old)

    ready_task = store.create_task("کار تازه")
    store.update_task(ready_task["id"], status="completed")
    ready_step = store.create_step(
        task_id=ready_task["id"], idx=1, agent_id="engineer", agent_name="مهندس", title="کد", instruction="دستور"
    )
    store.update_step(ready_step["id"], status="completed", report="انجام شد", finished_at=now.isoformat())

    snapshot = presence.collect(store, worker_online=True, available_seconds=900, now=now)
    assert snapshot["writer"]["status"] == presence.WORKING
    assert snapshot["researcher"]["status"] == presence.THINKING
    assert snapshot["cinema"]["status"] == presence.WAITING
    assert snapshot["archivist"]["status"] == presence.ERROR
    assert snapshot["social"]["status"] == presence.IDLE
    assert snapshot["engineer"]["status"] == presence.AVAILABLE
    assert snapshot["manager"]["status"] == presence.AVAILABLE
    assert snapshot["writer"]["task_id"] == task["id"]
    assert snapshot["writer"]["department"] == "محتوا و نگارش"


def test_employees_and_tasks_api_expose_status_memory_and_history(settings):
    app = create_app(
        settings=settings,
        llm=ScriptedLLM([PLAN, REPORT, FINAL]),
        composio=FakeComposio(),
        bamyan=FakeBamyan(),
    )
    with TestClient(app) as client:
        employees = client.get("/api/employees").json()
        allowed = {
            presence.AVAILABLE,
            presence.IDLE,
            presence.THINKING,
            presence.WORKING,
            presence.WAITING,
            presence.ERROR,
            presence.OFFLINE,
        }
        assert employees["worker"]["online"] is True
        assert len(employees["employees"]) == 7
        for employee in employees["employees"]:
            assert employee["department"]
            assert employee["status"] in allowed
            assert "memory_count" in employee
            assert "conversation_count" in employee

        task_id = client.post("/api/tasks", json={"prompt": "یک متن کوتاه بنویس"}).json()["task_id"]
        task = _wait(client, task_id)
        assert task["status"] == "completed"

        employees = client.get("/api/employees").json()["employees"]
        writer = next(item for item in employees if item["id"] == "writer")
        assert writer["memory_count"] >= 1
        assert writer["conversation_count"] >= 1
        assert writer["conversation_id"]
        assert writer["status"] in {presence.AVAILABLE, presence.ERROR}
        assert writer["recent_memory"]

        manager = next(item for item in employees if item["id"] == "manager")
        assert manager["memory_count"] >= 1

        detail = client.get("/api/employees/writer").json()["employee"]
        assert detail["memory"]
        assert detail["conversations"]
        assert client.get("/api/employees/does-not-exist").status_code == 404

        listing = client.get("/api/tasks").json()
        assert listing["worker"]["online"] is True
        listed = next(item for item in listing["tasks"] if item["id"] == task_id)
        assert listed["checkpoint"] is None  # cleared on completion
        assert any(item["agent_id"] == "writer" for item in listed["employees"])

        health = client.get("/api/health").json()
        assert health["status"] == "ok"
        assert health["worker"]["online"] is True
        assert health["storage"]["engine"] == "sqlite"
        codes = {item["code"] for item in health["limitations"]}
        assert {"free_tier_sleep", "ephemeral_disk", "restart_recovery"} <= codes
        capabilities = {item["name"]: item["status"] for item in health["capabilities"]}
        assert capabilities["fastapi_api"] == "REAL"
        assert capabilities["sqlite_store"] == "REAL"
        assert capabilities["cloud_worker"] == "REAL"
        assert capabilities["persistent_storage"] == "DISABLED"
        assert capabilities["checkpoint_recovery"] == "REAL"
        assert set(capabilities.values()) <= {"REAL", "PARTIAL", "DISABLED", "WAITING"}

        status = client.get("/api/status").json()
        assert status["worker"]["online"] is True
        assert status["runtime"]["storage"]["engine"] == "sqlite"
        assert status["scheduler"]["independent_of_client"] is True



def test_all_seven_virtual_employees_have_distinct_adult_fictional_women_profiles():
    from app.employees import EMPLOYEES

    assert len(EMPLOYEES) == 7
    names = [employee.name for employee in EMPLOYEES]
    assert len(set(names)) == 7
    for employee in EMPLOYEES:
        prompt = employee.system_prompt()
        assert "زنِ بالغ" in prompt
        assert "شخصیت‌های کاملاً خیالی" in prompt
        assert employee.department
        assert employee.role
