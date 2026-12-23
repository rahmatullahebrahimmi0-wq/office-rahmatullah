from __future__ import annotations

import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from .bamyan import BamyanClient
from .composio_client import OFFICE_TOOLKITS, ComposioClient, ComposioError
from .config import BASE_DIR, Settings
from .employees import EMPLOYEES, MANAGER, employees_public
from .healing import HealingError, SelfHealingManager
from .images import ImageStudio
from .llm import LLMClient, LLMError
from .mobilerun import MobileRunClient
from .orchestrator import EventBus, Orchestrator
from .scheduler import ScheduleError, Scheduler, normalize_networks
from .store import Store
from .tools import TOOL_SPECS, tools_public
from .utils import now_iso

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("office")

STATIC_DIR = BASE_DIR / "static"
APP_VERSION = "1.3.0"
TERMINAL_STATUSES = {"completed", "failed", "cancelled"}


class TaskCreate(BaseModel):
    prompt: str = Field(min_length=2, max_length=8000)

    @field_validator("prompt")
    @classmethod
    def _clean_prompt(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("متن دستور خیلی کوتاه است.")
        return cleaned


class InstantChat(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[dict[str, str]] = []


class ScheduleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    prompt: str = Field(min_length=5, max_length=4000)
    time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    days: list[int] = []
    networks: list[str] = []
    enabled: bool = True

    @field_validator("days")
    @classmethod
    def _valid_days(cls, value: list[int]) -> list[int]:
        if any(day < 1 or day > 7 for day in value):
            raise ValueError("روزهای هفته باید بین ۱ تا ۷ باشند.")
        return sorted(set(value))

    @field_validator("networks")
    @classmethod
    def _valid_networks(cls, value: list[str]) -> list[str]:
        try:
            return normalize_networks(value)
        except ScheduleError as exc:
            raise ValueError(str(exc)) from exc


class HealingCheckRequest(BaseModel):
    auto_fix: bool = True


class ScheduleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    prompt: str | None = Field(default=None, min_length=5, max_length=4000)
    time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    days: list[int] | None = None
    networks: list[str] | None = None
    enabled: bool | None = None

    @field_validator("days")
    @classmethod
    def _valid_days_update(cls, value: list[int] | None) -> list[int] | None:
        if value is None:
            return None
        if any(day < 1 or day > 7 for day in value):
            raise ValueError("روزهای هفته باید بین ۱ تا ۷ باشند.")
        return sorted(set(value))

    @field_validator("networks")
    @classmethod
    def _valid_networks_update(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        try:
            return normalize_networks(value)
        except ScheduleError as exc:
            raise ValueError(str(exc)) from exc


def create_app(
    settings: Settings | None = None,
    llm: Any | None = None,
    composio: Any | None = None,
    store: Store | None = None,
    bamyan: Any | None = None,
    healer: Any | None = None,
) -> FastAPI:
    resolved_settings = settings or Settings.load()
    resolved_settings.ensure_dirs()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = resolved_settings
        app.state.store = store or Store(resolved_settings.db_path)
        interrupted = app.state.store.mark_interrupted_tasks()
        if interrupted:
            logger.info("Marked %s interrupted task(s) as failed", interrupted)
        app.state.llm = llm or LLMClient(resolved_settings)
        app.state.composio = composio or ComposioClient(resolved_settings)
        app.state.bamyan = bamyan or BamyanClient(resolved_settings)
        app.state.images = ImageStudio(resolved_settings)
        app.state.mobile = MobileRunClient(resolved_settings)
        app.state.http = httpx.AsyncClient(
            timeout=httpx.Timeout(resolved_settings.request_timeout, connect=20.0),
            headers={"User-Agent": "office-rahmatullah/1.0"},
        )
        app.state.bus = EventBus()
        app.state.healer = healer or SelfHealingManager(
            settings=resolved_settings,
            store=app.state.store,
            llm=app.state.llm,
            bus=app.state.bus,
        )
        app.state.orchestrator = Orchestrator(
            settings=resolved_settings,
            store=app.state.store,
            llm=app.state.llm,
            composio=app.state.composio,
            bus=app.state.bus,
            http=app.state.http,
            bamyan=app.state.bamyan,
            healer=app.state.healer,
            images=app.state.images,
            mobile=app.state.mobile,
        )
        app.state.scheduler = Scheduler(
            store=app.state.store,
            orchestrator=app.state.orchestrator,
            settings=resolved_settings,
            healer=app.state.healer,
        )
        app.state.orchestrator.scheduler = app.state.scheduler
        await app.state.scheduler.start()
        warmup = getattr(app.state.llm, "warmup", None)
        if warmup:
            await warmup()
        logger.info(
            "Office Rahmatullah ready | provider=%s | composio=%s",
            app.state.llm.status().get("provider"),
            "configured" if resolved_settings.composio_api_key else "missing",
        )
        try:
            yield
        finally:
            await app.state.scheduler.stop()
            await app.state.orchestrator.shutdown()
            closer = getattr(app.state.healer, "shutdown", None)
            if closer:
                await closer()
            await app.state.http.aclose()
            for resource in (
                app.state.llm,
                app.state.composio,
                app.state.bamyan,
                app.state.images,
                app.state.mobile,
            ):
                closer = getattr(resource, "aclose", None)
                if closer:
                    await closer()
            app.state.store.close()

    app = FastAPI(
        title="اتاق کار رحمت‌الله",
        description="دفتر هوشمند چندعاملی و زمان‌بندی‌شده با هفت کارمند، Pollinations/OpenRouter، Bamyan Cinema و Composio",
        version=APP_VERSION,
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def capture_system_errors(request: Request, call_next: Any) -> Any:
        try:
            return await call_next(request)
        except Exception as exc:  # noqa: BLE001 - log then preserve the original error
            healer_ref = getattr(request.app.state, "healer", None)
            if healer_ref and not request.url.path.startswith("/api/healing"):
                healer_ref.record_issue(
                    title=f"خطای API در {request.url.path}",
                    error=str(exc),
                    kind="system",
                    source="api",
                    severity="high",
                    context={
                        "method": request.method,
                        "path": request.url.path,
                        "query": str(request.url.query),
                    },
                )
            raise

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    app.mount(
        "/files",
        StaticFiles(directory=str(resolved_settings.workspace_dir)),
        name="files",
    )

    @app.get("/", include_in_schema=False)
    async def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/health")
    async def health(request: Request) -> dict[str, Any]:
        return {
            "status": "ok",
            "version": APP_VERSION,
            "now": now_iso(),
            "tasks": request.app.state.store.count_tasks(),
        }

    @app.get("/api/employees")
    async def employees() -> dict[str, Any]:
        return {
            "employees": employees_public(),
            "tools": tools_public(),
        }

    @app.get("/api/status")
    async def status(request: Request) -> dict[str, Any]:
        llm_status = request.app.state.llm.status()
        composio_result, bamyan_result, mobile_result = await asyncio.gather(
            request.app.state.composio.status(),
            request.app.state.bamyan.status(),
            request.app.state.mobile.status(),
            return_exceptions=True,
        )
        if isinstance(composio_result, Exception):
            logger.warning("Composio status failed: %s", composio_result)
            composio_status = {
                "configured": bool(request.app.state.settings.composio_api_key),
                "reachable": False,
                "execution_available": None,
                "connections": {
                    slug: {
                        "toolkit": slug,
                        "label": label,
                        "connected": False,
                        "status": "",
                        "account_id": "",
                    }
                    for slug, label in OFFICE_TOOLKITS.items()
                },
                "error": str(composio_result)[:300],
                "hint": "وضعیت Composio در دسترس نیست.",
            }
        else:
            composio_status = composio_result
        if isinstance(bamyan_result, Exception):
            logger.warning("Bamyan status failed: %s", bamyan_result)
            bamyan_status = {
                "configured": True,
                "reachable": False,
                "base_url": request.app.state.settings.bamyan_api_url,
                "version": "",
                "projects": 0,
                "queue": 0,
                "targets": ["youtube", "gdrive", "telegram"],
                "error": str(bamyan_result)[:300],
            }
        else:
            bamyan_status = bamyan_result
        if isinstance(mobile_result, Exception):
            logger.warning("MobileRun status failed: %s", mobile_result)
            mobile_status = {
                "configured": bool(request.app.state.settings.mobilerun_api_key),
                "reachable": False,
                "devices": [],
                "device_count": 0,
                "default_device_id": request.app.state.settings.mobilerun_device_id,
                "model": request.app.state.settings.mobilerun_model,
                "error": str(mobile_result)[:300],
                "hint": "وضعیت MobileRun در دسترس نیست.",
                "console_url": "https://cloud.mobilerun.ai",
                "last_task": None,
            }
        else:
            mobile_status = mobile_result
        return {
            "ok": True,
            "version": APP_VERSION,
            "now": now_iso(),
            "llm": llm_status,
            "composio": composio_status,
            "bamyan": bamyan_status,
            "mobile": mobile_status,
            "images": await request.app.state.images.check(),
            "github": {
                "configured": bool(request.app.state.settings.github_token),
                "owner": request.app.state.settings.github_owner,
                "mode": "api" if request.app.state.settings.github_token else "composio",
            },
            "healing": request.app.state.healer.status(),
            "scheduler": request.app.state.scheduler.status(),
            "employees": len(EMPLOYEES),
            "tools": len(TOOL_SPECS),
            "tasks": request.app.state.store.count_tasks(),
        }

    @app.post("/api/chat/instant")
    async def instant_chat(payload: InstantChat, request: Request) -> dict[str, Any]:
        settings = request.app.state.settings
        llm = request.app.state.llm
        system_prompt = (
            f"{MANAGER.prompt}\n\n"
            "این یک گفت‌وگوی صوتی زنده است. پاسخ کوتاه، شفاهی و حداکثر سه جمله بده؛ "
            "اگر کاربر کار بزرگ یا چندمرحله‌ای خواست، در یک جمله بگو که آن را به کارمندان می‌سپاری."
        )
        messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
        for item in payload.history[-6:]:
            role = str(item.get("role") or "").strip()
            content = str(item.get("content") or "").strip()
            if role in {"user", "assistant"} and content:
                messages.append({"role": role, "content": content[:1500]})
        messages.append({"role": "user", "content": payload.message.strip()})

        started = time.perf_counter()
        try:
            reply = await llm.complete(
                messages,
                temperature=0.4,
                max_tokens=settings.groq_voice_max_tokens,
            )
        except LLMError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return {
            "reply": reply.text,
            "provider": reply.provider,
            "model": reply.model,
            "latency_ms": reply.latency_ms,
            "roundtrip_ms": elapsed_ms,
            "fast": reply.provider == "groq" and elapsed_ms < 2000,
        }

    @app.post("/api/voice/transcribe")
    async def transcribe_voice(
        request: Request,
        file: UploadFile = File(...),
        language: str = Form("fa"),
    ) -> dict[str, Any]:
        audio = await file.read()
        if not audio:
            raise HTTPException(status_code=400, detail="فایل صوتی خالی است.")
        if len(audio) > 20 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="فایل صوتی بزرگ‌تر از ۲۰ مگابایت است.")
        started = time.perf_counter()
        try:
            result = await request.app.state.llm.transcribe(
                audio,
                filename=file.filename or "voice.webm",
                language=language,
                content_type=file.content_type or "audio/webm",
            )
        except LLMError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return {
            "text": result.text,
            "model": result.model,
            "latency_ms": result.latency_ms,
            "roundtrip_ms": int((time.perf_counter() - started) * 1000),
        }

    @app.get("/api/mobile/devices")
    async def mobile_devices(request: Request) -> dict[str, Any]:
        return {"status": await request.app.state.mobile.status(force=True)}

    @app.get("/api/tasks")
    async def list_tasks(request: Request, limit: int = 20) -> dict[str, Any]:
        limit = min(max(limit, 1), 100)
        return {"tasks": request.app.state.store.list_tasks(limit=limit)}

    @app.post("/api/tasks", status_code=202)
    async def create_task(payload: TaskCreate, request: Request) -> dict[str, Any]:
        task = request.app.state.orchestrator.start(payload.prompt)
        return {"task_id": task["id"], "task": task}

    @app.get("/api/tasks/{task_id}")
    async def get_task(task_id: str, request: Request) -> dict[str, Any]:
        task = request.app.state.store.get_task(task_id)
        if not task:
            raise HTTPException(status_code=404, detail="این کار پیدا نشد.")
        return {"task": task, "steps": request.app.state.store.list_steps(task_id)}

    @app.post("/api/tasks/{task_id}/cancel")
    async def cancel_task(task_id: str, request: Request) -> dict[str, Any]:
        task = request.app.state.store.get_task(task_id)
        if not task:
            raise HTTPException(status_code=404, detail="این کار پیدا نشد.")
        if task["status"] in TERMINAL_STATUSES:
            return {"cancelled": False, "task": task}
        cancelled = request.app.state.orchestrator.cancel(task_id)
        return {"cancelled": cancelled, "task": request.app.state.store.get_task(task_id)}

    @app.get("/api/tasks/{task_id}/events")
    async def task_events(task_id: str, request: Request) -> StreamingResponse:
        store_ref = request.app.state.store
        bus = request.app.state.bus
        task = store_ref.get_task(task_id)
        if not task:
            raise HTTPException(status_code=404, detail="این کار پیدا نشد.")

        async def stream() -> AsyncIterator[str]:
            queue = await bus.subscribe(task_id)
            try:
                current = store_ref.get_task(task_id)
                steps = store_ref.list_steps(task_id)
                yield _sse(
                    {
                        "type": "snapshot",
                        "data": {"task": current, "steps": steps},
                        "ts": now_iso(),
                    }
                )
                if current and current["status"] in TERMINAL_STATUSES:
                    yield _sse(
                        {
                            "type": f"task.{current['status']}",
                            "data": {"task": current, "steps": steps},
                            "ts": now_iso(),
                        }
                    )
                    return
                while True:
                    try:
                        event = await asyncio.wait_for(queue.get(), timeout=15)
                    except asyncio.TimeoutError:
                        yield ": ping\n\n"
                        continue
                    yield _sse(event)
                    if str(event.get("type", "")).split(".")[-1] in TERMINAL_STATUSES:
                        break
            finally:
                bus.unsubscribe(task_id, queue)

        return StreamingResponse(
            stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache, no-transform",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    @app.get("/api/stats")
    async def stats(request: Request, days: int = 7) -> dict[str, Any]:
        return request.app.state.store.stats(days=days)

    @app.get("/api/healing")
    async def healing_dashboard(request: Request, limit: int = 40) -> dict[str, Any]:
        manager = request.app.state.healer
        return {
            "status": manager.status(),
            "issues": request.app.state.store.list_healing_issues(limit=limit),
            "summary": request.app.state.store.healing_summary(),
        }

    @app.get("/api/healing/issues/{issue_id}")
    async def healing_issue(issue_id: str, request: Request) -> dict[str, Any]:
        issue = request.app.state.store.get_healing_issue(issue_id)
        if not issue:
            raise HTTPException(status_code=404, detail="این گزارش خودترمیمی پیدا نشد.")
        return {"issue": issue}

    @app.post("/api/healing/check", status_code=202)
    async def healing_check(
        request: Request, payload: HealingCheckRequest | None = None
    ) -> dict[str, Any]:
        try:
            issue = await request.app.state.healer.run_check(
                auto_fix=True if payload is None else payload.auto_fix
            )
        except HealingError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"issue": issue, "status": request.app.state.healer.status()}

    @app.post("/api/healing/issues/{issue_id}/repair", status_code=202)
    async def healing_repair(issue_id: str, request: Request) -> dict[str, Any]:
        try:
            issue = request.app.state.healer.repair_issue(issue_id)
        except HealingError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"issue": issue, "status": request.app.state.healer.status()}

    @app.get("/api/cinema/status")
    async def cinema_status(request: Request) -> dict[str, Any]:
        return {"status": await request.app.state.bamyan.status(force=True)}

    @app.get("/api/schedules")
    async def list_schedules(request: Request) -> dict[str, Any]:
        scheduler = request.app.state.scheduler
        schedules = scheduler.store.list_schedules()
        return {
            "scheduler": scheduler.status(),
            "schedules": [scheduler.public_schedule(item) for item in schedules],
        }

    @app.post("/api/schedules", status_code=201)
    async def create_schedule(payload: ScheduleCreate, request: Request) -> dict[str, Any]:
        scheduler = request.app.state.scheduler
        try:
            schedule = scheduler.create_schedule(
                name=payload.name,
                prompt=payload.prompt,
                time_of_day=payload.time,
                days=payload.days,
                networks=payload.networks,
                enabled=payload.enabled,
            )
        except ScheduleError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"schedule": scheduler.public_schedule(schedule), "scheduler": scheduler.status()}

    @app.patch("/api/schedules/{schedule_id}")
    async def update_schedule(
        schedule_id: str, payload: ScheduleUpdate, request: Request
    ) -> dict[str, Any]:
        scheduler = request.app.state.scheduler
        try:
            schedule = scheduler.update_schedule(
                schedule_id,
                name=payload.name,
                prompt=payload.prompt,
                time_of_day=payload.time,
                days=payload.days,
                networks=payload.networks,
                enabled=payload.enabled,
            )
        except ScheduleError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"schedule": scheduler.public_schedule(schedule), "scheduler": scheduler.status()}

    @app.delete("/api/schedules/{schedule_id}")
    async def delete_schedule(schedule_id: str, request: Request) -> dict[str, Any]:
        deleted = request.app.state.scheduler.delete_schedule(schedule_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="این زمان‌بندی پیدا نشد.")
        return {"deleted": True, "scheduler": request.app.state.scheduler.status()}

    @app.post("/api/schedules/{schedule_id}/run", status_code=202)
    async def run_schedule(schedule_id: str, request: Request) -> dict[str, Any]:
        scheduler = request.app.state.scheduler
        try:
            task = scheduler.run_now(schedule_id)
        except ScheduleError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {"task": task, "schedule": scheduler.public_schedule(scheduler.store.get_schedule(schedule_id) or {})}

    @app.post("/api/connect/{toolkit}")
    async def connect_toolkit(toolkit: str, request: Request) -> JSONResponse:
        if toolkit not in OFFICE_TOOLKITS:
            raise HTTPException(status_code=404, detail="این سرویس در دفتر تعریف نشده است.")
        try:
            payload = await request.app.state.composio.link(toolkit)
        except ComposioError as exc:
            return JSONResponse(
                status_code=403 if exc.code == "permission" else 400,
                content={
                    "message": exc.message,
                    "hint": exc.hint,
                    "code": exc.code,
                },
            )
        redirect_url = (
            payload.get("redirect_url")
            or payload.get("redirectUrl")
            or payload.get("link")
            or payload.get("url")
            or ""
        )
        return JSONResponse(
            {
                "toolkit": toolkit,
                "redirect_url": redirect_url,
                "payload": payload,
            }
        )

    return app


def _sse(payload: dict[str, Any]) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False, default=str)}\n\n"


app = create_app()
