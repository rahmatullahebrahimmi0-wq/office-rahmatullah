from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Awaitable, Callable

from .config import Settings
from .employees import get_employee
from .store import Store
from .utils import extract_json_object, now_iso, truncate

logger = logging.getLogger(__name__)

ALLOWED_PATCH_PREFIXES = ("app/", "static/")
ALLOWED_PATCH_SUFFIXES = {".py", ".js", ".css", ".html", ".json", ".md"}
FORBIDDEN_PATCH_PATHS = {"app/healing.py", "app/config.py"}
MAX_PATCH_BYTES = 240_000
MAX_CONTEXT_CHARS = 24_000
SAFE_STATUSES = {"healthy", "healed", "skipped", "external", "reported", "tested"}
REPAIRABLE_KINDS = {"system", "test", "self_check"}


class HealingError(RuntimeError):
    pass


class SelfHealingManager:
    """Record execution failures and let the engineer repair them under guardrails."""

    def __init__(
        self,
        *,
        settings: Settings,
        store: Store,
        llm: Any,
        bus: Any | None = None,
        repo_dir: Path | None = None,
        test_runner: Callable[[Path], Awaitable[tuple[bool, str]]] | None = None,
    ):
        self.settings = settings
        self.store = store
        self.llm = llm
        self.bus = bus
        self.repo_dir = Path(repo_dir or settings.self_heal_repo_dir).resolve()
        self._test_runner = test_runner
        self._lock = asyncio.Lock()
        self._pending: set[asyncio.Task] = set()
        self._running_issue_id = ""
        self._last_check_at = ""

    # ----------------------------- public API -----------------------------

    def status(self) -> dict[str, Any]:
        return {
            "enabled": bool(self.settings.self_heal_enabled),
            "auto_fix": bool(self.settings.self_heal_auto_fix),
            "auto_push": bool(self.settings.self_heal_auto_push),
            "auto_restart": bool(self.settings.self_heal_restart),
            "auto_reload": os.getenv("OFFICE_AUTO_RELOAD", "0").strip() == "1",
            "running": bool(self._running_issue_id),
            "running_issue_id": self._running_issue_id,
            "last_check_at": self._last_check_at,
            "engineer": {
                "agent_id": "engineer",
                "agent_name": get_employee("engineer").name,
                "groq_configured": bool(self.settings.groq_api_key),
                "openrouter_configured": bool(self.settings.openrouter_api_key),
                "model_priority": ["groq", "openrouter", "pollinations"],
            },
            "repo": {
                "path": str(self.repo_dir),
                "remote": self.settings.self_heal_remote,
                "branch": self.settings.self_heal_branch,
                "is_git": (self.repo_dir / ".git").exists()
                or (self.repo_dir / ".git").is_file(),
            },
            "test_command": f"{sys.executable} -m pytest -q",
            "summary": self.store.healing_summary(),
            "guardrails": [
                "فقط فایل‌های app/ و static/ قابل تغییر هستند",
                "تغییر tests برای جلوگیری از تضعیف آزمون‌ها ممنوع است",
                "هیچ تغییری بدون سبز شدن کامل pytest منتشر نمی‌شود",
                "فقط یک تعمیر در هر لحظه اجرا می‌شود",
            ],
        }

    def health(self) -> dict[str, Any]:
        return self.status()

    def record_issue(
        self,
        *,
        title: str,
        error: str = "",
        kind: str = "system",
        source: str = "system",
        severity: str = "medium",
        context: dict[str, Any] | None = None,
        task_id: str = "",
        step_id: str = "",
        agent_id: str = "",
        auto: bool | None = None,
        status: str = "recorded",
    ) -> dict[str, Any]:
        auto_repair = bool(auto) if auto is not None else kind in REPAIRABLE_KINDS
        issue = self.store.create_healing_issue(
            title=title,
            error=error,
            kind=kind,
            source=source,
            severity=severity,
            context=context,
            task_id=task_id,
            step_id=step_id,
            agent_id=agent_id,
            auto=auto_repair,
            status=status if auto_repair else ("external" if kind == "tool" else "reported"),
        )
        self._publish("healing.recorded", issue)
        if (
            auto_repair
            and self.settings.self_heal_enabled
            and self.settings.self_heal_auto_fix
        ):
            try:
                asyncio.get_running_loop()
            except RuntimeError:
                return issue
            self._schedule(issue["id"])
        return issue

    def record_tool_failure(
        self,
        *,
        title: str,
        error: str,
        context: dict[str, Any] | None = None,
        task_id: str = "",
        step_id: str = "",
        agent_id: str = "",
    ) -> dict[str, Any]:
        return self.record_issue(
            title=title,
            error=error,
            kind="tool",
            source="employee",
            severity="medium",
            context=context,
            task_id=task_id,
            step_id=step_id,
            agent_id=agent_id,
            auto=False,
            status="external",
        )

    async def run_check(self, auto_fix: bool = True) -> dict[str, Any]:
        if self._running_issue_id or self._lock.locked():
            raise HealingError("یک تعمیر دیگر در حال اجراست؛ اول آن را تمام کنید.")
        issue = self.store.create_healing_issue(
            title="بررسی سلامت و ارتقای خودکار سیستم",
            kind="self_check",
            source="dashboard",
            severity="low",
            error="",
            context={"auto_fix": auto_fix, "requested_at": now_iso()},
            status="queued",
            auto=auto_fix,
        )
        self._last_check_at = now_iso()
        self._publish("healing.check_started", issue)
        self._schedule(issue["id"], self_check=True, auto_fix=auto_fix)
        return issue

    def repair_issue(self, issue_id: str) -> dict[str, Any]:
        issue = self.store.get_healing_issue(issue_id)
        if not issue:
            raise HealingError("این گزارش خودترمیمی پیدا نشد.")
        if issue["status"] in SAFE_STATUSES:
            raise HealingError("این گزارش قبلاً بسته شده است.")
        if self._running_issue_id or self._lock.locked():
            raise HealingError("یک تعمیر دیگر در حال اجراست.")
        self.store.update_healing_issue(issue_id, status="queued")
        self._schedule(issue_id)
        return self.store.get_healing_issue(issue_id) or issue

    async def shutdown(self) -> None:
        tasks = list(self._pending)
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._pending.clear()
        self._running_issue_id = ""

    # ----------------------------- scheduling -----------------------------

    def _schedule(
        self, issue_id: str, *, self_check: bool = False, auto_fix: bool = True
    ) -> None:
        if any(task.get_name() == f"heal:{issue_id}" for task in self._pending):
            return
        task = asyncio.create_task(
            self._worker(issue_id, self_check=self_check, auto_fix=auto_fix),
            name=f"heal:{issue_id}",
        )
        self._pending.add(task)
        task.add_done_callback(self._pending.discard)

    async def _worker(self, issue_id: str, *, self_check: bool, auto_fix: bool) -> None:
        async with self._lock:
            self._running_issue_id = issue_id
            started = time.perf_counter()
            issue = self.store.get_healing_issue(issue_id)
            if not issue:
                self._running_issue_id = ""
                return
            worktree: Path | None = None
            try:
                self.store.update_healing_issue(
                    issue_id,
                    status="analyzing",
                    attempts=int(issue.get("attempts") or 0) + 1,
                )
                self._publish("healing.analyzing", self.store.get_healing_issue(issue_id))
                worktree = await self._make_worktree()
                if self_check:
                    tests_ok, test_output = await self._run_pytest(worktree)
                    self.store.update_healing_issue(
                        issue_id,
                        tests_ok=1 if tests_ok else 0,
                        test_output=truncate(test_output, 12000),
                    )
                    if tests_ok:
                        self._finish(
                            issue_id,
                            "healthy",
                            "همهٔ تست‌ها سبز هستند؛ نقصی برای ترمیم پیدا نشد.",
                            started,
                            report="بررسی سلامت کامل شد. هیچ تغییری لازم نبود و هیچ کدی منتشر نشد.",
                        )
                        return
                    self.store.update_healing_issue(
                        issue_id, error=truncate(test_output, 12000), status="analyzing"
                    )
                    self._publish("healing.test_failed", self.store.get_healing_issue(issue_id))

                if not auto_fix:
                    self._finish(
                        issue_id,
                        "failed" if issue["kind"] == "self_check" else "skipped",
                        "تست‌ها سبز نشدند و اصلاح خودکار در این درخواست خاموش است.",
                        started,
                        report="بررسی انجام شد، اما اصلاح خودکار برای این درخواست فعال نبود.",
                    )
                    return

                patch_data = await self._build_and_generate_patch(issue_id, worktree)
                if not patch_data:
                    self._finish(
                        issue_id,
                        "skipped",
                        "مهندس خودکار تغییری لازم ندید یا پچ معتبری برنگرداند.",
                        started,
                        report="بررسی انجام شد، اما هیچ پچ قابل‌اعمالی پیشنهاد نشد.",
                    )
                    return
                self.store.update_healing_issue(
                    issue_id,
                    status="patching",
                    analysis=str(patch_data.get("analysis") or ""),
                    patch_json=json.dumps(patch_data.get("patch") or [], ensure_ascii=False),
                )
                self._publish("healing.patching", self.store.get_healing_issue(issue_id))
                files = self._apply_patch(worktree, patch_data.get("patch") or [])
                if not files:
                    self._finish(
                        issue_id,
                        "skipped",
                        "پچ پیشنهادی تغییری در فایل‌های مجاز ایجاد نکرد.",
                        started,
                    )
                    return
                tests_ok, test_output = await self._run_pytest(worktree)
                self.store.update_healing_issue(
                    issue_id,
                    status="testing" if not tests_ok else "pushing",
                    tests_ok=1 if tests_ok else 0,
                    test_output=truncate(test_output, 12000),
                )
                self._publish("healing.tested", self.store.get_healing_issue(issue_id))
                if not tests_ok:
                    self._finish(
                        issue_id,
                        "failed",
                        "تست‌ها سبز نشدند؛ تغییرات منتشر نشد.",
                        started,
                        report=(
                            "پچ اعمال شد اما pytest شکست خورد. "
                            "هیچ تغییری به GitHub push نشد.\n\n"
                            + truncate(test_output, 3000)
                        ),
                    )
                    return
                if not self.settings.self_heal_auto_push:
                    self._finish(
                        issue_id,
                        "tested",
                        "تست‌ها سبز شدند اما انتشار خودکار خاموش است.",
                        started,
                        report="پچ آماده است، ولی OFFICE_SELF_HEAL_AUTO_PUSH خاموش است.",
                    )
                    return
                commit_sha = await self._commit_and_push(worktree, files, issue)
                self.store.update_healing_issue(
                    issue_id,
                    status="healed",
                    commit_sha=commit_sha,
                    pushed=1,
                    finished_at=now_iso(),
                    duration_ms=int((time.perf_counter() - started) * 1000),
                    report=(
                        "پچ با موفقیت اعمال شد، همهٔ تست‌ها سبز شدند و تغییرات "
                        f"به شاخهٔ {self.settings.self_heal_branch} منتشر شد.\n"
                        f"کامیت: {commit_sha or 'ثبت شد'}"
                    ),
                )
                self._publish("healing.healed", self.store.get_healing_issue(issue_id))
                await self._sync_checkout()
            except asyncio.CancelledError:
                self._finish(issue_id, "failed", "اجرای خودترمیمی متوقف شد.", started)
                raise
            except Exception as exc:  # noqa: BLE001 - healing must not crash the app
                logger.exception("Self-healing worker failed for %s", issue_id)
                self._finish(
                    issue_id,
                    "failed",
                    f"خودترمیمی با خطا متوقف شد: {str(exc)[:500]}",
                    started,
                )
            finally:
                if worktree is not None:
                    await self._remove_worktree(worktree)
                self._running_issue_id = ""

    # ----------------------------- LLM repair -----------------------------

    async def _build_and_generate_patch(
        self, issue_id: str, worktree: Path
    ) -> dict[str, Any] | None:
        issue = self.store.get_healing_issue(issue_id)
        if not issue:
            return None
        context = self._collect_context(issue, worktree)
        engineer = get_employee("engineer")
        system = (
            f"تو {engineer.name} هستی؛ {engineer.role} در «دفتر کار هوشمند رحمت‌الله».\n"
            f"{engineer.prompt}\n\n"
            "الان نقش «نگهبان و توسعه‌دهندهٔ خودکار» را داری. یک خطا یا گزارش سلامت را "
            "بررسی می‌کنی و در صورت نیاز یک پچ حداقلی و امن پیشنهاد می‌دهی. "
            "قواعد سخت: فقط فایل‌های زیر app/ و static/ را تغییر بده؛ هرگز tests، .env، "
            "data، .git یا فایل‌های اجرایی را تغییر نده. تست‌ها را ضعیف نکن. "
            "هیچ دستور شل یا کد مخربی پیشنهاد نده. اگر خطا از سرویس بیرونی یا کلید "
            "ناموجود است، patch را خالی بگذار و در analysis توضیح بده.\n"
            "خروجی فقط یک JSON معتبر باشد با این ساختار:\n"
            '{"analysis":"تحلیل کوتاه فارسی", "patch":[{"path":"app/file.py","content":"محتوای کامل فایل"}]}\n'
            'اگر تغییری لازم نیست: {"analysis":"...", "patch":[]}.'
        )
        user = (
            f"گزارش خودترمیمی:\nعنوان: {issue['title']}\n"
            f"نوع: {issue['kind']} / منبع: {issue['source']} / شدت: {issue['severity']}\n"
            f"خطا:\n{truncate(issue['error'], 8000) or 'بدون خطای ثبت‌شده'}\n\n"
            f"زمینه:\n{truncate(json.dumps(issue['context'], ensure_ascii=False), 4000)}\n\n"
            f"فایل‌های مخزن:\n{context}\n\n"
            "حالا پچ اصلاحی را فقط به شکل JSON برگردان."
        )
        try:
            reply = await self.llm.complete(
                [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=0.1,
                max_tokens=8000,
                providers=["groq", "openrouter", "pollinations"],
            )
        except Exception as exc:  # noqa: BLE001 - report external LLM failure
            raise HealingError(f"مدل مهندس پاسخ نداد: {str(exc)[:400]}") from exc
        parsed = extract_json_object(reply.text)
        if not parsed:
            return None
        patch = parsed.get("patch")
        if not isinstance(patch, list):
            patch = []
        return {"analysis": str(parsed.get("analysis") or "").strip(), "patch": patch}

    def _collect_context(self, issue: dict[str, Any], worktree: Path) -> str:
        paths: list[str] = []
        blob = "\n".join(
            [
                str(issue.get("error") or ""),
                json.dumps(issue.get("context") or {}, ensure_ascii=False),
            ]
        )
        for raw in re.findall(r'File "([^"]+)"', blob):
            try:
                relative = Path(raw).resolve().relative_to(worktree)
            except (ValueError, OSError):
                continue
            text = str(relative).replace("\\", "/")
            if self._is_allowed_source(text):
                paths.append(text)
        for fallback in ("app/orchestrator.py", "app/main.py", "app/llm.py"):
            if (worktree / fallback).exists() and fallback not in paths:
                paths.append(fallback)
        paths = list(dict.fromkeys(paths))[:8]
        if not paths:
            paths = ["app/main.py"]
        chunks: list[str] = []
        remaining = MAX_CONTEXT_CHARS
        for relative in paths:
            file_path = (worktree / relative).resolve()
            try:
                file_path.relative_to(worktree.resolve())
            except ValueError:
                continue
            if not file_path.is_file():
                continue
            content = file_path.read_text(encoding="utf-8", errors="replace")
            chunk = f"### {relative}\n```\n{content[:12000]}\n```\n"
            if len(chunk) > remaining:
                chunk = chunk[:remaining]
            chunks.append(chunk)
            remaining -= len(chunk)
            if remaining <= 0:
                break
        return "\n".join(chunks)

    # ----------------------------- patch/testing -----------------------------

    def _apply_patch(self, worktree: Path, patch: list[Any]) -> list[str]:
        if not patch:
            return []
        if len(patch) > self.settings.self_heal_max_files:
            raise HealingError("تعداد فایل‌های پچ بیش از حد مجاز است.")
        root = worktree.resolve()
        written: list[str] = []
        total = 0
        for item in patch:
            if not isinstance(item, dict):
                raise HealingError("ساختار یکی از فایل‌های پچ نامعتبر است.")
            relative = Path(
                str(item.get("path") or "").strip().replace("\\", "/")
            ).as_posix()
            content = item.get("content")
            if not self._is_allowed_source(relative) or relative in FORBIDDEN_PATCH_PATHS:
                raise HealingError(f"مسیر «{relative}» برای خودترمیمی مجاز نیست.")
            if not isinstance(content, str) or not content.strip():
                raise HealingError(f"محتوای «{relative}» خالی است.")
            encoded = content.encode("utf-8")
            total += len(encoded)
            if total > MAX_PATCH_BYTES:
                raise HealingError("حجم پچ بیش از حد مجاز است.")
            target = (root / relative).resolve()
            try:
                target.relative_to(root)
            except ValueError as exc:
                raise HealingError("مسیر پچ خارج از مخزن است.") from exc
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            written.append(relative)
        return sorted(set(written))

    def _is_allowed_source(self, relative: str) -> bool:
        normalized = relative.strip().replace("\\", "/")
        if not normalized or normalized.startswith("/") or ".." in Path(normalized).parts:
            return False
        if not normalized.startswith(ALLOWED_PATCH_PREFIXES):
            return False
        return Path(normalized).suffix.lower() in ALLOWED_PATCH_SUFFIXES

    async def _run_pytest(self, worktree: Path) -> tuple[bool, str]:
        if self._test_runner:
            return await self._test_runner(worktree)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(worktree)
        env["OFFICE_SELF_HEAL_ENABLED"] = "0"
        env["OFFICE_DATA_DIR"] = str(worktree / ".heal-data")
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "--disable-warnings",
            cwd=str(worktree),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            env=env,
        )
        try:
            stdout, _ = await asyncio.wait_for(
                process.communicate(), timeout=self.settings.self_heal_test_timeout
            )
        except asyncio.TimeoutError:
            process.kill()
            await process.communicate()
            return False, "اجرای pytest از حد زمانی گذشت."
        output = (stdout or b"").decode("utf-8", errors="replace")
        return process.returncode == 0, output

    async def _make_worktree(self) -> Path:
        if not (self.repo_dir / ".git").exists() and not (self.repo_dir / ".git").is_file():
            raise HealingError("پوشهٔ مخزن برای خودترمیمی یک مخزن گیت نیست.")
        temp_dir = Path(tempfile.mkdtemp(prefix="office-heal-"))
        ok, output = await self._git(
            "worktree", "add", "--detach", str(temp_dir), "HEAD", cwd=self.repo_dir
        )
        if not ok:
            shutil.rmtree(temp_dir, ignore_errors=True)
            raise HealingError(f"ساخت محیط ایزوله ممکن نشد: {truncate(output, 500)}")
        return temp_dir

    async def _remove_worktree(self, worktree: Path) -> None:
        await self._git("worktree", "remove", "--force", str(worktree), cwd=self.repo_dir)
        shutil.rmtree(worktree, ignore_errors=True)

    async def _commit_and_push(
        self, worktree: Path, files: list[str], issue: dict[str, Any]
    ) -> str:
        ok, output = await self._git("add", "--", *files, cwd=worktree)
        if not ok:
            raise HealingError(f"افزودن فایل‌ها به گیت ناموفق بود: {truncate(output, 300)}")
        ok, output = await self._git("diff", "--cached", "--check", cwd=worktree)
        if not ok:
            raise HealingError(f"پچ فاصله/خطای متنی دارد: {truncate(output, 300)}")
        message = (
            "fix(self-heal): repair employee execution issue\n\n"
            f"Report: {issue['id']}\n"
            f"Title: {truncate(issue['title'], 120)}\n"
            "Tests: pytest -q passed before push\n\n"
            "Co-authored-by: openhands <openhands@all-hands.dev>"
        )
        ok, output = await self._git(
            "-c",
            "user.name=office-self-healer",
            "-c",
            "user.email=office-self-healer@localhost",
            "commit",
            "-m",
            message,
            cwd=worktree,
        )
        if not ok:
            raise HealingError(f"کامیت تغییرات ناموفق بود: {truncate(output, 300)}")
        ok, sha = await self._git("rev-parse", "HEAD", cwd=worktree)
        if not ok:
            raise HealingError("شناسهٔ کامیت خوانده نشد.")
        ok, output = await self._git(
            "push",
            self.settings.self_heal_remote,
            f"HEAD:{self.settings.self_heal_branch}",
            cwd=worktree,
        )
        if not ok:
            raise HealingError(
                "تست‌ها سبز شدند اما push به GitHub ناموفق بود: "
                f"{truncate(output, 500)}"
            )
        return sha.strip()

    async def _sync_checkout(self) -> None:
        status_ok, status = await self._git("status", "--porcelain", cwd=self.repo_dir)
        if not status_ok or status.strip():
            return
        await self._git(
            "pull",
            "--ff-only",
            self.settings.self_heal_remote,
            self.settings.self_heal_branch,
            cwd=self.repo_dir,
        )
        if self.settings.self_heal_restart:
            asyncio.create_task(self._restart_server(), name="self-heal-restart")

    async def _restart_server(self) -> None:
        await asyncio.sleep(1.2)
        logger.warning("Self-healing pushed changes; re-executing the server process")
        os.execv(
            sys.executable,
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "0.0.0.0",
                "--port",
                str(self.settings.server_port),
            ],
        )

    async def _git(self, *args: str, cwd: Path) -> tuple[bool, str]:
        process = await asyncio.create_subprocess_exec(
            "git",
            *args,
            cwd=str(cwd),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        stdout, _ = await process.communicate()
        return process.returncode == 0, (stdout or b"").decode("utf-8", errors="replace")

    # ----------------------------- helpers -----------------------------

    def _finish(
        self,
        issue_id: str,
        status: str,
        message: str,
        started: float,
        *,
        report: str = "",
    ) -> None:
        issue = self.store.get_healing_issue(issue_id)
        current_report = (issue or {}).get("report") or ""
        self.store.update_healing_issue(
            issue_id,
            status=status,
            report=(report or current_report or message)[:12000],
            finished_at=now_iso(),
            duration_ms=int((time.perf_counter() - started) * 1000),
        )
        self._publish(f"healing.{status}", self.store.get_healing_issue(issue_id))

    def _publish(self, event_type: str, issue: dict[str, Any] | None) -> None:
        if self.bus and issue:
            self.bus.publish(issue.get("task_id") or "healing", event_type, {"issue": issue})


def describe_issue(issue: dict[str, Any]) -> str:
    return f"{issue.get('title', '')}: {truncate(issue.get('error', ''), 180)}"
