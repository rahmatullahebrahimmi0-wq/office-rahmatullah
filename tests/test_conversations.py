from __future__ import annotations

import json
import re
import time
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.fakes import FakeBamyan, FakeComposio, ScriptedLLM

PLAN = json.dumps(
    {
        "summary": "پاسخ آزمایشی",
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
    ensure_ascii=False,
)


def _client(settings, replies=None):
    app = create_app(
        settings=settings,
        llm=ScriptedLLM(replies or ["پاسخ مدیر"]),
        composio=FakeComposio(),
        bamyan=FakeBamyan(),
    )
    return TestClient(app)


def _wait(client: TestClient, task_id: str, timeout: float = 8.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        task = client.get(f"/api/tasks/{task_id}").json()["task"]
        if task["status"] in {"completed", "failed", "cancelled"}:
            return task
        time.sleep(0.03)
    raise AssertionError("task did not finish")


def test_conversation_crud_search_and_persistence(settings):
    with _client(settings, ["سلام، در خدمتم."]) as client:
        created = client.post("/api/conversations", json={"title": "گفتگوی جدید"}).json()["conversation"]
        conversation_id = created["id"]

        response = client.post(
            f"/api/conversations/{conversation_id}/messages",
            json={"content": "سلام مدیر", "mode": "instant"},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["reply"]["content"] == "سلام، در خدمتم."
        assert payload["message"]["role"] == "user"

        detail = client.get(f"/api/conversations/{conversation_id}").json()
        assert [item["role"] for item in detail["messages"]] == ["user", "assistant"]
        assert detail["conversation"]["title"] == "سلام مدیر"

        search = client.get("/api/conversations", params={"q": "مدیر"}).json()
        assert any(item["id"] == conversation_id for item in search["conversations"])

        renamed = client.patch(
            f"/api/conversations/{conversation_id}", json={"title": "گفتگوی نام‌گذاری‌شده"}
        ).json()["conversation"]
        assert renamed["title"] == "گفتگوی نام‌گذاری‌شده"

        assert client.delete(f"/api/conversations/{conversation_id}").status_code == 200
        assert client.get(f"/api/conversations/{conversation_id}").status_code == 404


def test_task_mode_saves_final_answer_in_conversation(settings):
    with _client(settings, [PLAN, "گزارش کارمند", "پاسخ نهایی مدیر"]) as client:
        conversation_id = client.post("/api/conversations", json={}).json()["conversation"]["id"]
        response = client.post(
            f"/api/conversations/{conversation_id}/messages",
            json={"content": "یک متن کوتاه بنویس", "mode": "task"},
        )
        assert response.status_code == 200
        task_id = response.json()["task_id"]
        task = _wait(client, task_id)
        assert task["status"] == "completed"

        detail = client.get(f"/api/conversations/{conversation_id}").json()
        roles = [item["role"] for item in detail["messages"]]
        assert roles == ["user", "assistant"]
        assert "پاسخ نهایی مدیر" in detail["messages"][-1]["content"]
        assert detail["messages"][-1]["task_id"] == task_id


def test_upload_attachment_is_saved_and_served(settings):
    with _client(settings) as client:
        response = client.post(
            "/api/uploads",
            files={"file": ("report.txt", b"hello office", "text/plain")},
        )
        assert response.status_code == 201
        uploaded = response.json()
        assert uploaded["name"] == "report.txt"
        assert uploaded["url"].startswith("/files/uploads/")
        served = client.get(uploaded["url"])
        assert served.status_code == 200
        assert served.content == b"hello office"
        rejected = client.post(
            "/api/uploads",
            files={"file": ("attack.html", b"<script>alert(1)</script>", "text/html")},
        )
        assert rejected.status_code == 400


def test_optional_access_token_protects_api(settings):
    secured = replace(settings, office_access_token="secret-token")
    with _client(secured) as client:
        assert client.get("/api/tasks").status_code == 401
        assert client.get("/api/auth/me").json()["required"] is True
        assert client.post("/api/auth/login", json={"token": "wrong"}).status_code == 401
        login = client.post("/api/auth/login", json={"token": "secret-token"})
        assert login.status_code == 200
        assert client.get("/api/tasks").status_code == 200


def test_pwa_routes_are_available(settings):
    with _client(settings) as client:
        manifest = client.get("/manifest.webmanifest")
        assert manifest.status_code == 200
        assert manifest.json()["display"] == "standalone"
        worker = client.get("/sw.js")
        assert worker.status_code == 200
        assert re.search(r'const CACHE = "office-rahmatullah-v\d+"', worker.text)


def test_streaming_chat_persists_final_reply(settings):
    with _client(settings, ["پاسخ زنده و کامل مدیر"]) as client:
        conversation_id = client.post("/api/conversations", json={}).json()["conversation"]["id"]
        response = client.post(
            f"/api/conversations/{conversation_id}/stream",
            json={"content": "سلام", "mode": "instant"},
        )
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]
        frames = [
            json.loads(line[5:].strip())
            for line in response.text.splitlines()
            if line.startswith("data:")
        ]
        assert frames[0]["type"] == "meta"
        assert any(frame["type"] == "delta" for frame in frames)
        assert frames[-1]["type"] == "done"
        detail = client.get(f"/api/conversations/{conversation_id}").json()
        assert detail["messages"][-1]["content"] == "پاسخ زنده و کامل مدیر"
