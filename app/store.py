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

CHECKPOINT_FIELDS = {
    "worker_id",
    "status",
    "plan_json",
    "completed_json",
    "next_step_idx",
    "resumed_count",
    "heartbeat_at",
    "updated_at",
}

WORKER_FIELDS = {
    "worker_id",
    "status",
    "pid",
    "version",
    "started_at",
    "heartbeat_at",
    "last_recovery_json",
    "updated_at",
}

VIDEO_FIELDS = {
    "task_id",
    "prompt",
    "title",
    "status",
    "stage",
    "progress",
    "scene_count",
    "plan_json",
    "completed_json",
    "next_stage_idx",
    "script_json",
    "assets_json",
    "audio_path",
    "video_path",
    "manifest_path",
    "pipeline",
    "voice_status",
    "worker_id",
    "resumed_count",
    "heartbeat_at",
    "error",
    "meta_json",
    "updated_at",
    "started_at",
    "finished_at",
    "duration_ms",
}

IMAGE_FIELDS = {
    "status",
    "label",
    "total",
    "completed",
    "failed",
    "prompts_json",
    "files_json",
    "errors_json",
    "width",
    "height",
    "worker_id",
    "resumed_count",
    "heartbeat_at",
    "error",
    "meta_json",
    "updated_at",
    "started_at",
    "finished_at",
    "duration_ms",
}

PUBLISH_FIELDS = {
    "video_job_id",
    "source_path",
    "target",
    "title",
    "description",
    "privacy",
    "chat_id",
    "page_id",
    "folder_id",
    "tags_json",
    "status",
    "provider",
    "attempts",
    "external_id",
    "link",
    "last_error",
    "result_json",
    "worker_id",
    "heartbeat_at",
    "updated_at",
    "started_at",
    "finished_at",
}


class _LockedCursor:
    """Cursor proxy that keeps SQLite stepping under the shared connection lock."""

    def __init__(self, cursor: sqlite3.Cursor, lock: threading.RLock):
        self._cursor = cursor
        self._lock = lock

    def fetchone(self):
        with self._lock:
            return self._cursor.fetchone()

    def fetchall(self):
        with self._lock:
            return self._cursor.fetchall()

    def fetchmany(self, size: int = 1):
        with self._lock:
            return self._cursor.fetchmany(size)

    def __iter__(self):
        with self._lock:
            rows = self._cursor.fetchall()
        return iter(rows)

    @property
    def rowcount(self) -> int:
        return self._cursor.rowcount

    @property
    def lastrowid(self):
        return self._cursor.lastrowid

    def close(self) -> None:
        with self._lock:
            self._cursor.close()


class _LockedConnection:
    """Serialize every call on the single connection shared by API and worker threads.

    SQLite tolerates one connection used from several threads only when the calls are
    serialized; otherwise a request-thread read can collide with a worker write and
    raise ``sqlite3.InterfaceError``.
    """

    def __init__(self, connection: sqlite3.Connection, lock: threading.RLock):
        self._connection = connection
        self._lock = lock

    def execute(self, sql: str, parameters: Any = ()) -> _LockedCursor:
        with self._lock:
            return _LockedCursor(self._connection.execute(sql, parameters), self._lock)

    def executescript(self, script: str) -> None:
        with self._lock:
            self._connection.executescript(script)

    def commit(self) -> None:
        with self._lock:
            self._connection.commit()

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    @property
    def row_factory(self):
        return self._connection.row_factory


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(path, check_same_thread=False, timeout=30.0)
        connection.row_factory = sqlite3.Row
        self._db_lock = threading.RLock()
        self._conn = _LockedConnection(connection, self._db_lock)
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
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    archived INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    task_id TEXT DEFAULT '',
                    provider TEXT DEFAULT '',
                    model TEXT DEFAULT '',
                    meta_json TEXT DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_conversations_updated
                    ON conversations (archived, updated_at DESC);
                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                    ON messages (conversation_id, created_at ASC);
                CREATE INDEX IF NOT EXISTS idx_messages_task
                    ON messages (task_id);
                CREATE TABLE IF NOT EXISTS conversation_summaries (
                    conversation_id TEXT PRIMARY KEY,
                    summary TEXT NOT NULL DEFAULT '',
                    covered_message_id TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS task_checkpoints (
                    task_id TEXT PRIMARY KEY,
                    worker_id TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'active',
                    plan_json TEXT NOT NULL DEFAULT '',
                    completed_json TEXT NOT NULL DEFAULT '[]',
                    next_step_idx INTEGER NOT NULL DEFAULT 0,
                    resumed_count INTEGER NOT NULL DEFAULT 0,
                    heartbeat_at TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_checkpoints_status
                    ON task_checkpoints (status, updated_at DESC);
                CREATE TABLE IF NOT EXISTS worker_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    worker_id TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'offline',
                    pid INTEGER NOT NULL DEFAULT 0,
                    version TEXT NOT NULL DEFAULT '',
                    started_at TEXT DEFAULT '',
                    heartbeat_at TEXT DEFAULT '',
                    last_recovery_json TEXT NOT NULL DEFAULT '{}',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS employee_memory (
                    id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    kind TEXT NOT NULL DEFAULT 'note',
                    content TEXT NOT NULL,
                    task_id TEXT DEFAULT '',
                    meta_json TEXT DEFAULT '{}',
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_employee_memory_agent
                    ON employee_memory (agent_id, created_at DESC);
                CREATE TABLE IF NOT EXISTS video_jobs (
                    id TEXT PRIMARY KEY,
                    task_id TEXT DEFAULT '',
                    prompt TEXT NOT NULL,
                    title TEXT DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'queued',
                    stage TEXT DEFAULT '',
                    progress INTEGER NOT NULL DEFAULT 0,
                    scene_count INTEGER NOT NULL DEFAULT 0,
                    plan_json TEXT NOT NULL DEFAULT '[]',
                    completed_json TEXT NOT NULL DEFAULT '[]',
                    next_stage_idx INTEGER NOT NULL DEFAULT 0,
                    script_json TEXT NOT NULL DEFAULT '[]',
                    assets_json TEXT NOT NULL DEFAULT '[]',
                    audio_path TEXT DEFAULT '',
                    video_path TEXT DEFAULT '',
                    manifest_path TEXT DEFAULT '',
                    pipeline TEXT NOT NULL DEFAULT 'ffmpeg+edge-tts+generated-scenes',
                    voice_status TEXT DEFAULT '',
                    worker_id TEXT DEFAULT '',
                    resumed_count INTEGER NOT NULL DEFAULT 0,
                    heartbeat_at TEXT DEFAULT '',
                    error TEXT DEFAULT '',
                    meta_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    started_at TEXT DEFAULT '',
                    finished_at TEXT DEFAULT '',
                    duration_ms INTEGER NOT NULL DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS idx_video_jobs_status
                    ON video_jobs (status, created_at);
                CREATE TABLE IF NOT EXISTS publish_jobs (
                    id TEXT PRIMARY KEY,
                    video_job_id TEXT DEFAULT '',
                    source_path TEXT DEFAULT '',
                    target TEXT NOT NULL,
                    title TEXT DEFAULT '',
                    description TEXT DEFAULT '',
                    privacy TEXT DEFAULT '',
                    chat_id TEXT DEFAULT '',
                    page_id TEXT DEFAULT '',
                    folder_id TEXT DEFAULT '',
                    tags_json TEXT NOT NULL DEFAULT '[]',
                    status TEXT NOT NULL DEFAULT 'queued',
                    provider TEXT NOT NULL DEFAULT 'composio',
                    attempts INTEGER NOT NULL DEFAULT 0,
                    external_id TEXT DEFAULT '',
                    link TEXT DEFAULT '',
                    last_error TEXT DEFAULT '',
                    result_json TEXT NOT NULL DEFAULT '{}',
                    worker_id TEXT DEFAULT '',
                    heartbeat_at TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    started_at TEXT DEFAULT '',
                    finished_at TEXT DEFAULT ''
                );
                CREATE INDEX IF NOT EXISTS idx_publish_jobs_status
                    ON publish_jobs (status, created_at);
                CREATE TABLE IF NOT EXISTS image_jobs (
                    id TEXT PRIMARY KEY,
                    label TEXT DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'queued',
                    total INTEGER NOT NULL DEFAULT 0,
                    completed INTEGER NOT NULL DEFAULT 0,
                    failed INTEGER NOT NULL DEFAULT 0,
                    prompts_json TEXT NOT NULL DEFAULT '[]',
                    files_json TEXT NOT NULL DEFAULT '[]',
                    errors_json TEXT NOT NULL DEFAULT '[]',
                    width INTEGER NOT NULL DEFAULT 1024,
                    height INTEGER NOT NULL DEFAULT 1024,
                    worker_id TEXT DEFAULT '',
                    resumed_count INTEGER NOT NULL DEFAULT 0,
                    heartbeat_at TEXT DEFAULT '',
                    error TEXT DEFAULT '',
                    meta_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    started_at TEXT DEFAULT '',
                    finished_at TEXT DEFAULT '',
                    duration_ms INTEGER NOT NULL DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS idx_image_jobs_status
                    ON image_jobs (status, created_at);
                CREATE TABLE IF NOT EXISTS media_worker_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    worker_id TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'offline',
                    pid INTEGER NOT NULL DEFAULT 0,
                    version TEXT NOT NULL DEFAULT '',
                    started_at TEXT DEFAULT '',
                    heartbeat_at TEXT DEFAULT '',
                    last_recovery_json TEXT NOT NULL DEFAULT '{}',
                    updated_at TEXT NOT NULL
                );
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
            conversation_columns = {
                row["name"]
                for row in self._conn.execute("PRAGMA table_info(conversations)").fetchall()
            }
            if "agent_id" not in conversation_columns:
                self._conn.execute(
                    "ALTER TABLE conversations ADD COLUMN agent_id TEXT NOT NULL DEFAULT ''"
                )
            message_columns = {
                row["name"]
                for row in self._conn.execute("PRAGMA table_info(messages)").fetchall()
            }
            if "agent_id" not in message_columns:
                self._conn.execute(
                    "ALTER TABLE messages ADD COLUMN agent_id TEXT NOT NULL DEFAULT ''"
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

    # --------------------------- conversations ---------------------------

    def create_conversation(self, title: str = "گفتگوی جدید", agent_id: str = "") -> dict[str, Any]:
        conversation_id = new_id("cnv_")
        timestamp = now_iso()
        with self._lock:
            self._conn.execute(
                "INSERT INTO conversations (id, title, created_at, updated_at, agent_id) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    conversation_id,
                    title.strip() or "گفتگوی جدید",
                    timestamp,
                    timestamp,
                    agent_id,
                ),
            )
            self._conn.commit()
        return self.get_conversation(conversation_id)

    def get_conversation(self, conversation_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
        return _conversation_row(row) if row else None

    def list_conversations(self, query: str = "", limit: int = 40) -> list[dict[str, Any]]:
        limit = min(max(int(limit), 1), 100)
        q = query.strip()
        if q:
            pattern = f"%{q}%"
            rows = self._conn.execute(
                """
                SELECT c.*, COUNT(m.id) AS message_count,
                       COALESCE((
                           SELECT content FROM messages
                           WHERE conversation_id = c.id
                           ORDER BY created_at DESC LIMIT 1
                       ), '') AS preview
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                WHERE c.title LIKE ? OR EXISTS (
                    SELECT 1 FROM messages sm
                    WHERE sm.conversation_id = c.id AND sm.content LIKE ?
                )
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                LIMIT ?
                """,
                (pattern, pattern, limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """
                SELECT c.*, COUNT(m.id) AS message_count,
                       COALESCE((
                           SELECT content FROM messages
                           WHERE conversation_id = c.id
                           ORDER BY created_at DESC LIMIT 1
                       ), '') AS preview
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [_conversation_row(row) for row in rows]

    def update_conversation(self, conversation_id: str, **fields: Any) -> None:
        clean = {
            key: value
            for key, value in fields.items()
            if key in {"title", "archived"}
        }
        if not clean:
            return
        clean["updated_at"] = now_iso()
        assignments = ", ".join(f"{key} = ?" for key in clean)
        with self._lock:
            self._conn.execute(
                f"UPDATE conversations SET {assignments} WHERE id = ?",
                (*clean.values(), conversation_id),
            )
            self._conn.commit()

    def delete_conversation(self, conversation_id: str) -> bool:
        with self._lock:
            cursor = self._conn.execute(
                "DELETE FROM conversations WHERE id = ?", (conversation_id,)
            )
            self._conn.execute(
                "DELETE FROM messages WHERE conversation_id = ?", (conversation_id,)
            )
            self._conn.execute(
                "DELETE FROM conversation_summaries WHERE conversation_id = ?",
                (conversation_id,),
            )
            self._conn.commit()
        return cursor.rowcount > 0

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        *,
        task_id: str = "",
        provider: str = "",
        model: str = "",
        agent_id: str = "",
        meta: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        message_id = new_id("msg_")
        timestamp = now_iso()
        clean_content = content.strip()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO messages
                    (id, conversation_id, role, content, task_id, provider, model,
                     agent_id, meta_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message_id,
                    conversation_id,
                    role,
                    clean_content,
                    task_id,
                    provider,
                    model,
                    agent_id,
                    json.dumps(meta or {}, ensure_ascii=False),
                    timestamp,
                ),
            )
            conversation = self._conn.execute(
                "SELECT title FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
            title = str(conversation["title"]) if conversation else ""
            if role == "user" and title in {"", "گفتگوی جدید"}:
                title = clean_content.replace("\n", " ")[:64] or "گفتگوی جدید"
                self._conn.execute(
                    "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                    (title, timestamp, conversation_id),
                )
            else:
                self._conn.execute(
                    "UPDATE conversations SET updated_at = ? WHERE id = ?",
                    (timestamp, conversation_id),
                )
            self._conn.commit()
        return self.get_message(message_id)

    def get_message(self, message_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM messages WHERE id = ?", (message_id,)
        ).fetchone()
        return _message_row(row) if row else None

    def list_messages(self, conversation_id: str, limit: int = 200) -> list[dict[str, Any]]:
        limit = min(max(int(limit), 1), 500)
        rows = self._conn.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC LIMIT ?",
            (conversation_id, limit),
        ).fetchall()
        return [_message_row(row) for row in rows]

    def list_recent_messages(
        self, conversation_id: str, limit: int = 60
    ) -> list[dict[str, Any]]:
        """Newest messages first from SQLite, returned in chronological order."""
        limit = min(max(int(limit), 1), 500)
        rows = self._conn.execute(
            "SELECT * FROM messages WHERE conversation_id = ? "
            "ORDER BY created_at DESC, rowid DESC LIMIT ?",
            (conversation_id, limit),
        ).fetchall()
        return [_message_row(row) for row in reversed(rows)]

    def get_conversation_summary(self, conversation_id: str) -> dict[str, str]:
        row = self._conn.execute(
            "SELECT summary, covered_message_id FROM conversation_summaries "
            "WHERE conversation_id = ?",
            (conversation_id,),
        ).fetchone()
        if not row:
            return {"summary": "", "covered_message_id": ""}
        return {
            "summary": row["summary"] or "",
            "covered_message_id": row["covered_message_id"] or "",
        }

    def save_conversation_summary(
        self, conversation_id: str, summary: str, covered_message_id: str = ""
    ) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO conversation_summaries
                    (conversation_id, summary, covered_message_id, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(conversation_id) DO UPDATE SET
                    summary = excluded.summary,
                    covered_message_id = excluded.covered_message_id,
                    updated_at = excluded.updated_at
                """,
                (conversation_id, summary.strip(), covered_message_id, now_iso()),
            )
            self._conn.commit()

    def delete_message(self, message_id: str) -> bool:
        with self._lock:
            cursor = self._conn.execute("DELETE FROM messages WHERE id = ?", (message_id,))
            self._conn.commit()
        return cursor.rowcount > 0

    def add_task_reply(self, task_id: str, content: str, *, failed: bool = False) -> dict[str, Any] | None:
        if not task_id or not content.strip():
            return None
        existing = self._conn.execute(
            "SELECT id FROM messages WHERE task_id = ? AND role = 'assistant' "
            "AND conversation_id IN (SELECT id FROM conversations WHERE agent_id = '') "
            "LIMIT 1",
            (task_id,),
        ).fetchone()
        if existing:
            return None
        user_row = self._conn.execute(
            "SELECT conversation_id FROM messages WHERE task_id = ? AND role = 'user' "
            "AND conversation_id IN (SELECT id FROM conversations WHERE agent_id = '') "
            "ORDER BY created_at ASC LIMIT 1",
            (task_id,),
        ).fetchone()
        if not user_row:
            return None
        return self.add_message(
            str(user_row["conversation_id"]),
            "assistant",
            content,
            task_id=task_id,
            meta={"task_failed": failed},
        )

    def count_conversations(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) AS total FROM conversations").fetchone()
        return int(row["total"]) if row else 0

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

    # -------------------------- worker checkpoints --------------------------

    def save_checkpoint(
        self,
        task_id: str,
        *,
        worker_id: str = "",
        plan: dict[str, Any] | None = None,
        completed: list[int] | None = None,
        next_step_idx: int = 0,
        status: str = "active",
    ) -> dict[str, Any] | None:
        timestamp = now_iso()
        plan_json = json.dumps(plan, ensure_ascii=False) if plan is not None else None
        completed_json = json.dumps(sorted({int(item) for item in completed or []}))
        with self._lock:
            row = self._conn.execute(
                "SELECT task_id FROM task_checkpoints WHERE task_id = ?", (task_id,)
            ).fetchone()
            if row:
                assignments = [
                    "worker_id = ?",
                    "status = ?",
                    "completed_json = ?",
                    "next_step_idx = ?",
                    "heartbeat_at = ?",
                    "updated_at = ?",
                ]
                values: list[Any] = [
                    worker_id,
                    status,
                    completed_json,
                    int(next_step_idx),
                    timestamp,
                    timestamp,
                ]
                if plan_json is not None:
                    assignments.insert(2, "plan_json = ?")
                    values.insert(2, plan_json)
                self._conn.execute(
                    f"UPDATE task_checkpoints SET {', '.join(assignments)} WHERE task_id = ?",
                    (*values, task_id),
                )
            else:
                self._conn.execute(
                    """
                    INSERT INTO task_checkpoints
                        (task_id, worker_id, status, plan_json, completed_json,
                         next_step_idx, resumed_count, heartbeat_at, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?, ?)
                    """,
                    (
                        task_id,
                        worker_id,
                        status,
                        plan_json or "",
                        completed_json,
                        int(next_step_idx),
                        timestamp,
                        timestamp,
                        timestamp,
                    ),
                )
            self._conn.commit()
        return self.get_checkpoint(task_id)

    def get_checkpoint(self, task_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM task_checkpoints WHERE task_id = ?", (task_id,)
        ).fetchone()
        return _checkpoint_row(row) if row else None

    def update_checkpoint(self, task_id: str, **fields: Any) -> None:
        clean = {key: value for key, value in fields.items() if key in CHECKPOINT_FIELDS}
        if not clean:
            return
        clean.setdefault("updated_at", now_iso())
        assignments = ", ".join(f"{key} = ?" for key in clean)
        with self._lock:
            self._conn.execute(
                f"UPDATE task_checkpoints SET {assignments} WHERE task_id = ?",
                (*clean.values(), task_id),
            )
            self._conn.commit()

    def bump_checkpoint_resumes(self, task_id: str) -> int:
        with self._lock:
            self._conn.execute(
                "UPDATE task_checkpoints "
                "SET resumed_count = resumed_count + 1, updated_at = ? WHERE task_id = ?",
                (now_iso(), task_id),
            )
            self._conn.commit()
        checkpoint = self.get_checkpoint(task_id)
        return int(checkpoint["resumed_count"]) if checkpoint else 0

    def clear_checkpoint(self, task_id: str) -> bool:
        with self._lock:
            cursor = self._conn.execute(
                "DELETE FROM task_checkpoints WHERE task_id = ?", (task_id,)
            )
            self._conn.commit()
        return cursor.rowcount > 0

    def list_incomplete_tasks(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM tasks WHERE status IN ('queued', 'running') "
            "ORDER BY created_at ASC"
        ).fetchall()
        return [_task_row(row) for row in rows]

    def count_checkpoints(self, status: str = "") -> int:
        if status:
            row = self._conn.execute(
                "SELECT COUNT(*) AS total FROM task_checkpoints WHERE status = ?", (status,)
            ).fetchone()
        else:
            row = self._conn.execute(
                "SELECT COUNT(*) AS total FROM task_checkpoints"
            ).fetchone()
        return int(row["total"]) if row else 0

    # --------------------------- worker state ---------------------------

    def set_worker_state(self, **fields: Any) -> dict[str, Any]:
        clean = {key: value for key, value in fields.items() if key in WORKER_FIELDS}
        clean.setdefault("updated_at", now_iso())
        with self._lock:
            row = self._conn.execute("SELECT id FROM worker_state WHERE id = 1").fetchone()
            if row:
                assignments = ", ".join(f"{key} = ?" for key in clean)
                self._conn.execute(
                    f"UPDATE worker_state SET {assignments} WHERE id = 1",
                    (*clean.values(),),
                )
            else:
                columns = ", ".join(clean)
                placeholders = ", ".join("?" for _ in clean)
                self._conn.execute(
                    f"INSERT INTO worker_state (id, {columns}) VALUES (1, {placeholders})",
                    (*clean.values(),),
                )
            self._conn.commit()
        return self.get_worker_state()

    def get_worker_state(self) -> dict[str, Any]:
        row = self._conn.execute("SELECT * FROM worker_state WHERE id = 1").fetchone()
        if not row:
            return {}
        return {
            "worker_id": row["worker_id"] or "",
            "status": row["status"] or "offline",
            "pid": int(row["pid"] or 0),
            "version": row["version"] or "",
            "started_at": row["started_at"] or "",
            "heartbeat_at": row["heartbeat_at"] or "",
            "last_recovery": _load_json(row["last_recovery_json"] or "{}", {}),
            "updated_at": row["updated_at"] or "",
        }

    # --------------------------- employee memory ---------------------------

    def add_employee_memory(
        self,
        agent_id: str,
        content: str,
        *,
        kind: str = "note",
        task_id: str = "",
        meta: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        clean_content = (content or "").strip()
        if not clean_content:
            return None
        memory_id = new_id("mem_")
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO employee_memory
                    (id, agent_id, kind, content, task_id, meta_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    memory_id,
                    agent_id,
                    kind,
                    clean_content[:4000],
                    task_id,
                    json.dumps(meta or {}, ensure_ascii=False),
                    now_iso(),
                ),
            )
            self._conn.commit()
        return self.get_employee_memory(memory_id)

    def get_employee_memory(self, memory_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM employee_memory WHERE id = ?", (memory_id,)
        ).fetchone()
        return _memory_row(row) if row else None

    def list_employee_memory(self, agent_id: str, limit: int = 10) -> list[dict[str, Any]]:
        limit = min(max(int(limit), 1), 100)
        rows = self._conn.execute(
            "SELECT * FROM employee_memory WHERE agent_id = ? "
            "ORDER BY created_at DESC, id DESC LIMIT ?",
            (agent_id, limit),
        ).fetchall()
        return [_memory_row(row) for row in rows]

    def count_employee_memory(self, agent_id: str) -> int:
        row = self._conn.execute(
            "SELECT COUNT(*) AS total FROM employee_memory WHERE agent_id = ?", (agent_id,)
        ).fetchone()
        return int(row["total"]) if row else 0

    def ensure_employee_conversation(self, agent_id: str, title: str) -> dict[str, Any]:
        row = self._conn.execute(
            "SELECT * FROM conversations WHERE agent_id = ? ORDER BY created_at ASC LIMIT 1",
            (agent_id,),
        ).fetchone()
        if row:
            return _conversation_row(row)
        return self.create_conversation(title, agent_id=agent_id)

    def record_employee_message(
        self,
        agent_id: str,
        role: str,
        content: str,
        *,
        title: str = "",
        task_id: str = "",
        meta: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        if not (content or "").strip():
            return None
        conversation = self.ensure_employee_conversation(
            agent_id, title or f"گفتگوی {agent_id}"
        )
        return self.add_message(
            conversation["id"],
            role,
            content,
            task_id=task_id,
            agent_id=agent_id,
            meta=meta,
        )

    def list_employee_conversations(self, agent_id: str, limit: int = 5) -> list[dict[str, Any]]:
        limit = min(max(int(limit), 1), 50)
        rows = self._conn.execute(
            "SELECT c.*, COUNT(m.id) AS message_count FROM conversations c "
            "LEFT JOIN messages m ON m.conversation_id = c.id "
            "WHERE c.agent_id = ? GROUP BY c.id ORDER BY c.updated_at DESC LIMIT ?",
            (agent_id, limit),
        ).fetchall()
        return [_conversation_row(row) for row in rows]

    # --------------------------- employee activity ---------------------------

    def employee_activity(self) -> dict[str, dict[str, Any]]:
        rows = self._conn.execute(
            """
            SELECT agent_id,
                   MAX(agent_name) AS agent_name,
                   COUNT(*) AS steps,
                   SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed,
                   SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed,
                   SUM(CASE WHEN tool_ok = 1 THEN 1 ELSE 0 END) AS tools_ok,
                   SUM(CASE WHEN tool_ok = 0 THEN 1 ELSE 0 END) AS tools_failed,
                   COALESCE(SUM(duration_ms), 0) AS duration_ms,
                   MAX(COALESCE(NULLIF(finished_at, ''), NULLIF(started_at, ''), created_at))
                       AS last_active_at,
                   MAX(CASE WHEN status = 'failed'
                       THEN COALESCE(NULLIF(finished_at, ''), created_at) END) AS last_failed_at
            FROM steps
            GROUP BY agent_id
            """
        ).fetchall()
        activity: dict[str, dict[str, Any]] = {}
        for row in rows:
            activity[str(row["agent_id"])] = {
                "agent_id": str(row["agent_id"]),
                "agent_name": row["agent_name"] or row["agent_id"],
                "steps": int(row["steps"] or 0),
                "completed": int(row["completed"] or 0),
                "failed": int(row["failed"] or 0),
                "tools_ok": int(row["tools_ok"] or 0),
                "tools_failed": int(row["tools_failed"] or 0),
                "duration_ms": int(row["duration_ms"] or 0),
                "last_active_at": row["last_active_at"] or "",
                "last_failed_at": row["last_failed_at"] or "",
            }
        return activity

    def list_active_steps(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            """
            SELECT s.*, t.status AS task_status, t.prompt AS task_prompt,
                   t.created_at AS task_created_at
            FROM steps s
            JOIN tasks t ON t.id = s.task_id
            WHERE t.status IN ('queued', 'running')
            ORDER BY t.created_at ASC, s.idx ASC
            """
        ).fetchall()
        steps: list[dict[str, Any]] = []
        for row in rows:
            item = _step_row(row)
            item["task_status"] = row["task_status"]
            item["task_prompt"] = row["task_prompt"] or ""
            item["task_created_at"] = row["task_created_at"] or ""
            steps.append(item)
        return steps


    # ----------------------------- video jobs -----------------------------

    def create_video_job(
        self,
        *,
        prompt: str,
        title: str = "",
        task_id: str = "",
        scene_count: int = 3,
        plan: list[str] | None = None,
        pipeline: str = "ffmpeg+edge-tts+generated-scenes",
        meta: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        job_id = new_id("vid_")
        timestamp = now_iso()
        stages = plan or ["script", "images", "voice", "compose", "finalize"]
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO video_jobs
                    (id, task_id, prompt, title, status, scene_count, plan_json,
                     pipeline, meta_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'queued', ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    task_id,
                    prompt.strip(),
                    title.strip(),
                    int(scene_count),
                    json.dumps(stages),
                    pipeline,
                    json.dumps(meta or {}, ensure_ascii=False),
                    timestamp,
                    timestamp,
                ),
            )
            self._conn.commit()
        return self.get_video_job(job_id)

    def get_video_job(self, job_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM video_jobs WHERE id = ?", (job_id,)
        ).fetchone()
        return _video_row(row) if row else None

    def list_video_jobs(self, limit: int = 20, status: str = "") -> list[dict[str, Any]]:
        limit = min(max(int(limit), 1), 100)
        if status:
            rows = self._conn.execute(
                "SELECT * FROM video_jobs WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM video_jobs ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [_video_row(row) for row in rows]

    def update_video_job(self, job_id: str, **fields: Any) -> None:
        clean = {key: value for key, value in fields.items() if key in VIDEO_FIELDS}
        if not clean:
            return
        clean.setdefault("updated_at", now_iso())
        assignments = ", ".join(f"{key} = ?" for key in clean)
        with self._lock:
            self._conn.execute(
                f"UPDATE video_jobs SET {assignments} WHERE id = ?",
                (*clean.values(), job_id),
            )
            self._conn.commit()

    def list_incomplete_video_jobs(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM video_jobs WHERE status IN ('queued', 'running') "
            "ORDER BY created_at ASC"
        ).fetchall()
        return [_video_row(row) for row in rows]

    def next_queued_video_job(self) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM video_jobs WHERE status = 'queued' "
            "ORDER BY created_at ASC LIMIT 1"
        ).fetchone()
        return _video_row(row) if row else None

    def bump_video_resumes(self, job_id: str) -> int:
        with self._lock:
            self._conn.execute(
                "UPDATE video_jobs SET resumed_count = resumed_count + 1, updated_at = ? "
                "WHERE id = ?",
                (now_iso(), job_id),
            )
            self._conn.commit()
        job = self.get_video_job(job_id)
        return int(job["resumed_count"]) if job else 0

    def count_video_jobs(self, status: str = "") -> int:
        if status:
            row = self._conn.execute(
                "SELECT COUNT(*) AS total FROM video_jobs WHERE status = ?", (status,)
            ).fetchone()
        else:
            row = self._conn.execute("SELECT COUNT(*) AS total FROM video_jobs").fetchone()
        return int(row["total"]) if row else 0

    def video_counts(self) -> dict[str, int]:
        rows = self._conn.execute(
            "SELECT status, COUNT(*) AS total FROM video_jobs GROUP BY status"
        ).fetchall()
        return {str(row["status"]): int(row["total"]) for row in rows}

    # --------------------------- publish jobs ---------------------------

    def create_publish_job(
        self,
        *,
        target: str,
        video_job_id: str = "",
        source_path: str = "",
        title: str = "",
        description: str = "",
        privacy: str = "",
        chat_id: str = "",
        page_id: str = "",
        folder_id: str = "",
        tags: list[str] | None = None,
        provider: str = "composio",
    ) -> dict[str, Any]:
        job_id = new_id("pub_")
        timestamp = now_iso()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO publish_jobs
                    (id, video_job_id, source_path, target, title, description,
                     privacy, chat_id, page_id, folder_id, tags_json, status,
                     provider, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'queued', ?, ?, ?)
                """,
                (
                    job_id,
                    video_job_id,
                    source_path,
                    target,
                    title.strip(),
                    description.strip(),
                    privacy,
                    chat_id,
                    page_id,
                    folder_id,
                    json.dumps(tags or [], ensure_ascii=False),
                    provider,
                    timestamp,
                    timestamp,
                ),
            )
            self._conn.commit()
        return self.get_publish_job(job_id)

    def get_publish_job(self, job_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM publish_jobs WHERE id = ?", (job_id,)
        ).fetchone()
        return _publish_row(row) if row else None

    def list_publish_jobs(self, limit: int = 20, status: str = "") -> list[dict[str, Any]]:
        limit = min(max(int(limit), 1), 100)
        if status:
            rows = self._conn.execute(
                "SELECT * FROM publish_jobs WHERE status = ? "
                "ORDER BY created_at DESC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM publish_jobs ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [_publish_row(row) for row in rows]

    def update_publish_job(self, job_id: str, **fields: Any) -> None:
        clean = {key: value for key, value in fields.items() if key in PUBLISH_FIELDS}
        if not clean:
            return
        clean.setdefault("updated_at", now_iso())
        assignments = ", ".join(f"{key} = ?" for key in clean)
        with self._lock:
            self._conn.execute(
                f"UPDATE publish_jobs SET {assignments} WHERE id = ?",
                (*clean.values(), job_id),
            )
            self._conn.commit()

    def list_incomplete_publish_jobs(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM publish_jobs WHERE status IN ('queued', 'running') "
            "ORDER BY created_at ASC"
        ).fetchall()
        return [_publish_row(row) for row in rows]

    def next_queued_publish_job(self) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM publish_jobs WHERE status = 'queued' "
            "ORDER BY created_at ASC LIMIT 1"
        ).fetchone()
        return _publish_row(row) if row else None

    def count_publish_jobs(self, status: str = "") -> int:
        if status:
            row = self._conn.execute(
                "SELECT COUNT(*) AS total FROM publish_jobs WHERE status = ?", (status,)
            ).fetchone()
        else:
            row = self._conn.execute(
                "SELECT COUNT(*) AS total FROM publish_jobs"
            ).fetchone()
        return int(row["total"]) if row else 0

    def publish_counts(self) -> dict[str, int]:
        rows = self._conn.execute(
            "SELECT status, COUNT(*) AS total FROM publish_jobs GROUP BY status"
        ).fetchall()
        return {str(row["status"]): int(row["total"]) for row in rows}

    # ---------------------------- image jobs ----------------------------

    def create_image_job(
        self,
        *,
        prompts: list[str],
        label: str = "",
        width: int = 1024,
        height: int = 1024,
        meta: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        job_id = new_id("img_")
        timestamp = now_iso()
        cleaned = [str(prompt).strip() for prompt in prompts if str(prompt).strip()]
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO image_jobs
                    (id, label, status, total, prompts_json, width, height,
                     meta_json, created_at, updated_at)
                VALUES (?, ?, 'queued', ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    label.strip(),
                    len(cleaned),
                    json.dumps(cleaned, ensure_ascii=False),
                    int(width),
                    int(height),
                    json.dumps(meta or {}, ensure_ascii=False),
                    timestamp,
                    timestamp,
                ),
            )
            self._conn.commit()
        return self.get_image_job(job_id)

    def get_image_job(self, job_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM image_jobs WHERE id = ?", (job_id,)
        ).fetchone()
        return _image_row(row) if row else None

    def list_image_jobs(self, limit: int = 20, status: str = "") -> list[dict[str, Any]]:
        limit = min(max(int(limit), 1), 100)
        if status:
            rows = self._conn.execute(
                "SELECT * FROM image_jobs WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM image_jobs ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [_image_row(row) for row in rows]

    def update_image_job(self, job_id: str, **fields: Any) -> None:
        clean = {key: value for key, value in fields.items() if key in IMAGE_FIELDS}
        if not clean:
            return
        clean.setdefault("updated_at", now_iso())
        assignments = ", ".join(f"{key} = ?" for key in clean)
        with self._lock:
            self._conn.execute(
                f"UPDATE image_jobs SET {assignments} WHERE id = ?",
                (*clean.values(), job_id),
            )
            self._conn.commit()

    def list_incomplete_image_jobs(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM image_jobs WHERE status IN ('queued', 'running') "
            "ORDER BY created_at ASC"
        ).fetchall()
        return [_image_row(row) for row in rows]

    def next_queued_image_job(self) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM image_jobs WHERE status = 'queued' "
            "ORDER BY created_at ASC LIMIT 1"
        ).fetchone()
        return _image_row(row) if row else None

    def bump_image_resumes(self, job_id: str) -> int:
        with self._lock:
            self._conn.execute(
                "UPDATE image_jobs SET resumed_count = resumed_count + 1, updated_at = ? "
                "WHERE id = ?",
                (now_iso(), job_id),
            )
            self._conn.commit()
        job = self.get_image_job(job_id)
        return int(job["resumed_count"]) if job else 0

    def image_counts(self) -> dict[str, int]:
        rows = self._conn.execute(
            "SELECT status, COUNT(*) AS total FROM image_jobs GROUP BY status"
        ).fetchall()
        return {str(row["status"]): int(row["total"]) for row in rows}

    # -------------------------- media worker state --------------------------

    def set_media_worker_state(self, **fields: Any) -> dict[str, Any]:
        clean = {key: value for key, value in fields.items() if key in WORKER_FIELDS}
        clean.setdefault("updated_at", now_iso())
        with self._lock:
            row = self._conn.execute(
                "SELECT id FROM media_worker_state WHERE id = 1"
            ).fetchone()
            if row:
                assignments = ", ".join(f"{key} = ?" for key in clean)
                self._conn.execute(
                    f"UPDATE media_worker_state SET {assignments} WHERE id = 1",
                    (*clean.values(),),
                )
            else:
                columns = ", ".join(clean)
                placeholders = ", ".join("?" for _ in clean)
                self._conn.execute(
                    f"INSERT INTO media_worker_state (id, {columns}) VALUES (1, {placeholders})",
                    (*clean.values(),),
                )
            self._conn.commit()
        return self.get_media_worker_state()

    def get_media_worker_state(self) -> dict[str, Any]:
        row = self._conn.execute(
            "SELECT * FROM media_worker_state WHERE id = 1"
        ).fetchone()
        if not row:
            return {}
        return {
            "worker_id": row["worker_id"] or "",
            "status": row["status"] or "offline",
            "pid": int(row["pid"] or 0),
            "version": row["version"] or "",
            "started_at": row["started_at"] or "",
            "heartbeat_at": row["heartbeat_at"] or "",
            "last_recovery": _load_json(row["last_recovery_json"] or "{}", {}),
            "updated_at": row["updated_at"] or "",
        }


def _video_row(row: sqlite3.Row) -> dict[str, Any]:
    plan = _load_json(row["plan_json"] or "[]", [])
    if not isinstance(plan, list):
        plan = []
    completed = _load_json(row["completed_json"] or "[]", [])
    if not isinstance(completed, list):
        completed = []
    script = _load_json(row["script_json"] or "[]", [])
    if not isinstance(script, list):
        script = []
    assets = _load_json(row["assets_json"] or "[]", [])
    if not isinstance(assets, list):
        assets = []
    return {
        "id": row["id"],
        "task_id": row["task_id"] or "",
        "prompt": row["prompt"] or "",
        "title": row["title"] or "",
        "status": row["status"],
        "stage": row["stage"] or "",
        "progress": int(row["progress"] or 0),
        "scene_count": int(row["scene_count"] or 0),
        "plan": [str(item) for item in plan],
        "completed_stages": [int(item) for item in completed if str(item).isdigit()],
        "next_stage_idx": int(row["next_stage_idx"] or 0),
        "script": script,
        "assets": assets,
        "audio_path": row["audio_path"] or "",
        "video_path": row["video_path"] or "",
        "manifest_path": row["manifest_path"] or "",
        "pipeline": row["pipeline"] or "",
        "voice_status": row["voice_status"] or "",
        "worker_id": row["worker_id"] or "",
        "resumed_count": int(row["resumed_count"] or 0),
        "heartbeat_at": row["heartbeat_at"] or "",
        "error": row["error"] or "",
        "meta": _load_json(row["meta_json"] or "{}", {}),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "started_at": row["started_at"] or "",
        "finished_at": row["finished_at"] or "",
        "duration_ms": int(row["duration_ms"] or 0),
    }


def _publish_row(row: sqlite3.Row) -> dict[str, Any]:
    tags = _load_json(row["tags_json"] or "[]", [])
    if not isinstance(tags, list):
        tags = []
    return {
        "id": row["id"],
        "video_job_id": row["video_job_id"] or "",
        "source_path": row["source_path"] or "",
        "target": row["target"],
        "title": row["title"] or "",
        "description": row["description"] or "",
        "privacy": row["privacy"] or "",
        "chat_id": row["chat_id"] or "",
        "page_id": row["page_id"] or "",
        "folder_id": row["folder_id"] or "",
        "tags": [str(item) for item in tags],
        "status": row["status"],
        "provider": row["provider"] or "composio",
        "attempts": int(row["attempts"] or 0),
        "external_id": row["external_id"] or "",
        "link": row["link"] or "",
        "last_error": row["last_error"] or "",
        "result": _load_json(row["result_json"] or "{}", {}),
        "worker_id": row["worker_id"] or "",
        "heartbeat_at": row["heartbeat_at"] or "",
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "started_at": row["started_at"] or "",
        "finished_at": row["finished_at"] or "",
    }


def _image_row(row: sqlite3.Row) -> dict[str, Any]:
    prompts = _load_json(row["prompts_json"] or "[]", [])
    if not isinstance(prompts, list):
        prompts = []
    files = _load_json(row["files_json"] or "[]", [])
    if not isinstance(files, list):
        files = []
    errors = _load_json(row["errors_json"] or "[]", [])
    if not isinstance(errors, list):
        errors = []
    total = int(row["total"] or 0)
    completed = int(row["completed"] or 0)
    return {
        "id": row["id"],
        "label": row["label"] or "",
        "status": row["status"],
        "total": total,
        "completed": completed,
        "failed": int(row["failed"] or 0),
        "progress": int(round(100 * completed / total)) if total else 0,
        "prompts": [str(item) for item in prompts],
        "files": [str(item) for item in files],
        "errors": [str(item) for item in errors],
        "width": int(row["width"] or 1024),
        "height": int(row["height"] or 1024),
        "worker_id": row["worker_id"] or "",
        "resumed_count": int(row["resumed_count"] or 0),
        "heartbeat_at": row["heartbeat_at"] or "",
        "error": row["error"] or "",
        "meta": _load_json(row["meta_json"] or "{}", {}),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "started_at": row["started_at"] or "",
        "finished_at": row["finished_at"] or "",
        "duration_ms": int(row["duration_ms"] or 0),
    }


def _checkpoint_row(row: sqlite3.Row) -> dict[str, Any]:
    completed = _load_json(row["completed_json"] or "[]", [])
    if not isinstance(completed, list):
        completed = []
    return {
        "task_id": row["task_id"],
        "worker_id": row["worker_id"] or "",
        "status": row["status"] or "active",
        "plan": _load_json(row["plan_json"] or "", {}),
        "completed_steps": [int(item) for item in completed if str(item).isdigit()],
        "next_step_idx": int(row["next_step_idx"] or 0),
        "resumed_count": int(row["resumed_count"] or 0),
        "heartbeat_at": row["heartbeat_at"] or "",
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _memory_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "agent_id": row["agent_id"],
        "kind": row["kind"] or "note",
        "content": row["content"] or "",
        "task_id": row["task_id"] or "",
        "meta": _load_json(row["meta_json"] or "{}", {}),
        "created_at": row["created_at"],
    }


def _conversation_row(row: sqlite3.Row) -> dict[str, Any]:
    keys = row.keys()
    return {
        "id": row["id"],
        "title": row["title"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "archived": bool(row["archived"]),
        "agent_id": (row["agent_id"] or "") if "agent_id" in keys else "",
        "message_count": int(row["message_count"]) if "message_count" in keys and row["message_count"] is not None else 0,
        "preview": (row["preview"] or "") if "preview" in keys else "",
    }


def _message_row(row: sqlite3.Row) -> dict[str, Any]:
    keys = row.keys()
    return {
        "id": row["id"],
        "conversation_id": row["conversation_id"],
        "role": row["role"],
        "content": row["content"] or "",
        "task_id": row["task_id"] or "",
        "agent_id": (row["agent_id"] or "") if "agent_id" in keys else "",
        "provider": row["provider"] or "",
        "model": row["model"] or "",
        "meta": _load_json(row["meta_json"] or "{}", {}),
        "created_at": row["created_at"],
    }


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
