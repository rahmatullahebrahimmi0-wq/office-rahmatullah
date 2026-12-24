"""Derive real employee presence from persisted task/step state.

Statuses are computed from SQLite, never from UI guesses:
- OFFLINE: the cloud worker is not running, so no employee can act.
- ERROR: the employee's most recent step failed inside the error window.
- WORKING: the employee has a step currently executing.
- THINKING: the employee owns the next pending step of a running task.
- WAITING: the employee is assigned to a queued/running task but not next.
- AVAILABLE: the employee finished work recently and can take a new task.
- IDLE: the employee has no active work and has been quiet for a while.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from .employees import EMPLOYEES, get_employee
from .store import Store

AVAILABLE = "AVAILABLE"
IDLE = "IDLE"
THINKING = "THINKING"
WORKING = "WORKING"
WAITING = "WAITING"
ERROR = "ERROR"
OFFLINE = "OFFLINE"

STATUS_LABELS = {
    AVAILABLE: "آماده",
    IDLE: "بی‌کار",
    THINKING: "در حال اندیشیدن",
    WORKING: "در حال کار",
    WAITING: "در انتظار نوبت",
    ERROR: "خطا",
    OFFLINE: "خارج از دسترس",
}

ERROR_WINDOW = timedelta(hours=1)


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _base_entry(employee_id: str) -> dict[str, Any]:
    employee = get_employee(employee_id)
    return {
        "agent_id": employee.id,
        "name": employee.name,
        "role": employee.role,
        "department": employee.department,
        "emoji": employee.emoji,
        "accent": employee.accent,
        "status": OFFLINE,
        "status_label": STATUS_LABELS[OFFLINE],
        "activity": "کارگر ابری در دسترس نیست",
        "task_id": "",
        "task_prompt": "",
        "step_id": "",
        "step_title": "",
        "progress": 0,
        "last_active_at": "",
        "stats": {
            "steps": 0,
            "completed": 0,
            "failed": 0,
            "tools_ok": 0,
            "tools_failed": 0,
            "duration_ms": 0,
        },
        "memory_count": 0,
        "conversation_id": "",
        "conversation_count": 0,
        "recent_memory": [],
    }


def _finish(
    entry: dict[str, Any],
    status: str,
    *,
    activity: str,
    progress: int = 0,
    task: dict[str, Any] | None = None,
    step: dict[str, Any] | None = None,
) -> dict[str, Any]:
    entry["status"] = status
    entry["status_label"] = STATUS_LABELS[status]
    entry["activity"] = activity
    entry["progress"] = max(0, min(int(progress), 100))
    if task:
        entry["task_id"] = task.get("id", "")
        entry["task_prompt"] = task.get("prompt", "")
    if step:
        entry["step_id"] = step.get("id", "")
        entry["step_title"] = step.get("title", "")
    return entry


def collect(
    store: Store,
    *,
    worker_online: bool,
    available_seconds: float = 900.0,
    now: datetime | None = None,
) -> dict[str, dict[str, Any]]:
    current = now or datetime.now(timezone.utc)
    activity = store.employee_activity()
    active_steps = store.list_active_steps()

    by_agent: dict[str, list[dict[str, Any]]] = {}
    pending_index: dict[str, int] = {}
    for step in active_steps:
        by_agent.setdefault(step["agent_id"], []).append(step)
        task_id = step["task_id"]
        if step["status"] == "pending":
            lowest = pending_index.get(task_id)
            if lowest is None or step["idx"] < lowest:
                pending_index[task_id] = step["idx"]

    presence: dict[str, dict[str, Any]] = {}
    for employee in EMPLOYEES:
        entry = _base_entry(employee.id)
        stats = activity.get(employee.id)
        if stats:
            entry["stats"] = {
                key: stats[key]
                for key in (
                    "steps",
                    "completed",
                    "failed",
                    "tools_ok",
                    "tools_failed",
                    "duration_ms",
                )
            }
            entry["last_active_at"] = stats.get("last_active_at", "")

        memory = store.list_employee_memory(employee.id, limit=3)
        entry["recent_memory"] = [
            {"kind": item["kind"], "content": item["content"][:400], "created_at": item["created_at"]}
            for item in memory
        ]
        entry["memory_count"] = store.count_employee_memory(employee.id)
        conversations = store.list_employee_conversations(employee.id, limit=1)
        if conversations:
            entry["conversation_id"] = conversations[0]["id"]
            entry["conversation_count"] = len(
                store.list_employee_conversations(employee.id, limit=50)
            )

        if not worker_online:
            presence[employee.id] = _finish(
                entry, OFFLINE, activity="کارگر ابری خاموش است؛ کارمندان نمی‌توانند کار کنند"
            )
            continue

        assigned = by_agent.get(employee.id, [])
        running = next((item for item in assigned if item["status"] == "running"), None)
        if running:
            presence[employee.id] = _finish(
                entry,
                WORKING,
                activity=running["title"] or "در حال اجرای گام",
                progress=65,
                task={"id": running["task_id"], "prompt": running.get("task_prompt", "")},
                step=running,
            )
            continue

        pending = next((item for item in assigned if item["status"] == "pending"), None)
        if pending:
            task_status = pending.get("task_status", "")
            is_next = pending_index.get(pending["task_id"]) == pending["idx"]
            if task_status == "running" and is_next:
                status = THINKING
                label = pending["title"] or "در حال بررسی گام"
            else:
                status = WAITING
                label = pending["title"] or "در انتظار نوبت"
            presence[employee.id] = _finish(
                entry,
                status,
                activity=label,
                progress=25 if status == THINKING else 10,
                task={"id": pending["task_id"], "prompt": pending.get("task_prompt", "")},
                step=pending,
            )
            continue

        failed_at = _parse_iso(stats.get("last_failed_at") if stats else "")
        if failed_at and current - failed_at <= ERROR_WINDOW:
            presence[employee.id] = _finish(
                entry,
                ERROR,
                activity="آخرین گام این کارمند خطا داد؛ بررسی لازم است",
            )
            continue

        last_active = _parse_iso(entry["last_active_at"])
        if last_active and current - last_active <= timedelta(seconds=available_seconds):
            presence[employee.id] = _finish(
                entry, AVAILABLE, activity="آمادهٔ دریافت کار تازه"
            )
        elif last_active:
            presence[employee.id] = _finish(entry, IDLE, activity="مدتی است کاری به این کارمند سپرده نشده")
        else:
            presence[employee.id] = _finish(entry, AVAILABLE, activity="آمادهٔ دریافت کار")
    return presence


def for_task(
    store: Store,
    task: dict[str, Any],
    *,
    worker_online: bool,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    steps = store.list_steps(task["id"])
    pending = [step for step in steps if step["status"] == "pending"]
    next_idx = min((step["idx"] for step in pending), default=None)
    states: list[dict[str, Any]] = []
    for step in steps:
        employee = get_employee(step["agent_id"])
        if not worker_online:
            status = OFFLINE
        elif step["status"] == "running":
            status = WORKING
        elif step["status"] == "failed":
            status = ERROR
        elif step["status"] == "completed":
            status = AVAILABLE
        elif task["status"] == "queued":
            status = WAITING
        elif step["idx"] == next_idx:
            status = THINKING
        else:
            status = WAITING
        states.append(
            {
                "agent_id": employee.id,
                "agent_name": employee.name,
                "department": employee.department,
                "step_idx": step["idx"],
                "step_status": step["status"],
                "status": status,
                "status_label": STATUS_LABELS[status],
            }
        )
    return states
