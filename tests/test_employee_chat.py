from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app
from tests.fakes import FakeBamyan, FakeComposio, ScriptedLLM


def _client(settings, replies: list[str]) -> TestClient:
    app = create_app(
        settings=settings,
        llm=ScriptedLLM(replies),
        composio=FakeComposio(),
        bamyan=FakeBamyan(),
    )
    return TestClient(app)


def test_employee_chat_history_is_independent_per_employee(settings):
    with _client(settings, ["پاسخ مدیر"]) as client:
        assert client.get("/api/employees/nobody/chat").status_code == 404

        manager = client.get("/api/employees/manager/chat").json()
        engineer = client.get("/api/employees/engineer/chat").json()

        assert manager["conversation"]["agent_id"] == "manager"
        assert engineer["conversation"]["agent_id"] == "engineer"
        assert manager["conversation"]["id"] != engineer["conversation"]["id"]
        assert manager["messages"] == []
        assert engineer["messages"] == []


def test_employee_chat_instant_mode_persists_reply_in_employee_memory(settings):
    with _client(settings, ["سلام، آماده‌ام."]) as client:
        response = client.post(
            "/api/employees/manager/chat",
            json={"content": "وضعیت کارهای امروزت چیست؟", "mode": "instant"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["mode"] == "instant"
        assert data["reply"]["agent_id"] == "manager"
        assert data["reply"]["content"] == "سلام، آماده‌ام."

        manager_messages = client.get("/api/employees/manager/chat").json()["messages"]
        assert [message["role"] for message in manager_messages] == ["user", "assistant"]
        assert manager_messages[0]["content"] == "وضعیت کارهای امروزت چیست؟"

        engineer_messages = client.get("/api/employees/engineer/chat").json()["messages"]
        assert engineer_messages == []


def test_employee_chat_task_mode_registers_cloud_worker_task(settings):
    with _client(settings, ["بدون برنامه"]) as client:
        response = client.post(
            "/api/employees/engineer/chat",
            json={"content": "یک تست کوچک برای سرویس بنویس", "mode": "task"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["mode"] == "task"
        assert data["task_id"]
        assert data["reply"]["task_id"] == data["task_id"]
        assert data["reply"]["agent_id"] == "engineer"
        assert data["task_id"] in data["reply"]["content"]
        assert data["task"]["prompt"].startswith("[دستور مستقیم به")
