from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .utils import new_id, now_iso

NETWORK_LABELS = {
    "youtube": "یوتیوب",
    "facebook": "فیسبوک",
    "telegram": "تلگرام",
    "googledrive": "گوگل درایو",
}
ALLOWED_NETWORKS = set(NETWORK_LABELS)

TASK_FIELDS = {
    "status",
    "summary",
    "plan_json",
    "final_answer",
    "error",
    "started_at",
    "finished_at",
    "duration_ms",
}

STEP_FIELDS = {
    "status",
    "tool",
    "tool_input",
    "tool_ok",
    "tool_summary",
    "tool_detail",
    "report",
    "error",
    "started_at",
    "finished_at",
    "duration_ms",
}

SCHEDULE_FIELDS = {
    "name",
    "prompt",
    "time_of_day",
    "days_json",
    "networks_json",
    "timezone",
    "enabled",
    "updated_at",
    "last_run_at",
    "next_run_at",
    "last_task_id",
}

HEALING_FIELDS = {
    "status",
    "severity",
    "title",
    "error",
    "context",
    "analysis",
    "patch_json",
    "test_output",
    "tests_ok",
    "commit_sha",
    "pushed",
    "attempts",
    "auto",
    "report",
    "finished_at",
    "duration_ms",
    "updated_at",
}


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    prompt TEXT NOT NULL,
                    status TEXT NOT NULL,
                    summary TEXT DEFAULT '',
                    plan_json TEXT DEFAULT '',
                    final_answer TEXT DEFAULT '',
                    error TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    started_at TEXT DEFAULT '',
                    finished_at TEXT DEFAULT '',
                    duration_ms INTEGER DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS steps (
                    id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    idx INTEGER NOT NULL,
                    agent_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    title TEXT DEFAULT '',
                    instruction TEXT DEFAULT '',
                    tool TEXT DEFAULT '',
                    tool_input TEXT DEFAULT '',
                    status TEXT NOT NULL,
                    tool_ok INTEGER,
                    tool_summary TEXT DEFAULT '',
                    tool_detail TEXT DEFAULT '',
                    report TEXT DEFAULT '',
                    error TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    started_at TEXT DEFAULT '',
                    finished_at TEXT DEFAULT '',
                    duration_ms INTEGER DEFAULT 0,
                    FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_steps_task ON steps (task_id, idx);
                CREATE INDEX IF NOT EXISTS idx_tasks_created ON tasks (created_at DESC);
                CREATE TABLE IF NOT EXISTS schedules (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    time_of_day TEXT NOT NULL,
                    days_json TEXT NOT NULL DEFAULT '[]',
                    networks_json TEXT NOT NULL DEFAULT '[]',
                    timezone TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_run_at TEXT DEFAULT '',
                    next_run_at TEXT DEFAULT '',
                    last_task_id TEXT DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS schedule_runs (
                    id TEXT PRIMARY KEY,
                    schedule_id TEXT NOT NULL,
                    task_id TEXT DEFAULT '',
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (schedule_id) REFERENCES schedules (id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_schedules_due
                    ON schedules (enabled, next_run_at);
                CREATE INDEX IF NOT EXISTS idx_schedule_runs
                    ON schedule_runs (schedule_id, created_at DESC);
                CREATE TABLE IF NOT EXISTS healing_issues (
                    id TEXT PRIMARY KEY,
                    source TEXT NOT NULL DEFAULT 'system',
                    kind TEXT NOT NULL DEFAULT 'system',
                    severity TEXT NOT NULL DEFAULT 'medium',
                    title TEXT NOT NULL,
                    error TEXT DEFAULT '',
                    context TEXT DEFAULT '',
                    task_id TEXT DEFAULT '',
                    step_id TEXT DEFAULT '',
                    agent_id TEXT DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'recorded',
                    attempts INTEGER NOT NULL DEFAULT 0,
                    analysis TEXT DEFAULT '',
                    patch_json TEXT DEFAULT '',
                    test_output TEXT DEFAULT '',
                    tests_ok INTEGER,
                    commit_sha TEXT DEFAULT '',
                    pushed INTEGER NOT NULL DEFAULT 0,
                    auto INTEGER NOT NULL DEFAULT 1,
                    report TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    finished_at TEXT DEFAULT '',
                    duration_ms INTEGER DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS idx_healing_created
                    ON healing_issues (created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_healing_status
                    ON healing_issues (status, updated_at DESC);
                """
            )
            columns = {
                row["name"]
                for row in self._conn.execute("PRAGMA table_info(schedules)").fetchall()
            }
            if "networks_json" not in columns:
                self._conn.execute(
                    "ALTER TABLE schedules ADD COLUMN networks_json TEXT NOT NULL DEFAULT '[]'"
                )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # ----------------------------- tasks -----------------------------

    def create_task(self, prompt: str) -> dict[str, Any]:
        task_id = new_id("tsk_")
        created_at = now_iso()
        with self._lock:
            self._conn.execute(
                "INSERT INTO tasks (id, prompt, status, created_at) VALUES (?, ?, ?, ?)",
                (task_id, prompt, "queued", created_at),
            )
            self._conn.commit()
        return self.get_task(task_id)

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        row = self._conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return _task_row(row) if row else None

    def list_tasks(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [_task_row(row, brief=True) for row in rows]

    def update_task(self, task_id: str, **fields: Any) -> None:
        clean = {key: value for key, value in fields.items() if key in TASK_FIELDS}
        if not clean:
            return
        assignments = ", ".join(f"{key} = ?" for key in clean)
        with self._lock:
            self._conn.execute(
                f"UPDATE tasks SET {assignments} WHERE id = ?",
                (*clean.values(), task_id),
            )
            self._conn.commit()

    def count_tasks(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) AS total FROM tasks").fetchone()
        return int(row["total"]) if row else 0

    def stats(self, days: int = 7) -> dict[str, Any]:
        days = min(max(int(days), 1), 30)
        status_rows = self._conn.execute(
            "SELECT status, COUNT(*) AS total, COALESCE(SUM(duration_ms), 0) AS duration_ms "
            "FROM tasks GROUP BY status"
        ).fetchall()
        by_status = {str(row["status"]): int(row["total"]) for row in status_rows}
        total_tasks = sum(by_status.values())
        completed = by_status.get("completed", 0)
        failed = by_status.get("failed", 0)
        running = by_status.get("running", 0) + by_status.get("queued", 0)

        employee_rows = self._conn.execute(
            """
            SELECT agent_id,
                   MAX(agent_name) AS agent_name,
                   COUNT(*) AS steps,
                   SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed,
                   SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed,
                   SUM(CASE WHEN tool_ok = 1 THEN 1 ELSE 0 END) AS tools_ok,
                   SUM(CASE WHEN tool_ok = 0 THEN 1 ELSE 0 END) AS tools_failed,
                   COALESCE(SUM(duration_ms), 0) AS duration_ms
            FROM steps
            GROUP BY agent_id
            """
        ).fetchall()
        employees = [
            {
                "agent_id": row["agent_id"],
                "agent_name": row["agent_name"] or row["agent_id"],
                "steps": int(row["steps"] or 0),
                "completed": int(row["completed"] or 0),
                "failed": int(row["failed"] or 0),
                "tools_ok": int(row["tools_ok"] or 0),
                "tools_failed": int(row["tools_failed"] or 0),
                "duration_ms": int(row["duration_ms"] or 0),
            }
            for row in employee_rows
        ]

        today = datetime.now(timezone.utc).date()
        start = (today - timedelta(days=days - 1)).isoformat()
        daily_rows = self._conn.execute(
            """
            SELECT substr(created_at, 1, 10) AS day,
                   COUNT(*) AS total,
                   SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed,
                   SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed
            FROM tasks
            WHERE created_at >= ?
            GROUP BY day
            """,
            (start,),
        ).fetchall()
        daily_map = {str(row["day"]): row for row in daily_rows}
        daily = []
        for offset in range(days):
            day = (today - timedelta(days=days - 1 - offset)).isoformat()
            row = daily_map.get(day)
            daily.append(
                {
                    "date": day,
                    "total": int(row["total"]) if row else 0,
                    "completed": int(row["completed"]) if row else 0,
                    "failed": int(row["failed"]) if row else 0,
                }
            )

        tool_rows = self._conn.execute(
            """
            SELECT tool, COUNT(*) AS total,
                   SUM(CASE WHEN tool_ok = 1 THEN 1 ELSE 0 END) AS ok,
                   SUM(CASE WHEN tool_ok = 0 THEN 1 ELSE 0 END) AS failed
            FROM steps WHERE tool != '' GROUP BY tool ORDER BY total DESC LIMIT 12
            """
        ).fetchall()
        tools = [
            {
                "tool": row["tool"],
                "total": int(row["total"] or 0),
                "ok": int(row["ok"] or 0),
                "failed": int(row["failed"] or 0),
            }
            for row in tool_rows
        ]

        step_row = self._conn.execute(
            "SELECT COUNT(*) AS total, COALESCE(SUM(duration_ms), 0) AS duration_ms FROM steps"
        ).fetchone()
        schedule_row = self._conn.execute(
            "SELECT COUNT(*) AS total, "
            "SUM(CASE WHEN enabled = 1 THEN 1 ELSE 0 END) AS enabled FROM schedules"
        ).fetchone()

        return {
            "days": days,
            "tasks": {
                "total": total_tasks,
                "completed": completed,
                "failed": failed,
                "running": running,
                "success_rate": round(completed / total_tasks * 100) if total_tasks else 0,
            },
            "steps": {
                "total": int(step_row["total"] or 0) if step_row else 0,
                "duration_ms": int(step_row["duration_ms"] or 0) if step_row else 0,
            },
            "schedules": {
                "total": int(schedule_row["total"] or 0) if schedule_row else 0,
                "enabled": int(schedule_row["enabled"] or 0) if schedule_row else 0,
            },
            "employees": employees,
            "daily": daily,
            "tools": tools,
        }

    # ----------------------------- steps -----------------------------

    def create_step(
        self,
        *,
        task_id: str,
        idx: int,
        agent_id: str,
        agent_name: str,
        title: str,
        instruction: str,
        tool: str = "",
        tool_input: dict | None = None,
    ) -> dict[str, Any]:
        step_id = new_id("stp_")
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO steps
                    (id, task_id, idx, agent_id, agent_name, title, instruction, tool,
                     tool_input, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    step_id,
                    task_id,
                    idx,
                    agent_id,
                    agent_name,
                    title,
                    instruction,
                    tool,
                    json.dumps(tool_input or {}, ensure_ascii=False),
                    "pending",
                    now_iso(),
                ),
            )
            self._conn.commit()
        return self.get_step(step_id)

    def get_step(self, step_id: str) -> dict[str, Any] | None:
        row = self._conn.execute("SELECT * FROM steps WHERE id = ?", (step_id,)).fetchone()
        return _step_row(row) if row else None

    def list_steps(self, task_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM steps WHERE task_id = ? ORDER BY idx ASC", (task_id,)
        ).fetchall()
        return [_step_row(row) for row in rows]

    def update_step(self, step_id: str, **fields: Any) -> None:
        clean = {key: value for key, value in fields.items() if key in STEP_FIELDS}
        if not clean:
            return
        assignments = ", ".join(f"{key} = ?" for key in clean)
        with self._lock:
            self._conn.execute(
                f"UPDATE steps SET {assignments} WHERE id = ?",
                (*clean.values(), step_id),
            )
            self._conn.commit()

    # ---------------------------- schedules ----------------------------

    def create_schedule(
        self,
        *,
        name: str,
        prompt: str,
        time_of_day: str,
        days: list[int],
        networks: list[str] | None = None,
        timezone: str,
        enabled: bool,
        next_run_at: str,
    ) -> dict[str, Any]:
        schedule_id = new_id("sch_")
        timestamp = now_iso()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO schedules
                    (id, name, prompt, time_of_day, days_json, networks_json, timezone, enabled,
                     created_at, updated_at, next_run_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    schedule_id,
                    name,
                    prompt,
                    time_of_day,
                    json.dumps(sorted(set(days))),
                    json.dumps(sorted(set(networks or []))),
                    timezone,
                    1 if enabled else 0,
                    timestamp,
                    timestamp,
                    next_run_at,
                ),
            )
            self._conn.commit()
        return self.get_schedule(schedule_id) or {}

    def get_schedule(self, schedule_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM schedules WHERE id = ?", (schedule_id,)
        ).fetchone()
        return _schedule_row(row) if row else None

    def list_schedules(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM schedules ORDER BY time_of_day ASC, created_at ASC"
        ).fetchall()
        return [_schedule_row(row) for row in rows]

    def update_schedule(self, schedule_id: str, **fields: Any) -> None:
        clean = {key: value for key, value in fields.items() if key in SCHEDULE_FIELDS}
        if not clean:
            return
        assignments = ", ".join(f"{key} = ?" for key in clean)
        with self._lock:
            self._conn.execute(
                f"UPDATE schedules SET {assignments} WHERE id = ?",
                (*clean.values(), schedule_id),
            )
            self._conn.commit()

    def delete_schedule(self, schedule_id: str) -> bool:
        with self._lock:
            cursor = self._conn.execute(
                "DELETE FROM schedules WHERE id = ?", (schedule_id,)
            )
            self._conn.execute(
                "DELETE FROM schedule_runs WHERE schedule_id = ?", (schedule_id,)
            )
            self._conn.commit()
        return cursor.rowcount > 0

    def due_schedules(self, now_iso_value: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            """
            SELECT * FROM schedules
            WHERE enabled = 1 AND next_run_at != '' AND next_run_at <= ?
            ORDER BY next_run_at ASC
            """,
            (now_iso_value,),
        ).fetchall()
        return [_schedule_row(row) for row in rows]

    def add_schedule_run(
        self, schedule_id: str, task_id: str, status: str = "started"
    ) -> dict[str, Any]:
        run_id = new_id("run_")
        created_at = now_iso()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO schedule_runs (id, schedule_id, task_id, status, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (run_id, schedule_id, task_id, status, created_at),
            )
            self._conn.commit()
        return {
            "id": run_id,
            "schedule_id": schedule_id,
            "task_id": task_id,
            "status": status,
            "created_at": created_at,
        }

    def list_schedule_runs(self, schedule_id: str, limit: int = 10) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM schedule_runs WHERE schedule_id = ? "
            "ORDER BY created_at DESC LIMIT ?",
            (schedule_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]

    # --------------------------- self healing ---------------------------

    def create_healing_issue(
        self,
        *,
        title: str,
        kind: str = "system",
        source: str = "system",
        severity: str = "medium",
        error: str = "",
        context: dict[str, Any] | None = None,
        task_id: str = "",
        step_id: str = "",
        agent_id: str = "",
        status: str = "recorded",
        auto: bool = True,
    ) -> dict[str, Any]:
        issue_id = new_id("heal_")
        timestamp = now_iso()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO healing_issues
                    (id, source, kind, severity, title, error, context, task_id, step_id,
                     agent_id, status, auto, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    issue_id,
                    source,
                    kind,
                    severity,
                    title[:240],
                    error[:12000],
                    json.dumps(context or {}, ensure_ascii=False)[:20000],
                    task_id,
                    step_id,
                    agent_id,
                    status,
                    1 if auto else 0,
                    timestamp,
                    timestamp,
                ),
            )
            self._conn.commit()
        return self.get_healing_issue(issue_id) or {}

    def get_healing_issue(self, issue_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM healing_issues WHERE id = ?", (issue_id,)
        ).fetchone()
        return _healing_row(row) if row else None

    def list_healing_issues(
        self, limit: int = 40, status: str | None = None
    ) -> list[dict[str, Any]]:
        limit = min(max(int(limit), 1), 200)
        if status:
            rows = self._conn.execute(
                "SELECT * FROM healing_issues WHERE status = ? "
                "ORDER BY created_at DESC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM healing_issues ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [_healing_row(row) for row in rows]

    def update_healing_issue(self, issue_id: str, **fields: Any) -> None:
        clean = {key: value for key, value in fields.items() if key in HEALING_FIELDS}
        if not clean:
            return
        clean["updated_at"] = now_iso()
        assignments = ", ".join(f"{key} = ?" for key in clean)
        with self._lock:
            self._conn.execute(
                f"UPDATE healing_issues SET {assignments} WHERE id = ?",
                (*clean.values(), issue_id),
            )
            self._conn.commit()

    def healing_summary(self) -> dict[str, Any]:
        rows = self._conn.execute(
            "SELECT status, COUNT(*) AS total FROM healing_issues GROUP BY status"
        ).fetchall()
        by_status = {str(row["status"]): int(row["total"]) for row in rows}
        total = sum(by_status.values())
        terminal_ok = {"healthy", "healed", "skipped"}
        open_count = sum(
            count for status, count in by_status.items() if status not in terminal_ok
        )
        pushed_row = self._conn.execute(
            "SELECT COUNT(*) AS total FROM healing_issues WHERE pushed = 1"
        ).fetchone()
        last_row = self._conn.execute(
            "SELECT created_at FROM healing_issues ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        return {
            "total": total,
            "open": open_count,
            "healed": by_status.get("healed", 0) + by_status.get("healthy", 0),
            "failed": by_status.get("failed", 0),
            "pushed": int(pushed_row["total"] or 0) if pushed_row else 0,
            "by_status": by_status,
            "last_issue_at": last_row["created_at"] if last_row else "",
        }

    def mark_interrupted_tasks(self) -> int:
        with self._lock:
            cursor = self._conn.execute(
                """
                UPDATE tasks
                SET status = 'failed',
                    error = ?,
                    finished_at = ?
                WHERE status IN ('queued', 'running')
                """,
                ("اجرای این کار با راه‌اندازی مجدد سرور قطع شد.", now_iso()),
            )
            self._conn.commit()
        return cursor.rowcount


def _task_row(row: sqlite3.Row, brief: bool = False) -> dict[str, Any]:
    task = {
        "id": row["id"],
        "prompt": row["prompt"],
        "status": row["status"],
        "summary": row["summary"] or "",
        "created_at": row["created_at"],
        "started_at": row["started_at"] or "",
        "finished_at": row["finished_at"] or "",
        "duration_ms": row["duration_ms"] or 0,
        "error": row["error"] or "",
        "final_answer": row["final_answer"] or "",
    }
    plan_json = row["plan_json"] or ""
    task["plan"] = _load_json(plan_json, {})
    if brief:
        task["final_answer"] = task["final_answer"][:400]
    return task


def _schedule_row(row: sqlite3.Row) -> dict[str, Any]:
    days = _load_json(row["days_json"] or "[]", [])
    if not isinstance(days, list):
        days = []
    return {
        "id": row["id"],
        "name": row["name"],
        "prompt": row["prompt"],
        "time_of_day": row["time_of_day"],
        "days": [int(day) for day in days if str(day).isdigit()],
        "networks": [
            str(network)
            for network in _load_json(row["networks_json"] or "[]", [])
            if str(network) in ALLOWED_NETWORKS
        ],
        "timezone": row["timezone"],
        "enabled": bool(row["enabled"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "last_run_at": row["last_run_at"] or "",
        "next_run_at": row["next_run_at"] or "",
        "last_task_id": row["last_task_id"] or "",
    }


def _healing_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "source": row["source"],
        "kind": row["kind"],
        "severity": row["severity"],
        "title": row["title"],
        "error": row["error"] or "",
        "context": _load_json(row["context"] or "{}", {}),
        "task_id": row["task_id"] or "",
        "step_id": row["step_id"] or "",
        "agent_id": row["agent_id"] or "",
        "status": row["status"],
        "attempts": int(row["attempts"] or 0),
        "analysis": row["analysis"] or "",
        "patch": _load_json(row["patch_json"] or "[]", []),
        "test_output": row["test_output"] or "",
        "tests_ok": None if row["tests_ok"] is None else bool(row["tests_ok"]),
        "commit_sha": row["commit_sha"] or "",
        "pushed": bool(row["pushed"]),
        "auto": bool(row["auto"]),
        "report": row["report"] or "",
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "finished_at": row["finished_at"] or "",
        "duration_ms": int(row["duration_ms"] or 0),
    }


def _step_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "task_id": row["task_id"],
        "idx": row["idx"],
        "agent_id": row["agent_id"],
        "agent_name": row["agent_name"],
        "title": row["title"] or "",
        "instruction": row["instruction"] or "",
        "tool": row["tool"] or "",
        "tool_input": _load_json(row["tool_input"] or "", {}),
        "status": row["status"],
        "tool_ok": None if row["tool_ok"] is None else bool(row["tool_ok"]),
        "tool_summary": row["tool_summary"] or "",
        "tool_detail": row["tool_detail"] or "",
        "report": row["report"] or "",
        "error": row["error"] or "",
        "created_at": row["created_at"],
        "started_at": row["started_at"] or "",
        "finished_at": row["finished_at"] or "",
        "duration_ms": row["duration_ms"] or 0,
    }


def _load_json(raw: str, fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return fallback
