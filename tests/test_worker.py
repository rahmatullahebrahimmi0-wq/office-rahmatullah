from __future__ import annotations

import asyncio
import json
from dataclasses import replace

import httpx
import pytest

from app.llm import LLMReply
from app.orchestrator import EventBus, Orchestrator, Plan, PlanStep
from app.store import Store
from app.worker import CloudWorker
from tests.fakes import FakeComposio, ScriptedLLM

PLAN = json.dumps(
    {
        "summary": "دو گام آزمایشی",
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
FINAL = "## نتیجه\nپاسخ نهایی آزمایشی."


def _orchestrator(settings, tmp_path, llm, store=None) -> Orchestrator:
    def fallback(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, text="not found")

    store = store or Store(tmp_path / "worker.db")
    http = httpx.AsyncClient(transport=httpx.MockTransport(fallback))
    return Orchestrator(
        settings=settings,
        store=store,
        llm=llm,
        composio=FakeComposio(),
        bus=EventBus(),
        http=http,
    )


def _plan_state() -> dict:
    return Plan(
        summary="دو گام آزمایشی",
        steps=[
            PlanStep(agent_id="writer", title="گام یک", instruction="گزارش نخست را بنویس"),
            PlanStep(agent_id="researcher", title="گام دو", instruction="گزارش دوم را بنویس"),
        ],
    ).state()


def _seed_completed_step(store: Store, task_id: str, idx: int, report: str) -> dict:
    step = store.create_step(
        task_id=task_id,
        idx=idx,
        agent_id="writer",
        agent_name="نویسنده",
        title="گام یک",
        instruction="گزارش نخست را بنویس",
    )
    store.update_step(
        step["id"],
        status="completed",
        report=report,
        started_at="2026-12-24T20:00:00+00:00",
        finished_at="2026-12-24T20:00:01+00:00",
        duration_ms=1000,
    )
    return store.get_step(step["id"]) or step


@pytest.mark.asyncio
async def test_cloud_worker_heartbeat_and_status(settings, tmp_path):
    orch = _orchestrator(settings, tmp_path, ScriptedLLM(["unused"]))
    worker = CloudWorker(
        store=orch.store,
        orchestrator=orch,
        settings=settings,
        version="test",
        heartbeat_interval=999,
    )

    await worker.start()
    status = worker.status()
    assert status["online"] is True
    assert status["status"] == "online"
    assert status["independent_of_client"] is True
    assert status["worker_id"]
    state = orch.store.get_worker_state()
    assert state["status"] == "online"
    assert state["heartbeat_at"]

    await worker.stop()
    assert worker.status()["online"] is False
    assert orch.store.get_worker_state()["status"] == "offline"
    await orch.http.aclose()


@pytest.mark.asyncio
async def test_worker_recovers_and_skips_finished_steps(settings, tmp_path):
    store = Store(tmp_path / "worker.db")
    task = store.create_task("کار نیمه‌تمام")
    _seed_completed_step(store, task["id"], 1, "گزارش گام یک")
    # A crash left step 2 marked running; recovery must reuse it, not duplicate it.
    running = store.create_step(
        task_id=task["id"],
        idx=2,
        agent_id="researcher",
        agent_name="پژوهشگر",
        title="گام دو",
        instruction="گزارش دوم را بنویس",
    )
    store.update_step(running["id"], status="running", started_at="2026-12-24T20:00:02+00:00")
    store.update_task(task["id"], status="running", started_at="2026-12-24T20:00:00+00:00")
    store.save_checkpoint(
        task["id"],
        worker_id="old-worker",
        plan=_plan_state(),
        completed=[1],
        next_step_idx=2,
    )

    llm = ScriptedLLM(["گزارش گام دو پس از بازیابی", FINAL])
    orch = _orchestrator(settings, tmp_path, llm, store=store)
    worker = CloudWorker(
        store=store,
        orchestrator=orch,
        settings=settings,
        heartbeat_interval=999,
    )

    await worker.start()
    assert worker.last_recovery["resumed"] == [task["id"]]
    runner = orch._running[task["id"]]
    await asyncio.wait_for(runner, timeout=10)
    await worker.stop()

    finished = store.get_task(task["id"])
    steps = store.list_steps(task["id"])
    assert finished["status"] == "completed"
    assert [step["idx"] for step in steps] == [1, 2]
    assert steps[0]["report"] == "گزارش گام یک"
    assert steps[1]["report"] == "گزارش گام دو پس از بازیابی"
    assert store.get_checkpoint(task["id"]) is None
    # Only step 2 report + final synthesis should call the model.
    assert len(llm.calls) == 2
    await orch.http.aclose()


@pytest.mark.asyncio
async def test_worker_fails_task_after_max_resumes(settings, tmp_path):
    store = Store(tmp_path / "worker.db")
    task = store.create_task("کار حلقه‌ای")
    store.update_task(task["id"], status="running")
    store.save_checkpoint(
        task["id"], worker_id="old", plan=_plan_state(), completed=[], next_step_idx=1
    )
    for _ in range(settings.worker_max_resumes):
        store.bump_checkpoint_resumes(task["id"])

    orch = _orchestrator(settings, tmp_path, ScriptedLLM(["unused"]), store=store)
    worker = CloudWorker(
        store=store,
        orchestrator=orch,
        settings=settings,
        heartbeat_interval=999,
    )
    await worker.start()
    await worker.stop()

    failed = store.get_task(task["id"])
    assert failed["status"] == "failed"
    assert "حلقهٔ بی‌پایان" in failed["error"]
    assert store.get_checkpoint(task["id"]) is None
    assert task["id"] not in orch._running
    await orch.http.aclose()


@pytest.mark.asyncio
async def test_worker_disabled_marks_interrupted_tasks_failed(settings, tmp_path):
    store = Store(tmp_path / "worker.db")
    task = store.create_task("کار بی‌کارگر")
    store.update_task(task["id"], status="running")
    disabled = replace(settings, worker_enabled=False)
    orch = _orchestrator(disabled, tmp_path, ScriptedLLM(["unused"]), store=store)
    worker = CloudWorker(
        store=store,
        orchestrator=orch,
        settings=disabled,
        heartbeat_interval=999,
    )

    status = await worker.start()
    assert status["status"] == "disabled"
    assert store.get_task(task["id"])["status"] == "failed"
    await orch.http.aclose()


class _PlanThenBlockLLM(ScriptedLLM):
    def __init__(self, plan: str):
        super().__init__([plan])
        self.step_started = asyncio.Event()
        self.calls = 0

    async def complete(self, messages, *, temperature=0.6, max_tokens=1400, providers=None):
        self.calls += 1
        if self.calls == 1:
            return LLMReply(text=self.replies[0], provider="fake", model="fake", latency_ms=1)
        self.step_started.set()
        await asyncio.Event().wait()  # pragma: no cover - cancelled by shutdown
        return LLMReply(text="", provider="fake", model="fake", latency_ms=1)


@pytest.mark.asyncio
async def test_graceful_shutdown_keeps_task_resumable(settings, tmp_path):
    llm = _PlanThenBlockLLM(PLAN)
    orch = _orchestrator(settings, tmp_path, llm)
    task = orch.start("کار طولانی")

    await asyncio.wait_for(llm.step_started.wait(), timeout=5)
    await orch.shutdown()

    queued = orch.store.get_task(task["id"])
    assert queued["status"] == "queued"
    checkpoint = orch.store.get_checkpoint(task["id"])
    assert checkpoint is not None
    assert checkpoint["plan"]["steps"]
    await orch.http.aclose()
