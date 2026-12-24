from __future__ import annotations

import asyncio
import json
import logging
import re
import time
import traceback
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import httpx

from .bamyan import BamyanClient
from .composio_client import ComposioClient
from .config import Settings
from .employees import EMPLOYEES, MANAGER, Employee, get_employee
from .healing import SelfHealingManager
from .llm import LLMClient, LLMError
from .store import Store
from .tools import TOOL_SPECS, ToolContext, ToolOutcome, catalog_for, run_tool
from .utils import extract_json_object, has_persian, now_iso, truncate

logger = logging.getLogger(__name__)

FILE_LINK_RE = re.compile(r"\((/files/[^)\s]+)\)")
MOBILE_ACTION_TOOLS = frozenset({"mobile_browser", "mobile_facebook", "mobile_youtube"})


@dataclass
class PlanStep:
    agent_id: str
    title: str
    instruction: str
    tool: str = ""
    tool_input: dict[str, Any] = field(default_factory=dict)


@dataclass
class Plan:
    summary: str
    steps: list[PlanStep]
    raw: str = ""

    def public(self) -> dict[str, Any]:
        return {
            "summary": self.summary,
            "steps": [
                {
                    "index": index + 1,
                    "agent_id": step.agent_id,
                    "agent_name": get_employee(step.agent_id).name,
                    "title": step.title,
                    "tool": step.tool,
                    "tool_label": TOOL_SPECS[step.tool].label if step.tool in TOOL_SPECS else "",
                }
                for index, step in enumerate(self.steps)
            ],
        }

    def state(self) -> dict[str, Any]:
        """Full plan shape persisted in checkpoints so a restart can resume it."""
        return {
            "summary": self.summary,
            "steps": [
                {
                    "agent_id": step.agent_id,
                    "title": step.title,
                    "instruction": step.instruction,
                    "tool": step.tool,
                    "tool_input": step.tool_input,
                }
                for step in self.steps
            ],
        }


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue]] = defaultdict(set)

    async def subscribe(self, task_id: str) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=400)
        self._subscribers[task_id].add(queue)
        return queue

    def unsubscribe(self, task_id: str, queue: asyncio.Queue) -> None:
        subscribers = self._subscribers.get(task_id)
        if not subscribers:
            return
        subscribers.discard(queue)
        if not subscribers:
            self._subscribers.pop(task_id, None)

    def publish(self, task_id: str, event_type: str, data: dict[str, Any]) -> None:
        event = {"type": event_type, "data": data, "ts": now_iso()}
        for queue in list(self._subscribers.get(task_id, ())):
            if queue.full():
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:  # pragma: no cover - defensive
                pass


class Orchestrator:
    def __init__(
        self,
        *,
        settings: Settings,
        store: Store,
        llm: LLMClient,
        composio: ComposioClient,
        bus: EventBus,
        http: httpx.AsyncClient,
        bamyan: BamyanClient | None = None,
        healer: SelfHealingManager | None = None,
        images: Any = None,
        mobile: Any = None,
        media: Any = None,
    ):
        self.settings = settings
        self.store = store
        self.llm = llm
        self.composio = composio
        self.bus = bus
        self.http = http
        self.bamyan = bamyan
        self.healer = healer
        self.images = images
        self.mobile = mobile
        self.media = media
        self.scheduler: Any = None
        self.worker_id: str = "inline"
        self._shutting_down = False
        self._running: dict[str, asyncio.Task] = {}

    # ----------------------------- lifecycle -----------------------------

    def start(self, prompt: str) -> dict[str, Any]:
        task = self.store.create_task(prompt)
        self.launch(task["id"])
        return task

    def resume(self, task_id: str) -> bool:
        """Re-queue an interrupted task; run() resumes from its checkpoint."""
        task = self.store.get_task(task_id)
        if not task or task["status"] in {"completed", "failed", "cancelled"}:
            return False
        self.store.update_task(
            task_id, status="queued", error="", started_at="", finished_at=""
        )
        self.launch(task_id)
        return True

    def launch(self, task_id: str) -> None:
        task = self.store.get_task(task_id)
        if not task:
            return
        self.bus.publish(task_id, "task.created", {"task": task})
        runner = asyncio.create_task(self.run(task_id))
        self._running[task_id] = runner
        runner.add_done_callback(lambda _: self._running.pop(task_id, None))

    def cancel(self, task_id: str) -> bool:
        runner = self._running.get(task_id)
        if runner and not runner.done():
            runner.cancel()
            return True
        return False

    async def shutdown(self) -> None:
        self._shutting_down = True
        runners = list(self._running.values())
        for runner in runners:
            runner.cancel()
        if runners:
            await asyncio.gather(*runners, return_exceptions=True)
        self._running.clear()
        self._shutting_down = False

    async def run(self, task_id: str) -> None:
        task = self.store.get_task(task_id)
        if not task:
            return
        started = time.perf_counter()
        self.store.update_task(task_id, status="running", started_at=now_iso())
        self._publish_task(task_id, "task.updated")
        mobile_devices: set[str] = set()

        try:
            checkpoint = self.store.get_checkpoint(task_id)
            plan = _plan_from_state(checkpoint.get("plan") if checkpoint else None)
            finished: set[int] = set()
            in_flight: dict[int, dict[str, Any]] = {}
            reports: list[dict[str, str]] = []
            if plan is not None:
                finished, reports, in_flight = self._resume_state(task_id)
                self.store.update_task(
                    task_id,
                    summary=plan.summary,
                    plan_json=json.dumps(plan.public(), ensure_ascii=False),
                )
                self.bus.publish(
                    task_id,
                    "plan.created",
                    {
                        "plan": plan.public(),
                        "resumed": True,
                        "finished_steps": sorted(finished),
                    },
                )
            else:
                plan = await self._make_plan(task)
                self.store.update_task(
                    task_id,
                    summary=plan.summary,
                    plan_json=json.dumps(plan.public(), ensure_ascii=False),
                )
                self.bus.publish(task_id, "plan.created", {"plan": plan.public()})
                self.store.save_checkpoint(
                    task_id,
                    worker_id=self.worker_id,
                    plan=plan.state(),
                    completed=[],
                    next_step_idx=1,
                )

            for index, step in enumerate(plan.steps, start=1):
                if index in finished:
                    continue
                await self._run_step(
                    task,
                    plan,
                    step,
                    index - 1,
                    reports,
                    mobile_devices,
                    existing_step=in_flight.get(index),
                )
                finished.add(index)
                self.store.save_checkpoint(
                    task_id,
                    worker_id=self.worker_id,
                    completed=sorted(finished),
                    next_step_idx=index + 1,
                )
                await asyncio.sleep(0)

            await self._release_mobile_devices(task_id, mobile_devices)
            final_answer = await self._synthesize(task, plan, reports)
            duration_ms = int((time.perf_counter() - started) * 1000)
            self.store.update_task(
                task_id,
                status="completed",
                final_answer=final_answer,
                finished_at=now_iso(),
                duration_ms=duration_ms,
            )
            self.store.clear_checkpoint(task_id)
            self.store.add_task_reply(task_id, final_answer)
            self._remember_manager(task, final_answer)
            final_task = self.store.get_task(task_id)
            self.bus.publish(
                task_id,
                "task.completed",
                {
                    "task": final_task,
                    "steps": self.store.list_steps(task_id),
                },
            )
        except asyncio.CancelledError:
            if self._shutting_down:
                # A graceful restart must not burn the checkpoint: leave the task
                # queued so the cloud worker resumes it on the next boot.
                self.store.update_task(
                    task_id,
                    status="queued",
                    error="سرور در حال راه‌اندازی مجدد است؛ کار پس از بازگشت ادامه می‌یابد.",
                    started_at="",
                    finished_at="",
                )
                self._publish_task(task_id, "task.updated")
            else:
                self.store.update_task(
                    task_id,
                    status="cancelled",
                    error="اجرای کار به‌دست کاربر متوقف شد.",
                    finished_at=now_iso(),
                    duration_ms=int((time.perf_counter() - started) * 1000),
                )
                self.store.clear_checkpoint(task_id)
                self.store.add_task_reply(
                    task_id, "اجرای این کار به‌دست کاربر متوقف شد.", failed=True
                )
                self._publish_task(task_id, "task.cancelled")
        except Exception as exc:  # noqa: BLE001 - task must always land in a final state
            logger.exception("Task %s failed", task_id)
            message = f"اجرای کار با خطا متوقف شد: {str(exc)[:400]}"
            self.store.update_task(
                task_id,
                status="failed",
                error=message,
                finished_at=now_iso(),
                duration_ms=int((time.perf_counter() - started) * 1000),
            )
            self.store.clear_checkpoint(task_id)
            if self.healer:
                self.healer.record_issue(
                    title="خطای سیستمی در اجرای کارمند",
                    error=message + "\n\n" + traceback.format_exc(),
                    kind="system",
                    source="orchestrator",
                    severity="high",
                    context={
                        "task_id": task_id,
                        "prompt": truncate(task.get("prompt", ""), 1200),
                    },
                    task_id=task_id,
                    agent_id="engineer",
                )
            self.store.add_task_reply(task_id, message, failed=True)
            self._publish_task(task_id, "task.failed")
        finally:
            await self._release_mobile_devices(task_id, mobile_devices)

    def _publish_task(self, task_id: str, event_type: str) -> None:
        task = self.store.get_task(task_id)
        if task:
            self.bus.publish(task_id, event_type, {"task": task})

    def _resume_state(
        self, task_id: str
    ) -> tuple[set[int], list[dict[str, str]], dict[int, dict[str, Any]]]:
        steps = self.store.list_steps(task_id)
        finished: set[int] = set()
        reports: list[dict[str, str]] = []
        in_flight: dict[int, dict[str, Any]] = {}
        for step in steps:
            if step["status"] == "completed":
                finished.add(step["idx"])
                reports.append(
                    {
                        "agent": step["agent_name"],
                        "title": step["title"],
                        "report": step["report"],
                    }
                )
            elif step["status"] == "failed":
                finished.add(step["idx"])
                reports.append(
                    {
                        "agent": step["agent_name"],
                        "title": step["title"],
                        "report": step["error"] or step["report"],
                    }
                )
            else:
                in_flight[step["idx"]] = step
        return finished, reports, in_flight

    def _remember_step(
        self,
        employee: Employee,
        task: dict[str, Any],
        step: PlanStep,
        report: str,
        tool: str,
    ) -> None:
        meta = {"task_id": task["id"], "step": step.title, "tool": tool}
        try:
            self.store.add_employee_memory(
                employee.id, report, kind="step", task_id=task["id"], meta=meta
            )
            self.store.record_employee_message(
                employee.id,
                "assistant",
                report,
                title=f"گفتگوی {employee.name}",
                task_id=task["id"],
                meta=meta,
            )
        except Exception:  # noqa: BLE001 - memory must not break the task
            logger.exception("Could not persist memory for %s", employee.id)

    def _remember_manager(self, task: dict[str, Any], final_answer: str) -> None:
        try:
            self.store.add_employee_memory(
                MANAGER.id,
                final_answer,
                kind="task",
                task_id=task["id"],
                meta={"prompt": truncate(task.get("prompt", ""), 400)},
            )
            self.store.record_employee_message(
                MANAGER.id,
                "assistant",
                final_answer,
                title=f"گفتگوی {MANAGER.name}",
                task_id=task["id"],
                meta={"kind": "task"},
            )
        except Exception:  # noqa: BLE001 - memory must not break the task
            logger.exception("Could not persist manager memory")

    # ------------------------------ planning ------------------------------

    async def _make_plan(self, task: dict[str, Any]) -> Plan:
        system = self._planner_system_prompt()
        user = (
            f"درخواست کاربر:\n{task['prompt']}\n\n"
            f"تاریخ امروز: {_today()}\n"
            "حالا برنامه را فقط به‌صورت یک شیء JSON برگردان."
        )
        try:
            reply = await self.llm.complete(
                [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=0.25,
                max_tokens=1800,
            )
        except LLMError as exc:
            logger.warning("Planning failed: %s", exc)
            return _fallback_plan(task["prompt"], self.settings.max_steps)

        parsed = extract_json_object(reply.text)
        if not parsed:
            logger.warning("Planner returned non-JSON: %s", truncate(reply.text, 500))
            return _fallback_plan(task["prompt"], self.settings.max_steps)
        return self._normalize_plan(parsed, task["prompt"])

    def _planner_system_prompt(self) -> str:
        lines = [
            "تو «مدیر دفتر کار هوشمند رحمت‌الله» هستی؛ مغز برنامه‌ریز یک دفتر هفت‌نفره با کارمندان متخصص.",
            "وظیفه: درخواست کاربر را به گام‌های اجرایی روشن بشکن و هر گام را به دقیق‌ترین کارمند بسپار.",
            "",
            "کارمندان و ابزارهایشان:",
        ]
        for employee in EMPLOYEES:
            if employee.id == "manager":
                continue
            tool_bits = []
            for tool_id in employee.tools:
                spec = TOOL_SPECS.get(tool_id)
                if not spec:
                    continue
                fields = ", ".join(f"{key}: {desc}" for key, desc in spec.fields.items())
                tool_bits.append(f"{tool_id}({fields})")
            tools_text = "؛ ".join(tool_bits) if tool_bits else "بدون ابزار اجرایی"
            lines.append(f"- {employee.id}: {employee.name} — {employee.role} | ابزارها: {tools_text}")

        lines.extend(
            [
                "",
                "قواعد برنامه‌ریزی:",
                f"1) بین ۱ تا {self.settings.max_steps} گام. فقط کار لازم را برنامه‌ریزی کن.",
                "2) هر گام دقیقاً یک کارمند و حداکثر یک ابزار دارد. برای گام‌های متنی، tool را \"none\" بگذار.",
                "3) اگر ابزاری لازم است، tool_input را با آرگومان‌های دقیق پر کن. آرگومان‌ها را از درخواست کاربر استخراج کن؛ حدس بی‌پایه نزن.",
                "4) اگر ابزار به محتوایی نیاز دارد که کارمند در گام قبل تولید می‌کند، مقدار را دقیقاً {{previous_report}} بگذار.",
                "5) برای ارسال ایمیل یا ذخیره در درایو، ابتدا گام تولید متن (نویسنده) و سپس گام ابزار با {{previous_report}}.",
                "6) اگر درخواست مبهم است، یک گام تحلیل کوتاه برای مدیر یا نویسنده کافی است.",
                "7) ترتیب گام‌ها باید منطقی و قابل اجرا باشد.",
                "8) برای پروژهٔ کدنویسی: engineer فایل‌ها را با save_file می‌سازد (در پوشه‌ای مثل project)؛ گام آخر engineer با github_publish_project همان پوشه را در گیت‌هاب منتشر می‌کند.",
                "9) برای ویدیوی سریالی: cinema با cinema_create_series قسمت‌ها را می‌سازد؛ سپس cinema_project_status و در صورت آماده بودن cinema_publish برای youtube/gdrive/telegram. فیسبوک با facebook_post از social انجام می‌شود.",
                "10) برای انتشار زمان‌بندی‌شده: social یا manager با schedule_job یک زمان‌بندی واقعی می‌سازد؛ ساعت به وقت تهران و روزها ۱ دوشنبه تا ۷ یکشنبه.",
                "11) ترجمه را به writer بسپار. برای ایمیل از social با gmail_send و برای بایگانی متن در درایو از archivist با drive_create_text استفاده کن.",
                "",
                "نمونه‌ها:",
                '- «درباره وضعیت هوش مصنوعی گزارش بنویس و در درایو ذخیره کن» → researcher با web_search، writer بدون ابزار، archivist با drive_create_text و content={{previous_report}}.',
                '- «یک پروژهٔ FastAPI بساز و در گیت‌هاب بگذار» → سه گام engineer: save_file برای main.py و requirements.txt، سپس github_publish_project با folder=project.',
                '- «یک سریال سه‌قسمتی دربارهٔ تاریخ بامیان بساز و در یوتیوب منتشر کن» → cinema با cinema_create_series (episodes=3)، سپس cinema_project_status (wait_seconds=90)، سپس cinema_publish با target=youtube.',
                '- «هر روز ساعت ۱۸ یک ویدیو بساز و در تلگرام منتشر کن» → manager یا social با schedule_job (time=18:00) و prompt کامل.',
                '- «این متن را به انگلیسی ترجمه کن» → writer بدون ابزار.',
                '- «به manager@example.com ایمیل بزن و خلاصه جلسه را بفرست» → writer بدون ابزار، social با gmail_send و body={{previous_report}}.',
                "",
                "خروجی فقط یک JSON معتبر با این ساختار باشد و هیچ متن اضافه‌ای ننویس:",
                '{"summary": "خلاصهٔ یک‌خطی برنامه", "steps": ['
                '{"agent": "researcher", "title": "عنوان کوتاه گام", "instruction": "دستور دقیق و کامل برای کارمند", '
                '"tool": "web_search", "tool_input": {"query": "..."}}]}',
                "اگر ابزاری لازم نیست: \"tool\": \"none\", \"tool_input\": {}.",
            ]
        )
        return "\n".join(lines)

    def _normalize_plan(self, data: dict[str, Any], prompt: str) -> Plan:
        summary = str(data.get("summary") or data.get("plan") or "").strip()
        raw_steps = data.get("steps")
        if not isinstance(raw_steps, list):
            raw_steps = []
        steps: list[PlanStep] = []
        for raw in raw_steps[: self.settings.max_steps]:
            if not isinstance(raw, dict):
                continue
            agent = get_employee(
                str(raw.get("agent") or raw.get("agent_id") or raw.get("employee") or "")
            )
            tool = str(raw.get("tool") or raw.get("tool_id") or "").strip().lower()
            if tool in {"none", "null", "", "بدون ابزار"}:
                tool = ""
            if tool not in agent.tools:
                tool = ""
            tool_input = raw.get("tool_input") or raw.get("tool_args") or raw.get("arguments")
            if not isinstance(tool_input, dict):
                tool_input = {}
            instruction = str(
                raw.get("instruction") or raw.get("task") or raw.get("description") or ""
            ).strip()
            title = str(raw.get("title") or "").strip() or truncate(instruction, 60) or "اجرای گام"
            if not instruction:
                instruction = title
            steps.append(
                PlanStep(
                    agent_id=agent.id,
                    title=title,
                    instruction=instruction,
                    tool=tool,
                    tool_input=tool_input,
                )
            )

        if not steps:
            return _fallback_plan(prompt, self.settings.max_steps)
        if not summary:
            summary = "؛ ".join(step.title for step in steps)
        return Plan(summary=truncate(summary, 300), steps=steps, raw=json.dumps(data, ensure_ascii=False))

    # ----------------------------- execution -----------------------------

    async def _run_step(
        self,
        task: dict[str, Any],
        plan: Plan,
        step: PlanStep,
        index: int,
        reports: list[dict[str, str]],
        mobile_devices: set[str] | None = None,
        existing_step: dict[str, Any] | None = None,
    ) -> None:
        if mobile_devices is None:
            mobile_devices = set()
        employee = get_employee(step.agent_id)
        tool = step.tool if step.tool in employee.tools else ""
        tool_input = self._fill_placeholders(step.tool_input, reports, task["prompt"])
        if existing_step:
            record = existing_step
            self.store.update_step(
                record["id"],
                status="running",
                tool=tool,
                tool_input=json.dumps(tool_input, ensure_ascii=False),
                error="",
                tool_ok=None,
                tool_summary="",
                tool_detail="",
                report="",
                started_at=now_iso(),
                finished_at="",
                duration_ms=0,
            )
            record = self.store.get_step(record["id"]) or record
        else:
            record = self.store.create_step(
                task_id=task["id"],
                idx=index + 1,
                agent_id=employee.id,
                agent_name=employee.name,
                title=step.title,
                instruction=step.instruction,
                tool=tool,
                tool_input=tool_input,
            )
            self.store.update_step(record["id"], status="running", started_at=now_iso())
            record = self.store.get_step(record["id"]) or record
            try:
                self.store.record_employee_message(
                    employee.id,
                    "user",
                    f"{step.title}\n\n{step.instruction}",
                    title=f"گفتگوی {employee.name}",
                    task_id=task["id"],
                    meta={"kind": "assignment", "step": step.title},
                )
            except Exception:  # noqa: BLE001 - history must not break the task
                logger.exception("Could not record assignment for %s", employee.id)
        step_started = time.perf_counter()
        self.bus.publish(task["id"], "step.started", {"step": record})

        tool_outcome = None
        if tool:
            ctx = ToolContext(
                settings=self.settings,
                task_id=task["id"],
                composio=self.composio,
                http=self.http,
                bamyan=self.bamyan,
                scheduler=self.scheduler,
                images=self.images,
                mobile=self.mobile,
                media=self.media,
            )
            tool_outcome = None
            if tool in MOBILE_ACTION_TOOLS and self.settings.mobilerun_auto_power:
                requested_device = str(tool_input.get("device_id") or "").strip()
                powered_device = requested_device if requested_device in mobile_devices else ""
                if not powered_device and not requested_device and len(mobile_devices) == 1:
                    powered_device = next(iter(mobile_devices))
                if not powered_device:
                    try:
                        powered_device = await self._ensure_mobile_power(
                            task["id"], requested_device
                        )
                    except Exception as exc:  # noqa: BLE001 - report and keep the task alive
                        tool_outcome = ToolOutcome(
                            False,
                            f"گوشی ابری آماده نشد: {str(exc)[:300]}",
                            detail="کار گوشی اجرا نشد تا از مصرف بی‌دلیل اعتبار جلوگیری شود.",
                            meta={"code": "mobile_power_failed"},
                        )
                    else:
                        mobile_devices.add(powered_device)
                if powered_device:
                    tool_input = {**tool_input, "device_id": powered_device}
            if tool_outcome is None:
                tool_outcome = await run_tool(tool, tool_input, ctx)
            tool_detail = truncate(tool_outcome.detail or "", 8000)
            self.store.update_step(
                record["id"],
                tool_ok=1 if tool_outcome.ok else 0,
                tool_summary=tool_outcome.summary,
                tool_detail=tool_detail,
            )
            record = self.store.get_step(record["id"]) or record
            self.bus.publish(
                task["id"],
                "step.tool",
                {
                    "step_id": record["id"],
                    "step": record,
                    "tool": tool,
                    "tool_label": TOOL_SPECS[tool].label,
                    "ok": tool_outcome.ok,
                    "summary": tool_outcome.summary,
                    "detail": tool_detail,
                    "hint": tool_outcome.meta.get("hint", ""),
                },
            )
            if not tool_outcome.ok and self.healer:
                self.healer.record_tool_failure(
                    title=f"خطای ابزار {TOOL_SPECS[tool].label}",
                    error=tool_outcome.summary,
                    context={
                        "tool": tool,
                        "tool_input": tool_input,
                        "hint": tool_outcome.meta.get("hint", ""),
                        "task_id": task["id"],
                    },
                    task_id=task["id"],
                    step_id=record["id"],
                    agent_id=employee.id,
                )

        try:
            report = await self._agent_report(
                employee=employee,
                task=task,
                plan=plan,
                step=step,
                tool=tool,
                tool_outcome=tool_outcome,
                reports=reports,
            )
        except LLMError as exc:
            message = f"⚠️ این گام کامل نشد؛ مدل هوش مصنوعی پاسخ نداد: {exc}"
            self.store.update_step(
                record["id"],
                status="failed",
                error=message,
                report=message,
                finished_at=now_iso(),
                duration_ms=int((time.perf_counter() - step_started) * 1000),
            )
            failed = self.store.get_step(record["id"]) or record
            self.bus.publish(task["id"], "step.failed", {"step": failed, "error": message})
            if self.healer:
                self.healer.record_issue(
                    title=f"خطای مدل در گام {step.title}",
                    error=message,
                    kind="llm",
                    source="employee",
                    severity="medium",
                    context={
                        "task_id": task["id"],
                        "agent_id": employee.id,
                        "step_id": record["id"],
                        "prompt": truncate(task.get("prompt", ""), 1000),
                    },
                    task_id=task["id"],
                    step_id=record["id"],
                    agent_id=employee.id,
                    auto=False,
                    status="reported",
                )
            reports.append(
                {"agent": employee.name, "title": step.title, "report": message}
            )
            return

        duration_ms = int((time.perf_counter() - step_started) * 1000)
        self.store.update_step(
            record["id"],
            status="completed",
            report=report,
            finished_at=now_iso(),
            duration_ms=duration_ms,
        )
        completed = self.store.get_step(record["id"]) or record
        self.bus.publish(task["id"], "step.completed", {"step": completed})
        reports.append(
            {"agent": employee.name, "title": step.title, "report": report}
        )
        self._remember_step(employee, task, step, report, tool)

    async def _ensure_mobile_power(self, task_id: str, device_id: str) -> str:
        if self.mobile is None:
            raise RuntimeError("کلاینت MobileRun تنظیم نشده است.")
        result = await self.mobile.power_on(device_id)
        data = result if isinstance(result, dict) else {}
        actual = str(data.get("device_id") or device_id or "").strip()
        if not actual:
            raise RuntimeError("شناسهٔ گوشی پس از روشن شدن مشخص نشد.")
        self.bus.publish(
            task_id,
            "mobile.power",
            {
                "action": "on",
                "device_id": actual,
                "state": data.get("state", ""),
                "message": data.get("message", ""),
                "ok": True,
            },
        )
        return actual

    async def _release_mobile_devices(self, task_id: str, devices: set[str]) -> None:
        if not devices:
            return
        for device_id in list(devices):
            try:
                result = await self.mobile.power_off(device_id) if self.mobile else None
                data = result if isinstance(result, dict) else {}
                self.bus.publish(
                    task_id,
                    "mobile.power",
                    {
                        "action": "off",
                        "device_id": device_id,
                        "state": data.get("state", ""),
                        "message": data.get("message", ""),
                        "ok": True,
                    },
                )
            except Exception as exc:  # noqa: BLE001 - cleanup must not hide the task result
                logger.warning("Mobile power off failed for %s: %s", device_id, exc)
                self.bus.publish(
                    task_id,
                    "mobile.power",
                    {
                        "action": "off",
                        "device_id": device_id,
                        "message": str(exc)[:300],
                        "ok": False,
                    },
                )
            finally:
                devices.discard(device_id)

    async def _agent_report(
        self,
        *,
        employee: Employee,
        task: dict[str, Any],
        plan: Plan,
        step: PlanStep,
        tool: str,
        tool_outcome: Any,
        reports: list[dict[str, str]],
    ) -> str:
        system = (
            f"تو {employee.name} هستی؛ {employee.role} در «دفتر کار هوشمند رحمت‌الله».\n"
            f"{employee.prompt}\n\n"
            f"تاریخ امروز: {_today()}\n"
            "قواعد: فارسی روان و دقیق بنویس؛ از خودت منبع یا واقعیت نساز؛ "
            "اگر ابزار خطا داد، صادقانه بگو و جایگزین قابل اجرا پیشنهاد بده؛ "
            "هر مسیر یا پیوند فایل را عیناً از «جزئیات نتیجه» کپی کن و هیچ شناسه‌ای از خودت نساز؛ "
            "گزارش حداکثر ۳۵۰ کلمه و ساختارمند باشد. از تکرار دستور کاربر پرهیز کن."
        )
        memory = self._memory_block(reports)
        long_term = self._long_term_memory(employee)
        tool_block = "این گام ابزار اجرایی ندارد؛ خروجی متنی خودت را ارائه بده."
        if tool and tool_outcome is not None:
            spec = TOOL_SPECS[tool]
            if tool_outcome.ok:
                tool_block = (
                    f"ابزار «{spec.label}» با موفقیت اجرا شد.\n"
                    f"خلاصهٔ نتیجه: {tool_outcome.summary}\n"
                    f"جزئیات نتیجه:\n{truncate(tool_outcome.detail or '', 5000)}"
                )
            else:
                hint = tool_outcome.meta.get("hint", "")
                tool_block = (
                    f"ابزار «{spec.label}» اجرا نشد.\n"
                    f"علت: {tool_outcome.summary}\n"
                    f"{('راهنمای رفع: ' + hint) if hint else ''}\n"
                    "در گزارش بنویس چه چیزی انجام نشد، چرا، و چه جایگزینی انجام دادی."
                )

        user = (
            f"درخواست اصلی کاربر:\n{task['prompt']}\n\n"
            f"برنامهٔ مدیر: {plan.summary}\n\n"
            f"حافظهٔ بلندمدت تو از کارهای قبلی:\n{long_term}\n\n"
            f"گزارش گام‌های قبلی:\n{memory or 'هنوز گامی اجرا نشده است.'}\n\n"
            f"گام فعلی {step.title}:\n{step.instruction}\n\n"
            f"{tool_block}\n\n"
            "حالا گزارش کارت را برای نمایش در دفتر بنویس."
        )
        reply = await self.llm.complete(
            [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.55,
            max_tokens=1400,
        )
        return reply.text.strip()

    async def _synthesize(
        self, task: dict[str, Any], plan: Plan, reports: list[dict[str, str]]
    ) -> str:
        steps = self.store.list_steps(task["id"])
        failed_tools = [
            step for step in steps if step["tool"] and step["tool_ok"] is False
        ]
        system = (
            f"{MANAGER.prompt}\n\n"
            "تو الان در حال تحویل پاسخ نهایی به کاربر هستی. "
            "خروجی باید یک پاسخ کامل، ساختارمند و آمادهٔ استفاده باشد؛ نه فهرست گزارش‌ها. "
            "اگر ابزاری خطا داده، در بخش کوتاه «محدودیت‌ها» صادقانه بنویس. "
            "هر فایل، تصویر، ایمیل یا اقدامی که انجام شده را با مسیر یا پیوند بیاور؛ "
            "پیوند فایل را عیناً از گزارش ابزار کپی کن و شناسهٔ تازه نساز. "
            "فارسی روان، بدون مقدمهٔ طولانی، با تیترهای کوتاه."
        )
        memory = self._memory_block(reports, limit=1800)
        issues = "\n".join(
            f"- {step['agent_name']} / {step['tool']}: {step['tool_summary'] or step['error']}"
            for step in failed_tools
        ) or "موردی نیست."
        user = (
            f"درخواست کاربر:\n{task['prompt']}\n\n"
            f"برنامه: {plan.summary}\n\n"
            f"گزارش کارمندان:\n{memory or 'گزارشی ثبت نشده است.'}\n\n"
            f"خطاهای ابزار:\n{issues}\n\n"
            "پاسخ نهایی را بنویس. اگر درخواست نیاز به اقدام بعدی دارد، آن را در پایان و کوتاه بنویس."
        )
        try:
            reply = await self.llm.complete(
                [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=0.5,
                max_tokens=1800,
            )
            return self._with_files(task["id"], reply.text.strip())
        except LLMError as exc:
            logger.warning("Final synthesis failed: %s", exc)
            if not reports:
                return (
                    "متأسفانه پاسخ‌گویی مدل هوش مصنوعی در این لحظه ممکن نشد. "
                    "چند دقیقه بعد دوباره تلاش کنید یا تنظیمات مدل را بررسی کنید."
                )
            body = "\n\n".join(
                f"### {item['agent']} — {item['title']}\n{item['report']}" for item in reports
            )
            note = f"\n\n> محدودیت: جمع‌بندی نهایی انجام نشد ({exc})."
            return self._with_files(task["id"], f"## نتیجهٔ کار دفتر\n\n{body}{note}")

    # ----------------------------- helpers -----------------------------

    def _produced_files(self, task_id: str) -> list[dict[str, str]]:
        files: list[dict[str, str]] = []
        seen: set[str] = set()
        for step in self.store.list_steps(task_id):
            for match in FILE_LINK_RE.finditer(step.get("tool_detail") or ""):
                url = match.group(1)
                if url in seen:
                    continue
                seen.add(url)
                files.append({"url": url, "name": url.rsplit("/", 1)[-1]})
        return files

    def _with_files(self, task_id: str, text: str) -> str:
        files = self._produced_files(task_id)
        if not files:
            return text
        lines = ["", "### فایل‌های تولیدشده"]
        lines.extend(f"- [{item['name']}]({item['url']})" for item in files)
        return f"{text}\n" + "\n".join(lines)

    def _memory_block(self, reports: list[dict[str, str]], limit: int = 1200) -> str:
        lines = []
        for index, item in enumerate(reports, start=1):
            lines.append(
                f"### {index}. {item['agent']} — {item['title']}\n{truncate(item['report'], limit)}"
            )
        return "\n\n".join(lines)

    def _long_term_memory(self, employee: Employee, limit: int = 5) -> str:
        try:
            items = self.store.list_employee_memory(employee.id, limit=limit)
        except Exception:  # noqa: BLE001 - memory is best-effort context
            return "حافظه در دسترس نیست."
        if not items:
            return "هنوز حافظه‌ای ثبت نشده است."
        return "\n".join(
            f"- {truncate(item['content'], 300)}" for item in reversed(items)
        )

    def _fill_placeholders(
        self,
        value: Any,
        reports: list[dict[str, str]],
        prompt: str,
    ) -> Any:
        if isinstance(value, dict):
            return {
                key: self._fill_placeholders(item, reports, prompt)
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [self._fill_placeholders(item, reports, prompt) for item in value]
        if not isinstance(value, str):
            return value

        def replace(match: re.Match) -> str:
            token = match.group(1).strip()
            if token == "previous_report":
                return reports[-1]["report"] if reports else ""
            if token == "all_reports":
                return "\n\n".join(item["report"] for item in reports)
            if token == "request":
                return prompt
            if token == "date":
                return _today()
            indexed = re.fullmatch(r"report:(\d+)", token)
            if indexed:
                position = int(indexed.group(1)) - 1
                if 0 <= position < len(reports):
                    return reports[position]["report"]
            return match.group(0)

        return re.sub(r"\{\{\s*([^{}]+?)\s*\}\}", replace, value)


def _plan_from_state(data: Any) -> Plan | None:
    if not isinstance(data, dict):
        return None
    raw_steps = data.get("steps")
    if not isinstance(raw_steps, list) or not raw_steps:
        return None
    steps: list[PlanStep] = []
    for raw in raw_steps:
        if not isinstance(raw, dict):
            continue
        agent = get_employee(str(raw.get("agent_id") or raw.get("agent") or ""))
        tool = str(raw.get("tool") or "").strip().lower()
        if tool not in agent.tools:
            tool = ""
        tool_input = raw.get("tool_input")
        if not isinstance(tool_input, dict):
            tool_input = {}
        instruction = str(raw.get("instruction") or raw.get("title") or "").strip()
        title = str(raw.get("title") or "").strip() or truncate(instruction, 60) or "اجرای گام"
        steps.append(
            PlanStep(
                agent_id=agent.id,
                title=title,
                instruction=instruction or title,
                tool=tool,
                tool_input=tool_input,
            )
        )
    if not steps:
        return None
    summary = str(data.get("summary") or "").strip() or "؛ ".join(step.title for step in steps)
    return Plan(summary=truncate(summary, 300), steps=steps)


def _fallback_plan(prompt: str, max_steps: int) -> Plan:
    lowered = prompt.lower()
    if any(word in prompt for word in ("ایمیل", "جیمیل", "email")) or "mail" in lowered:
        agent_id, title = "researcher", "آماده‌سازی پاسخ ارتباطی"
    elif any(word in prompt for word in ("گیت‌هاب", "گیت هاب", "github", "مخزن", "پروژه")) or "repo" in lowered:
        agent_id, title = "engineer", "ساخت و انتشار پروژه"
    elif any(word in prompt for word in ("ویدیو", "سریال", "بامیان", "فیلم")):
        agent_id, title = "cinema", "تولید ویدیوی سریالی"
    elif any(word in prompt for word in ("انتشار", "یوتیوب", "فیسبوک", "تلگرام", "زمان‌بندی", "زمان بندی")):
        agent_id, title = "social", "انتشار و زمان‌بندی"
    elif any(word in prompt for word in ("درایو", "drive", "فایل")) or "file" in lowered:
        agent_id, title = "archivist", "سازمان‌دهی فایل و سند"
    elif any(word in prompt for word in ("کد", "برنامه", "باگ", "خطا")) or "code" in lowered:
        agent_id, title = "engineer", "بررسی فنی و ارائهٔ راه‌حل"
    elif any(word in prompt for word in ("ترجمه", "جستجو", "خبر", "تحقیق", "پژوهش")):
        agent_id, title = "researcher", "پژوهش، ترجمه و جمع‌بندی"
    elif any(word in prompt for word in ("بنویس", "متن", "مقاله")):
        agent_id, title = "writer", "نگارش و ویرایش پاسخ"
    else:
        agent_id, title = "manager", "تحلیل درخواست و پاسخ مستقیم"
    employee = get_employee(agent_id)
    instruction = (
        "درخواست کاربر را کامل بررسی کن و بهترین پاسخ ممکن را با تخصص خودت بده. "
        "اگر برای انجام کار به ابزار یا اتصال بیرونی نیاز است، شفاف توضیح بده."
    )
    return Plan(
        summary=f"اجرای سادهٔ درخواست با {employee.name}",
        steps=[
            PlanStep(
                agent_id=employee.id,
                title=title,
                instruction=instruction,
                tool="",
                tool_input={},
            )
        ][:max_steps],
        raw="fallback",
    )


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")
