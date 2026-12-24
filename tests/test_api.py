from __future__ import annotations

import json
import time

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.fakes import FakeBamyan, FakeComposio, ScriptedLLM

PLAN = json.dumps(
    {
        "summary": "نوشتن یک پاسخ کوتاه",
        "steps": [
            {
                "agent": "writer",
                "title": "نگارش پاسخ",
                "instruction": "یک متن کوتاه فارسی بنویس",
                "tool": "none",
                "tool_input": {},
            }
        ],
    },
    ensure_ascii=False,
)

REPORT = "سلام! این گزارش آزمایشی کارمند است."
FINAL = "## نتیجه\nاین پاسخ نهایی آزمایشی است."


@pytest.fixture
def client(settings):
    llm = ScriptedLLM([PLAN, REPORT, FINAL])
    app = create_app(
        settings=settings,
        llm=llm,
        composio=FakeComposio(),
        bamyan=FakeBamyan(),
    )
    with TestClient(app) as test_client:
        yield test_client, llm


def _wait_for_status(client: TestClient, task_id: str, timeout: float = 8.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        response = client.get(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        task = response.json()["task"]
        if task["status"] in {"completed", "failed", "cancelled"}:
            return task
        time.sleep(0.03)
    raise AssertionError("task did not finish in time")


def test_index_serves_persian_rtl_ui(client):
    test_client, _llm = client
    response = test_client.get("/")
    assert response.status_code == 200
    assert 'dir="rtl"' in response.text
    assert "دفتر کار هوشمند رحمت‌الله" in response.text
    assert "/static/app.js" in response.text
    for card in (
        "کدنویسی و گیت‌هاب",
        "ویدیوساز سریالی",
        "تحقیق و جستجو",
        "انتشار و زمان‌بندی",
        "گزارش‌ها و آمارها",
        "ارتباطات و پیام‌ها",
    ):
        assert card in response.text
    assert "گفتگوی صوتی یا متنی با مدیر دفتر" in response.text
    assert "شبکه‌های انتشار" in response.text
    assert "سلامت و خودترمیمی سیستم" in response.text
    assert "بررسی و ارتقای خودکار" in response.text


def test_office_3d_scene_is_wired(client):
    test_client, _llm = client
    index = test_client.get("/").text
    assert 'id="office3dContainer"' in index
    assert "three.min.js" in index
    assert "OrbitControls.js" in index
    assert 'id="employeeModal"' in index

    script = test_client.get("/static/app.js").text
    assert "/api/employees" in script
    assert "/api/tasks/${taskId}/events" in script
    assert "setOfficeEmployeeStatus" in script
    assert "openEmployeeModal" in script


def test_employees_and_status(client):
    test_client, _llm = client
    employees = test_client.get("/api/employees").json()
    assert len(employees["employees"]) == 7
    assert len(employees["tools"]) >= 10
    assert {item["id"] for item in employees["employees"]} == {
        "manager",
        "engineer",
        "cinema",
        "social",
        "researcher",
        "writer",
        "archivist",
    }

    status = test_client.get("/api/status").json()
    assert status["ok"] is True
    assert status["llm"]["provider"] == "fake"
    assert status["composio"]["configured"] is True
    assert status["composio"]["connections"]["gmail"]["connected"] is True
    assert status["bamyan"]["reachable"] is True
    assert status["scheduler"]["timezone"] == "Asia/Tehran"


def test_employees_stream_once(client):
    test_client, _llm = client
    response = test_client.get("/api/employees/stream?once=true")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.text.startswith("data: ")
    payload = json.loads(response.text.split("data: ", 1)[1].strip())
    assert len(payload["employees"]) == 7
    assert payload["employees"][0]["status"] in {
        "AVAILABLE", "IDLE", "THINKING", "WORKING", "WAITING", "ERROR", "OFFLINE",
    }


def test_task_lifecycle_and_sse(client):
    test_client, _llm = client
    response = test_client.post("/api/tasks", json={"prompt": "یک متن کوتاه بنویس"})
    assert response.status_code == 202
    task_id = response.json()["task_id"]

    task = _wait_for_status(test_client, task_id)
    assert task["status"] == "completed"
    assert task["final_answer"] == FINAL

    detail = test_client.get(f"/api/tasks/{task_id}").json()
    assert len(detail["steps"]) == 1
    assert detail["steps"][0]["report"] == REPORT
    assert detail["task"]["plan"]["steps"][0]["agent_id"] == "writer"

    events: list[dict] = []
    with test_client.stream("GET", f"/api/tasks/{task_id}/events") as stream:
        assert stream.status_code == 200
        for line in stream.iter_lines():
            if not line.startswith("data: "):
                continue
            events.append(json.loads(line[6:]))
            if events[-1]["type"] in {"task.completed", "task.failed", "task.cancelled"}:
                break

    assert events[0]["type"] == "snapshot"
    assert events[0]["data"]["task"]["id"] == task_id
    assert events[-1]["type"] == "task.completed"

    listing = test_client.get("/api/tasks?limit=10").json()
    assert listing["tasks"][0]["id"] == task_id

    cancel = test_client.post(f"/api/tasks/{task_id}/cancel").json()
    assert cancel["cancelled"] is False


def test_prompt_validation(client):
    test_client, _llm = client
    assert test_client.post("/api/tasks", json={"prompt": ""}).status_code == 422
    assert test_client.post("/api/tasks", json={"prompt": "   "}).status_code == 422
    assert test_client.post("/api/tasks", json={}).status_code == 422


def test_unknown_task_returns_404(client):
    test_client, _llm = client
    assert test_client.get("/api/tasks/tsk_missing").status_code == 404
    assert test_client.get("/api/tasks/tsk_missing/events").status_code == 404
    assert test_client.post("/api/tasks/tsk_missing/cancel").status_code == 404


def test_connect_permission_error_is_surfaced(client):
    test_client, _llm = client
    response = test_client.post("/api/connect/gmail")
    assert response.status_code == 403
    body = response.json()
    assert "Composio" in body["message"]
    assert "hint" in body

    unknown = test_client.post("/api/connect/unknown-service")
    assert unknown.status_code == 404


def test_health(client):
    test_client, _llm = client
    body = test_client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["version"]


def test_schedule_crud_and_run_now(client):
    test_client, _llm = client
    created = test_client.post(
        "/api/schedules",
        json={
            "name": "انتشار روزانه",
            "prompt": "هر روز یک ویدیو بساز و در تلگرام منتشر کن",
            "time": "18:00",
            "days": [6, 7],
            "enabled": True,
        },
    )
    assert created.status_code == 201
    body = created.json()
    schedule = body["schedule"]
    assert schedule["time_of_day"] == "18:00"
    assert schedule["days"] == [6, 7]
    assert schedule["next_run_local"]
    assert body["scheduler"]["jobs"] == 1
    assert body["scheduler"]["enabled_jobs"] == 1

    listing = test_client.get("/api/schedules").json()
    assert len(listing["schedules"]) == 1
    assert listing["scheduler"]["timezone"] == "Asia/Tehran"

    updated = test_client.patch(
        f"/api/schedules/{schedule['id']}",
        json={"time": "19:30", "days": [1, 2], "enabled": False},
    )
    assert updated.status_code == 200
    updated_schedule = updated.json()["schedule"]
    assert updated_schedule["time_of_day"] == "19:30"
    assert updated_schedule["enabled"] is False
    assert updated_schedule["days"] == [1, 2]

    run_now = test_client.post(f"/api/schedules/{schedule['id']}/run")
    assert run_now.status_code == 202
    assert run_now.json()["task"]["id"].startswith("tsk_")

    deleted = test_client.delete(f"/api/schedules/{schedule['id']}")
    assert deleted.status_code == 200
    assert test_client.patch(
        f"/api/schedules/{schedule['id']}", json={"enabled": True}
    ).status_code == 400
    assert test_client.post("/api/schedules/sch_missing/run").status_code == 404


def test_schedule_validation(client):
    test_client, _llm = client
    base = {"name": "کار", "prompt": "یک کار مفصل انجام بده"}
    assert test_client.post("/api/schedules", json={**base, "time": "25:00"}).status_code == 422
    assert test_client.post(
        "/api/schedules", json={**base, "time": "10:00", "days": [0, 3]}
    ).status_code == 422
    assert test_client.post("/api/schedules", json={**base, "time": "10:00", "days": [1, 1, 2]}).status_code == 201


def test_stats_endpoint_reports_daily_and_employees(client):
    test_client, _llm = client
    created = test_client.post("/api/tasks", json={"prompt": "یک متن کوتاه بنویس"})
    _wait_for_status(test_client, created.json()["task_id"])

    stats = test_client.get("/api/stats?days=7").json()
    assert stats["days"] == 7
    assert stats["tasks"]["total"] == 1
    assert stats["tasks"]["completed"] == 1
    assert stats["steps"]["total"] == 1
    assert len(stats["daily"]) == 7
    assert any(item["agent_id"] == "writer" for item in stats["employees"])


def test_schedule_networks_are_validated_and_persisted(client):
    test_client, _llm = client
    created = test_client.post(
        "/api/schedules",
        json={
            "name": "انتشار شبکه‌ها",
            "prompt": "ویدیو را در یوتیوب و تلگرام منتشر کن",
            "time": "20:15",
            "days": [1, 3],
            "networks": ["youtube", "telegram"],
        },
    )
    assert created.status_code == 201
    schedule = created.json()["schedule"]
    assert set(schedule["networks"]) == {"youtube", "telegram"}

    updated = test_client.patch(
        f"/api/schedules/{schedule['id']}",
        json={"networks": ["facebook", "googledrive"]},
    )
    assert updated.status_code == 200
    assert set(updated.json()["schedule"]["networks"]) == {"facebook", "googledrive"}

    invalid = test_client.post(
        "/api/schedules",
        json={
            "name": "نامعتبر",
            "prompt": "تست",
            "time": "20:15",
            "days": [1],
            "networks": ["instagram"],
        },
    )
    assert invalid.status_code == 422


def test_status_reports_voice_image_and_mobile_providers(client):
    test_client, _llm = client
    status = test_client.get("/api/status").json()
    assert status["llm"]["provider"] == "fake"
    assert "images" in status
    assert status["images"]["fallback"] == "pollinations"
    assert "mobile" in status
    assert status["mobile"]["configured"] is False


def test_instant_chat_returns_fast_reply(client):
    test_client, _llm = client
    response = test_client.post(
        "/api/chat/instant",
        json={"message": "سلام مدیر، امروز چه خبر؟", "history": []},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["reply"]
    assert payload["provider"] == "fake"
    assert "roundtrip_ms" in payload
    assert "fast" in payload


def test_instant_chat_rejects_empty_message(client):
    test_client, _llm = client
    response = test_client.post("/api/chat/instant", json={"message": ""})
    assert response.status_code == 422


def test_voice_transcribe_endpoint_uses_llm(client):
    test_client, llm = client
    response = test_client.post(
        "/api/voice/transcribe",
        files={"file": ("voice.webm", b"fake-audio", "audio/webm")},
        data={"language": "fa"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["text"] == "سلام مدیر"
    assert payload["model"] == "whisper-large-v3"
    assert llm.transcribed[0] == b"fake-audio"
