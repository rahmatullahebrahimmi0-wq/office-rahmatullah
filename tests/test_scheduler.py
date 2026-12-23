from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from app.scheduler import ScheduleError, Scheduler, compute_next_run, normalize_days
from app.store import Store


class FakeOrchestrator:
    def __init__(self):
        self.started: list[str] = []
        self.bus = None

    def start(self, prompt: str) -> dict:
        self.started.append(prompt)
        return {"id": f"tsk_{len(self.started)}", "prompt": prompt, "status": "queued"}


def _scheduler(settings, tmp_path) -> Scheduler:
    store = Store(tmp_path / "scheduler.db")
    return Scheduler(
        store=store,
        orchestrator=FakeOrchestrator(),
        settings=settings,
        interval=999,
    )


def test_compute_next_run_tehran_daily():
    zone = ZoneInfo("Asia/Tehran")
    now = datetime(2026, 12, 23, 9, 0, tzinfo=timezone.utc)  # 12:30 Tehran
    next_run = compute_next_run(now, "18:30", [], zone)
    assert next_run == datetime(2026, 12, 23, 15, 0, tzinfo=timezone.utc)

    passed = compute_next_run(datetime(2026, 12, 23, 16, 0, tzinfo=timezone.utc), "18:30", [], zone)
    assert passed == datetime(2026, 12, 24, 15, 0, tzinfo=timezone.utc)


def test_compute_next_run_weekly_filter():
    zone = ZoneInfo("Asia/Tehran")
    now = datetime(2026, 12, 23, 9, 0, tzinfo=timezone.utc)  # Wednesday
    next_run = compute_next_run(now, "18:30", [4], zone)  # Thursday
    assert next_run == datetime(2026, 12, 24, 15, 0, tzinfo=timezone.utc)


def test_schedule_validation():
    with pytest.raises(ScheduleError):
        normalize_days([0, 8])
    with pytest.raises(ScheduleError):
        compute_next_run(datetime.now(timezone.utc), "25:00", [], timezone.utc)


@pytest.mark.asyncio
async def test_schedule_crud_and_tick_launch(settings, tmp_path):
    scheduler = _scheduler(settings, tmp_path)
    now = datetime(2026, 12, 23, 9, 0, tzinfo=timezone.utc)

    created = scheduler.create_schedule(
        name="انتشار روزانه",
        prompt="ویدیوی روزانه بساز",
        time_of_day="18:00",
        days=[],
        now=now,
    )
    assert created["next_run_at"] == "2026-12-23T14:30:00+00:00"  # 18:00 Tehran
    assert created["days"] == []

    before_due = datetime.fromisoformat(created["next_run_at"]) - timedelta(minutes=1)
    assert await scheduler.tick(before_due) == []
    assert scheduler.orchestrator.started == []

    due = datetime.fromisoformat(created["next_run_at"]) + timedelta(minutes=1)
    launched = await scheduler.tick(due)
    assert len(launched) == 1
    assert scheduler.orchestrator.started == ["ویدیوی روزانه بساز"]

    updated = scheduler.store.get_schedule(created["id"])
    assert updated["last_task_id"] == "tsk_1"
    assert updated["next_run_at"] == "2026-12-24T14:30:00+00:00"
    runs = scheduler.store.list_schedule_runs(created["id"])
    assert runs[0]["task_id"] == "tsk_1"

    disabled = scheduler.update_schedule(created["id"], enabled=False, now=due)
    assert disabled["enabled"] is False
    assert await scheduler.tick(due + timedelta(days=1)) == []
    assert len(scheduler.orchestrator.started) == 1

    assert scheduler.delete_schedule(created["id"]) is True
    assert scheduler.store.get_schedule(created["id"]) is None


@pytest.mark.asyncio
async def test_run_now_renders_date_placeholders(settings, tmp_path):
    scheduler = _scheduler(settings, tmp_path)
    now = datetime(2026, 12, 23, 9, 0, tzinfo=timezone.utc)
    created = scheduler.create_schedule(
        name="گزارش",
        prompt="گزارش {{date}} را در ساعت {{time}} بساز",
        time_of_day="18:00",
        days=[],
        now=now,
    )

    scheduler.run_now(created["id"], now=now)

    assert "2026-12-23" in scheduler.orchestrator.started[0]
    assert "12:30" in scheduler.orchestrator.started[0]
    status = scheduler.status()
    assert status["jobs"] == 1
    assert status["enabled_jobs"] == 1
