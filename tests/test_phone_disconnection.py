"""Phone-disconnection test: server-side work must survive losing the client.

The phone opens the live event stream, then goes offline. Background task
execution and video composition are owned by the server worker, so both must
reach a terminal state without any further request from the phone.
"""
from __future__ import annotations

import asyncio
import json
import time
from dataclasses import replace

from fastapi.testclient import TestClient

from app.main import create_app
from app.publishing import PublishingQueue
from app.store import Store
from app.video_studio import VideoStudio
from tests.fakes import FakeBamyan, FakeComposio, ScriptedLLM
from tests.test_video import FakeComposer, FakeImageStudio, FakeTTS

PLAN = json.dumps(
    {
        "summary": "دو گام پس‌زمینه",
        "steps": [
            {
                "agent": "writer",
                "title": "گام یک",
                "instruction": "گزارش نخست را بنویس",
                "tool": "none",
                "tool_input": {},
            },
            {
                "agent": "researcher",
                "title": "گام دو",
                "instruction": "گزارش دوم را بنویس",
                "tool": "none",
                "tool_input": {},
            },
        ],
    },
    ensure_ascii=False,
)
REPORT = "گزارش آزمایشی کارمند."
FINAL = "## نتیجه\nپاسخ نهایی آزمایشی."


class SlowLLM(ScriptedLLM):
    """Keeps the task alive long enough for the phone to disconnect mid-run."""

    def __init__(self, replies: list[str], delay: float = 0.15):
        super().__init__(replies)
        self.delay = delay

    async def complete(self, messages, **kwargs):
        await asyncio.sleep(self.delay)
        return await super().complete(messages, **kwargs)


def _wait_for_terminal(client: TestClient, task_id: str, timeout: float = 10.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        task = client.get(f"/api/tasks/{task_id}").json()["task"]
        if task["status"] in {"completed", "failed", "cancelled"}:
            return task
        time.sleep(0.03)
    raise AssertionError("task did not finish without the phone")


def _wait_for_video(store: Store, video_id: str, timeout: float = 10.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        job = store.get_video_job(video_id)
        if job and job["status"] in {"completed", "failed"}:
            return job
        time.sleep(0.03)
    raise AssertionError("video did not finish without the phone")


def test_background_task_and_video_survive_phone_disconnection(settings):
    resolved = replace(
        settings,
        media_worker_interval=0.02,
        media_worker_heartbeat_seconds=1.0,
    )
    store = Store(settings.data_dir / "phone-gone.db")
    studio = VideoStudio(
        settings=resolved,
        store=store,
        images=FakeImageStudio(),
        llm=None,
        tts=FakeTTS(),
        composer=FakeComposer(),
    )
    app = create_app(
        settings=resolved,
        llm=SlowLLM([PLAN, REPORT, FINAL]),
        composio=FakeComposio(),
        store=store,
        bamyan=FakeBamyan(),
        video_studio=studio,
        publishing=PublishingQueue(
            settings=resolved, store=store, composio=FakeComposio()
        ),
    )

    with TestClient(app) as client:
        created = client.post(
            "/api/tasks", json={"prompt": "کاری که باید بعد از قطع گوشی ادامه یابد"}
        )
        assert created.status_code == 202
        task_id = created.json()["task_id"]

        # The phone connects to the live stream and reads only the snapshot.
        with client.stream("GET", f"/api/tasks/{task_id}/events") as response:
            assert response.status_code == 200
            first = next(response.iter_lines())
            assert "snapshot" in first
        # Leaving the context closes the connection: the phone is now offline.

        live = client.get(f"/api/tasks/{task_id}").json()["task"]
        assert live["status"] in {"queued", "running"}, "task must still be in flight"

        finished = _wait_for_terminal(client, task_id)
        assert finished["status"] == "completed"
        assert finished["final_answer"]

        # Video composition is also server-owned; no client polls it while it runs.
        video = client.post(
            "/api/videos",
            json={"prompt": "ویدیوی آزمایشی بدون گوشی", "scenes": 1},
        )
        assert video.status_code == 202
        video_id = video.json()["job_id"]
        done = _wait_for_video(store, video_id)
        assert done["status"] == "completed"
        assert done["video_path"]

        health = client.get("/api/health").json()
        assert health["worker"]["online"] is True
        assert health["media_worker"]["online"] is True
        assert health["worker"]["independent_of_client"] is True
        assert health["media_worker"]["independent_of_client"] is True
