from __future__ import annotations

import asyncio
import json
import subprocess
import time
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.healing import HealingError, SelfHealingManager
from app.main import create_app
from app.store import Store


def _make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "app").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "app" / "__init__.py").write_text("", encoding="utf-8")
    (repo / "app" / "sample.py").write_text("VALUE = 1\n", encoding="utf-8")
    (repo / "tests" / "test_sample.py").write_text(
        "from app.sample import VALUE\n\ndef test_value():\n    assert VALUE == 1\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "test"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "initial"], cwd=repo, check=True)
    return repo


def test_healing_store_records_and_summarizes(tmp_path):
    store = Store(tmp_path / "office.db")
    issue = store.create_healing_issue(
        title="خطای آزمایشی",
        error="Traceback: boom",
        kind="system",
        severity="high",
    )
    assert issue["id"].startswith("heal_")
    assert issue["status"] == "recorded"
    store.update_healing_issue(issue["id"], status="healed", pushed=1, commit_sha="abc123")
    updated = store.get_healing_issue(issue["id"])
    assert updated["status"] == "healed"
    assert updated["pushed"] is True
    summary = store.healing_summary()
    assert summary["total"] == 1
    assert summary["healed"] == 1
    assert summary["pushed"] == 1


def test_healing_status_exposes_engineer_and_guardrails(settings, tmp_path):
    repo = _make_repo(tmp_path)
    manager = SelfHealingManager(
        settings=replace(settings, self_heal_repo_dir=repo),
        store=Store(tmp_path / "status.db"),
        llm=object(),
        repo_dir=repo,
    )
    status = manager.status()
    assert status["enabled"] is True
    assert status["engineer"]["agent_id"] == "engineer"
    assert "groq" in status["engineer"]["model_priority"]
    assert status["repo"]["is_git"] is True
    assert status["guardrails"]


def test_patch_guardrails_reject_tests_and_traversal(settings, tmp_path):
    repo = _make_repo(tmp_path)
    manager = SelfHealingManager(
        settings=replace(settings, self_heal_repo_dir=repo),
        store=Store(tmp_path / "guard.db"),
        llm=object(),
        repo_dir=repo,
    )
    with pytest.raises(HealingError):
        manager._apply_patch(repo, [{"path": "tests/test_sample.py", "content": "x"}])
    with pytest.raises(HealingError):
        manager._apply_patch(repo, [{"path": "../outside.py", "content": "x"}])
    with pytest.raises(HealingError):
        manager._apply_patch(repo, [{"path": "app/healing.py", "content": "x"}])
    with pytest.raises(HealingError):
        manager._apply_patch(repo, [{"path": "app/./healing.py", "content": "x"}])
    written = manager._apply_patch(repo, [{"path": "app/sample.py", "content": "VALUE = 2\n"}])
    assert written == ["app/sample.py"]
    assert (repo / "app" / "sample.py").read_text(encoding="utf-8") == "VALUE = 2\n"


@pytest.mark.asyncio
async def test_self_check_runs_tests_and_reports_healthy(settings, tmp_path):
    repo = _make_repo(tmp_path)
    manager = SelfHealingManager(
        settings=replace(settings, self_heal_repo_dir=repo, self_heal_auto_fix=False),
        store=Store(tmp_path / "check.db"),
        llm=object(),
        repo_dir=repo,
        test_runner=lambda _worktree: _healthy_tests(),
    )
    issue = await manager.run_check(auto_fix=False)
    for _ in range(100):
        current = manager.store.get_healing_issue(issue["id"])
        if current["status"] in {"healthy", "failed"}:
            break
        await asyncio.sleep(0.05)
    assert current["status"] == "healthy"
    assert current["tests_ok"] is True
    await manager.shutdown()


async def _healthy_tests() -> tuple[bool, str]:
    return True, "1 passed"


def test_healing_api_lists_and_starts_check(settings, tmp_path):
    repo = _make_repo(tmp_path)
    resolved = replace(
        settings,
        self_heal_repo_dir=repo,
        self_heal_auto_fix=False,
    )
    healer = SelfHealingManager(
        settings=resolved,
        store=Store(tmp_path / "api.db"),
        llm=object(),
        repo_dir=repo,
        test_runner=lambda _worktree: _healthy_tests(),
    )
    app = create_app(settings=resolved, healer=healer, store=healer.store)
    with TestClient(app) as client:
        response = client.get("/api/healing")
        assert response.status_code == 200
        assert response.json()["status"]["engineer"]["agent_id"] == "engineer"
        assert response.json()["issues"] == []

        started = client.post("/api/healing/check", json={"auto_fix": False})
        assert started.status_code == 202
        issue_id = started.json()["issue"]["id"]
        deadline = time.time() + 4
        status = "queued"
        while time.time() < deadline:
            detail = client.get(f"/api/healing/issues/{issue_id}").json()["issue"]
            status = detail["status"]
            if status in {"healthy", "failed"}:
                break
            time.sleep(0.05)
        assert status == "healthy"
        assert client.get("/api/healing").json()["summary"]["total"] == 1


class _FakePatchLLM:
    async def complete(self, *args, **kwargs):
        class Reply:
            text = json.dumps(
                {
                    "analysis": "مقدار تست اصلاح شد.",
                    "patch": [{"path": "app/sample.py", "content": "VALUE = 1  # repaired\n"}],
                },
                ensure_ascii=False,
            )

        return Reply()


@pytest.mark.asyncio
async def test_engineer_patch_is_pushed_only_after_green_tests(settings, tmp_path):
    repo = _make_repo(tmp_path)
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", "-q", str(remote)], check=True)
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=repo, check=True)
    subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=repo, check=True)

    resolved = replace(
        settings,
        self_heal_repo_dir=repo,
        self_heal_auto_push=True,
        self_heal_restart=False,
    )
    store = Store(tmp_path / "repair.db")
    manager = SelfHealingManager(
        settings=resolved,
        store=store,
        llm=_FakePatchLLM(),
        repo_dir=repo,
        test_runner=lambda _worktree: _healthy_tests(),
    )
    issue = store.create_healing_issue(
        title="خطای نمونه",
        error="ValueError: نمونه",
        kind="system",
        source="test",
    )
    manager._schedule(issue["id"])

    current = store.get_healing_issue(issue["id"])
    for _ in range(200):
        current = store.get_healing_issue(issue["id"])
        if current["status"] in {"healed", "failed", "skipped"}:
            break
        await asyncio.sleep(0.05)

    assert current["status"] == "healed"
    assert current["pushed"] is True
    assert current["tests_ok"] is True
    assert current["commit_sha"]
    log = subprocess.run(
        ["git", "--git-dir", str(remote), "log", "--oneline", "-1", "main"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "self-heal" in log
    await manager.shutdown()


@pytest.mark.asyncio
async def test_failed_tests_block_auto_push(settings, tmp_path):
    repo = _make_repo(tmp_path)
    remote = tmp_path / "remote-fail.git"
    subprocess.run(["git", "init", "--bare", "-q", str(remote)], check=True)
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=repo, check=True)
    subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=repo, check=True)
    resolved = replace(settings, self_heal_repo_dir=repo, self_heal_auto_push=True)
    store = Store(tmp_path / "repair-fail.db")
    manager = SelfHealingManager(
        settings=resolved,
        store=store,
        llm=_FakePatchLLM(),
        repo_dir=repo,
        test_runner=lambda _worktree: _failed_tests(),
    )
    issue = store.create_healing_issue(title="خطای نمونه", error="boom", kind="system")
    manager._schedule(issue["id"])
    current = store.get_healing_issue(issue["id"])
    for _ in range(200):
        current = store.get_healing_issue(issue["id"])
        if current["status"] in {"healed", "failed", "skipped"}:
            break
        await asyncio.sleep(0.05)
    assert current["status"] == "failed"
    assert current["pushed"] is False
    log = subprocess.run(
        ["git", "--git-dir", str(remote), "log", "--oneline", "main"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "self-heal" not in log
    await manager.shutdown()


async def _failed_tests() -> tuple[bool, str]:
    return False, "1 failed"
