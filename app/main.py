from __future__ import annotations

import asyncio
import json
import logging
import secrets
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator, Literal

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from .bamyan import BamyanClient
from .composio_client import OFFICE_TOOLKITS, ComposioClient, ComposioError
from .config import BASE_DIR, Settings
from .employees import EMPLOYEE_MAP, EMPLOYEES, MANAGER, employees_public, get_employee
from .healing import HealingError, SelfHealingManager
from .history import build_chat_messages
from .image_queue import ImageQueue
from .images import ImageStudio
from .llm import LLMClient, LLMError
from .media_worker import MediaWorker
from .mobilerun import MobileRunClient
from .orchestrator import EventBus, Orchestrator
from .presence import collect as collect_presence, for_task as presence_for_task
from .publishing import PublishError, PublishingQueue
from .scheduler import ScheduleError, Scheduler, normalize_networks
from .store import Store
from .tools import TOOL_SPECS, tools_public
from .utils import new_id, now_iso
from .video_studio import VideoError, VideoStudio
from .worker import CloudWorker, deployment_report

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("office")

STATIC_DIR = BASE_DIR / "static"
APP_VERSION = "2.2.0"
TERMINAL_STATUSES = {"completed", "failed", "cancelled"}
EMPLOYEE_STATUS_FA = {
    "AVAILABLE": "آماده",
    "IDLE": "بی‌کار",
    "THINKING": "در حال اندیشیدن",
    "WORKING": "در حال کار",
    "WAITING": "در انتظار نوبت",
    "ERROR": "خطا",
    "OFFLINE": "خارج از دسترس",
}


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


class LoginRequest(BaseModel):
    token: str = Field(min_length=1, max_length=512)


class ConversationCreate(BaseModel):
    title: str = Field(default="گفتگوی جدید", max_length=120)


class ConversationUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=120)


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=8000)
    mode: Literal["instant", "task"] = "instant"
    attachments: list[dict[str, Any]] = Field(default_factory=list, max_length=8)

    @field_validator("content")
    @classmethod
    def _clean_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("متن پیام خالی است.")
        return cleaned


class VideoCreate(BaseModel):
    prompt: str = Field(min_length=10, max_length=4000)
    title: str = Field(default="", max_length=160)
    scenes: int = Field(default=0, ge=0, le=6)

    @field_validator("prompt")
    @classmethod
    def _clean_video_prompt(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 10:
            raise ValueError("توضیح ویدیو باید حداقل ۱۰ نویسه باشد.")
        return cleaned


class ImageBatchCreate(BaseModel):
    prompts: list[str] = Field(min_length=1, max_length=24)
    label: str = Field(default="", max_length=120)
    width: int = Field(default=1024, ge=64, le=2048)
    height: int = Field(default=1024, ge=64, le=2048)

    @field_validator("prompts")
    @classmethod
    def _clean_prompts(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values if value.strip()]
        if not cleaned:
            raise ValueError("حداقل یک پرامپت غیرخالی لازم است.")
        return cleaned


class PublishCreate(BaseModel):
    target: Literal["youtube", "facebook", "telegram", "googledrive"]
    video_job_id: str = Field(default="", max_length=80)
    source_path: str = Field(default="", max_length=1000)
    title: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=5000)
    privacy: Literal["public", "private", "unlisted"] | None = None
    chat_id: str = Field(default="", max_length=120)
    page_id: str = Field(default="", max_length=120)
    folder_id: str = Field(default="", max_length=200)
    tags: list[str] = Field(default_factory=list, max_length=20)


class VideoPublishRequest(BaseModel):
    targets: list[Literal["youtube", "facebook", "telegram", "googledrive"]] = Field(
        min_length=1, max_length=4
    )
    title: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=5000)
    privacy: Literal["public", "private", "unlisted"] | None = None
    chat_id: str = Field(default="", max_length=120)
    page_id: str = Field(default="", max_length=120)
    folder_id: str = Field(default="", max_length=200)
    tags: list[str] = Field(default_factory=list, max_length=20)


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
    video_studio: Any | None = None,
    publishing: Any | None = None,
    images: Any | None = None,
    image_queue: Any | None = None,
) -> FastAPI:
    resolved_settings = settings or Settings.load()
    resolved_settings.ensure_dirs()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = resolved_settings
        app.state.store = store or Store(resolved_settings.db_path)
        app.state.llm = llm or LLMClient(resolved_settings)
        app.state.composio = composio or ComposioClient(resolved_settings)
        app.state.bamyan = bamyan or BamyanClient(resolved_settings)
        app.state.images = images or ImageStudio(resolved_settings)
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
        app.state.video_studio = video_studio or VideoStudio(
            settings=resolved_settings,
            store=app.state.store,
            images=app.state.images,
            llm=app.state.llm,
        )
        app.state.publishing = publishing or PublishingQueue(
            settings=resolved_settings,
            store=app.state.store,
            composio=app.state.composio,
        )
        app.state.media_worker = MediaWorker(
            store=app.state.store,
            settings=resolved_settings,
            studio=app.state.video_studio,
            publishing=app.state.publishing,
            version=APP_VERSION,
        )
        app.state.image_queue = image_queue or ImageQueue(
            store=app.state.store,
            settings=resolved_settings,
            images=app.state.images,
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
            media=app.state.media_worker,
        )
        app.state.scheduler = Scheduler(
            store=app.state.store,
            orchestrator=app.state.orchestrator,
            settings=resolved_settings,
            healer=app.state.healer,
        )
        app.state.orchestrator.scheduler = app.state.scheduler
        app.state.worker = CloudWorker(
            store=app.state.store,
            orchestrator=app.state.orchestrator,
            settings=resolved_settings,
            version=APP_VERSION,
        )
        await app.state.scheduler.start()
        await app.state.worker.start()
        await app.state.media_worker.start()
        await app.state.image_queue.start()
        warmup = getattr(app.state.llm, "warmup", None)
        if warmup:
            await warmup()
        logger.info(
            "Office Rahmatullah ready | provider=%s | composio=%s | worker=%s | media=%s",
            app.state.llm.status().get("provider"),
            "configured" if resolved_settings.composio_api_key else "missing",
            "online" if app.state.worker.running else "offline",
            "online" if app.state.media_worker.running else "offline",
        )
        try:
            yield
        finally:
            await app.state.image_queue.stop()
            await app.state.media_worker.stop()
            await app.state.worker.stop()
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
    async def security_headers(request: Request, call_next: Any) -> Any:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "microphone=(self), camera=(), geolocation=()")
        return response

    @app.middleware("http")
    async def access_guard(request: Request, call_next: Any) -> Any:
        required = resolved_settings.office_access_token
        path = request.url.path
        public = (
            path == "/"
            or path.startswith("/static/")
            or path in {"/manifest.webmanifest", "/sw.js", "/api/health", "/api/auth/login", "/api/auth/me", "/api/auth/logout"}
        )
        if required and not public:
            supplied = ""
            auth_header = request.headers.get("authorization", "")
            if auth_header.lower().startswith("bearer "):
                supplied = auth_header[7:].strip()
            supplied = supplied or request.cookies.get("office_token", "")
            if not supplied or not secrets.compare_digest(supplied, required):
                return JSONResponse(
                    {"detail": "برای دسترسی به دفتر، رمز ورود لازم است.", "auth_required": True},
                    status_code=401,
                )
        return await call_next(request)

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

    @app.get("/manifest.webmanifest", include_in_schema=False)
    async def manifest() -> FileResponse:
        return FileResponse(STATIC_DIR / "manifest.webmanifest", media_type="application/manifest+json")

    @app.get("/sw.js", include_in_schema=False)
    async def service_worker() -> FileResponse:
        return FileResponse(
            STATIC_DIR / "sw.js",
            media_type="application/javascript",
            headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"},
        )

    @app.get("/api/auth/me")
    async def auth_me(request: Request) -> dict[str, Any]:
        required = bool(resolved_settings.office_access_token)
        supplied = ""
        auth_header = request.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            supplied = auth_header[7:].strip()
        supplied = supplied or request.cookies.get("office_token", "")
        authenticated = bool(supplied and required and secrets.compare_digest(supplied, required)) if required else True
        return {"required": required, "authenticated": authenticated}

    @app.post("/api/auth/login")
    async def auth_login(payload: LoginRequest, request: Request) -> Response:
        required = resolved_settings.office_access_token
        if not required:
            return JSONResponse({"authenticated": True, "required": False})
        if not secrets.compare_digest(payload.token, required):
            raise HTTPException(status_code=401, detail="رمز ورود نادرست است.")
        response = JSONResponse({"authenticated": True, "required": True})
        response.set_cookie(
            "office_token",
            required,
            httponly=True,
            samesite="lax",
            secure=request.url.scheme == "https",
            max_age=60 * 60 * 24 * 30,
            path="/",
        )
        return response

    @app.post("/api/auth/logout")
    async def auth_logout() -> Response:
        response = JSONResponse({"authenticated": False})
        response.delete_cookie("office_token", path="/")
        return response

    @app.get("/api/health")
    async def health(request: Request) -> dict[str, Any]:
        worker_status = request.app.state.worker.status()
        media_status = request.app.state.media_worker.status()
        runtime = deployment_report(
            resolved_settings,
            request.app.state.store,
            worker_status,
            app_version=APP_VERSION,
            media_status=media_status,
        )
        return {
            "status": "ok",
            "version": APP_VERSION,
            "now": now_iso(),
            "tasks": request.app.state.store.count_tasks(),
            "worker": worker_status,
            "media_worker": media_status,
            "video": request.app.state.video_studio.capabilities(),
            "publishing": request.app.state.publishing.status(),
            "storage": runtime["storage"],
            "platform": runtime["platform"],
            "capabilities": runtime["capabilities"],
            "limitations": runtime["limitations"],
        }

    @app.get("/api/employees")
    async def employees(request: Request) -> dict[str, Any]:
        worker_status = request.app.state.worker.status()
        presence = collect_presence(
            request.app.state.store,
            worker_online=worker_status["online"],
            available_seconds=resolved_settings.employee_available_seconds,
        )
        items = []
        for employee in employees_public():
            merged = dict(employee)
            merged.update(presence.get(employee["id"], {}))
            items.append(merged)
        return {
            "employees": items,
            "tools": tools_public(),
            "worker": worker_status,
            "generated_at": now_iso(),
        }

    @app.get("/api/employees/stream")
    async def employees_stream(request: Request, once: bool = False) -> StreamingResponse:
        async def event_stream() -> AsyncIterator[str]:
            while True:
                if await request.is_disconnected():
                    break
                worker_status = request.app.state.worker.status()
                presence = collect_presence(
                    request.app.state.store,
                    worker_online=worker_status["online"],
                    available_seconds=resolved_settings.employee_available_seconds,
                )
                items = []
                for employee in employees_public():
                    merged = dict(employee)
                    merged.update(presence.get(employee["id"], {}))
                    items.append(merged)
                payload = {
                    "employees": items,
                    "worker": worker_status,
                    "generated_at": now_iso(),
                }
                yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
                if once:
                    break
                await asyncio.sleep(2.0)

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    @app.get("/api/employees/{employee_id}")
    async def employee_detail(employee_id: str, request: Request) -> dict[str, Any]:
        employee = EMPLOYEE_MAP.get(employee_id.strip())
        if not employee:
            raise HTTPException(status_code=404, detail="این کارمند پیدا نشد.")
        worker_status = request.app.state.worker.status()
        presence = collect_presence(
            request.app.state.store,
            worker_online=worker_status["online"],
            available_seconds=resolved_settings.employee_available_seconds,
        )
        profile = dict(employee.public())
        profile.update(presence.get(employee.id, {}))
        profile["memory"] = request.app.state.store.list_employee_memory(employee.id, limit=20)
        profile["conversations"] = request.app.state.store.list_employee_conversations(
            employee.id, limit=10
        )
        return {"employee": profile, "worker": worker_status}

    @app.get("/api/employees/{employee_id}/chat")
    async def employee_chat_history(employee_id: str, request: Request) -> dict[str, Any]:
        employee = EMPLOYEE_MAP.get(employee_id.strip())
        if not employee:
            raise HTTPException(status_code=404, detail="این کارمند پیدا نشد.")
        store = request.app.state.store
        conversation = store.ensure_employee_conversation(
            employee.id, f"گفتگوی مستقیم با {employee.name}"
        )
        return {
            "employee": employee.public(),
            "conversation": conversation,
            "messages": store.list_messages(conversation["id"], limit=200),
        }

    @app.post("/api/employees/{employee_id}/chat")
    async def employee_chat_message(
        employee_id: str, payload: MessageCreate, request: Request
    ) -> dict[str, Any]:
        employee = EMPLOYEE_MAP.get(employee_id.strip())
        if not employee:
            raise HTTPException(status_code=404, detail="این کارمند پیدا نشد.")
        store = request.app.state.store
        conversation = store.ensure_employee_conversation(
            employee.id, f"گفتگوی مستقیم با {employee.name}"
        )
        conversation_id = conversation["id"]

        if payload.mode == "task":
            task = store.create_task(f"[دستور مستقیم به {employee.name}] {payload.content}")
            user_message = store.add_message(
                conversation_id,
                "user",
                payload.content,
                task_id=task["id"],
                agent_id=employee.id,
                meta={"mode": "direct-task", "direct": True},
            )
            reply = store.add_message(
                conversation_id,
                "assistant",
                (
                    f"دستور شما ثبت شد و در صف اجرا قرار گرفت. {employee.name} و تیم دفتر "
                    f"آن را پیگیری می‌کنند. شناسهٔ کار: {task['id']}"
                ),
                task_id=task["id"],
                agent_id=employee.id,
                meta={"mode": "direct-task-ack", "direct": True, "task_id": task["id"]},
            )
            request.app.state.orchestrator.launch(task["id"])
            return {
                "message": user_message,
                "reply": reply,
                "task_id": task["id"],
                "task": task,
                "mode": "task",
            }

        user_message = store.add_message(
            conversation_id,
            "user",
            payload.content,
            agent_id=employee.id,
            meta={"mode": "direct", "direct": True},
        )
        worker_status = request.app.state.worker.status()
        presence = collect_presence(
            request.app.state.store,
            worker_online=worker_status["online"],
            available_seconds=resolved_settings.employee_available_seconds,
        ).get(employee.id, {})
        status_fa = EMPLOYEE_STATUS_FA.get(str(presence.get("status", "")), "نامشخص")
        activity = str(presence.get("activity", "") or "بدون فعالیت فعال")
        task_block = ""
        active_task = presence.get("task") or {}
        if active_task.get("prompt"):
            task_block = f"\nکار در دست اجرا: {active_task['prompt'][:300]}"
        memory_block = ""
        recent_memory = presence.get("recent_memory") or []
        if recent_memory:
            memory_block = "\nآخرین گزارش‌های ثبت‌شدهٔ تو:\n" + "\n".join(
                f"- {str(item.get('content', ''))[:260]}" for item in recent_memory[:4]
            )

        system_prompt = employee.system_prompt(
            "اکنون در گفتگوی مستقیم و خصوصی با رحمت‌الله هستی. "
            "پاسخ را کوتاه و دقیق بده. وضعیت واقعی کارت را از اطلاعات زیر بخوان "
            "و هیچ گزارش، پیشرفت یا موفقیتی از خودت نساز. اگر از تو دستور جدید می‌خواهد، "
            "بگو آن را ثبت می‌کنی و تیم اجرا می‌کند. اگر اطلاعات کافی نیست، صادقانه بگو.\n"
            f"وضعیت فعلی: {status_fa} · {activity}{task_block}{memory_block}"
        )
        messages = await build_chat_messages(
            request.app.state.llm,
            store,
            conversation_id,
            system_prompt,
        )

        started = time.perf_counter()
        try:
            reply = await request.app.state.llm.complete(messages, temperature=0.55, max_tokens=1200)
        except LLMError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        assistant = store.add_message(
            conversation_id,
            "assistant",
            reply.text,
            provider=reply.provider,
            model=reply.model,
            agent_id=employee.id,
            meta={"mode": "direct", "direct": True, "latency_ms": reply.latency_ms},
        )
        return {
            "message": user_message,
            "reply": assistant,
            "provider": reply.provider,
            "model": reply.model,
            "latency_ms": reply.latency_ms,
            "roundtrip_ms": int((time.perf_counter() - started) * 1000),
            "mode": "instant",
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
        worker_status = request.app.state.worker.status()
        media_status = request.app.state.media_worker.status()
        images_status = await request.app.state.images.check()
        images_status["queue"] = request.app.state.image_queue.status()
        runtime = deployment_report(
            resolved_settings,
            request.app.state.store,
            worker_status,
            app_version=APP_VERSION,
            media_status=media_status,
        )
        return {
            "ok": True,
            "version": APP_VERSION,
            "now": now_iso(),
            "llm": llm_status,
            "composio": composio_status,
            "bamyan": bamyan_status,
            "mobile": mobile_status,
            "images": images_status,
            "github": {
                "configured": bool(request.app.state.settings.github_token),
                "owner": request.app.state.settings.github_owner,
                "mode": "api" if request.app.state.settings.github_token else "composio",
            },
            "healing": request.app.state.healer.status(),
            "scheduler": request.app.state.scheduler.status(),
            "worker": worker_status,
            "media_worker": media_status,
            "video": request.app.state.video_studio.capabilities(),
            "publishing": request.app.state.publishing.status(),
            "runtime": runtime,
            "employees": len(EMPLOYEES),
            "tools": len(TOOL_SPECS),
            "tasks": request.app.state.store.count_tasks(),
        }

    @app.get("/api/conversations")
    async def list_conversations(request: Request, q: str = "", limit: int = 40) -> dict[str, Any]:
        conversations = request.app.state.store.list_conversations(q, limit=limit)
        return {
            "conversations": conversations,
            "total": request.app.state.store.count_conversations(),
        }

    @app.post("/api/conversations", status_code=201)
    async def create_conversation(payload: ConversationCreate, request: Request) -> dict[str, Any]:
        conversation = request.app.state.store.create_conversation(payload.title)
        return {"conversation": conversation}

    @app.get("/api/conversations/{conversation_id}")
    async def get_conversation(conversation_id: str, request: Request) -> dict[str, Any]:
        conversation = request.app.state.store.get_conversation(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="این گفتگو پیدا نشد.")
        messages = request.app.state.store.list_messages(conversation_id)
        return {"conversation": conversation, "messages": messages}

    @app.patch("/api/conversations/{conversation_id}")
    async def rename_conversation(
        conversation_id: str, payload: ConversationUpdate, request: Request
    ) -> dict[str, Any]:
        conversation = request.app.state.store.get_conversation(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="این گفتگو پیدا نشد.")
        request.app.state.store.update_conversation(conversation_id, title=payload.title.strip())
        return {"conversation": request.app.state.store.get_conversation(conversation_id)}

    @app.delete("/api/conversations/{conversation_id}")
    async def delete_conversation(conversation_id: str, request: Request) -> dict[str, Any]:
        deleted = request.app.state.store.delete_conversation(conversation_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="این گفتگو پیدا نشد.")
        return {"deleted": True}

    @app.delete("/api/conversations/{conversation_id}/messages/{message_id}")
    async def delete_conversation_message(
        conversation_id: str, message_id: str, request: Request
    ) -> dict[str, Any]:
        message = request.app.state.store.get_message(message_id)
        if not message or message["conversation_id"] != conversation_id:
            raise HTTPException(status_code=404, detail="این پیام پیدا نشد.")
        return {"deleted": request.app.state.store.delete_message(message_id)}

    @app.post("/api/uploads", status_code=201)
    async def upload_attachment(request: Request, file: UploadFile = File(...)) -> dict[str, Any]:
        raw = await file.read()
        if not raw:
            raise HTTPException(status_code=400, detail="فایل خالی است.")
        if len(raw) > 20 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="حجم فایل بیش از ۲۰ مگابایت است.")
        original = Path(file.filename or "attachment").name
        safe = "".join(ch for ch in original if ch.isalnum() or ch in "._- ").strip()
        safe = safe[:100] or "attachment"
        allowed_extensions = {
            ".png", ".jpg", ".jpeg", ".webp", ".gif",
            ".pdf", ".txt", ".md", ".csv", ".json",
            ".doc", ".docx", ".xls", ".xlsx",
        }
        if Path(safe).suffix.lower() not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail="این نوع فایل مجاز نیست. تصویر، PDF، متن، CSV، JSON یا سند آفیس بفرستید.",
            )
        attachment_id = new_id("att_")
        target_dir = request.app.state.settings.workspace_dir / "uploads"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{attachment_id}_{safe}"
        target.write_bytes(raw)
        return {
            "id": attachment_id,
            "name": original,
            "size": len(raw),
            "content_type": file.content_type or "application/octet-stream",
            "url": f"/files/uploads/{target.name}",
        }

    @app.post("/api/conversations/{conversation_id}/messages")
    async def conversation_message(
        conversation_id: str, payload: MessageCreate, request: Request
    ) -> dict[str, Any]:
        store = request.app.state.store
        conversation = store.get_conversation(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="این گفتگو پیدا نشد.")
        attachments = [
            {
                "id": str(item.get("id") or ""),
                "name": str(item.get("name") or "فایل")[:160],
                "url": str(item.get("url") or ""),
                "content_type": str(item.get("content_type") or "")[:120],
                "size": int(item.get("size") or 0),
            }
            for item in payload.attachments
            if isinstance(item, dict) and item.get("url")
        ][:8]

        if payload.mode == "task":
            prompt = payload.content
            if attachments:
                names = "، ".join(item["name"] for item in attachments)
                prompt = f"{prompt}\n\nپیوست‌های همراه: {names}"
            task = store.create_task(prompt)
            user_message = store.add_message(
                conversation_id,
                "user",
                payload.content,
                task_id=task["id"],
                meta={"attachments": attachments, "mode": "task"},
            )
            request.app.state.orchestrator.launch(task["id"])
            return {"message": user_message, "task_id": task["id"], "task": task}

        user_message = store.add_message(
            conversation_id,
            "user",
            payload.content,
            meta={"attachments": attachments, "mode": "instant"},
        )
        messages = await build_chat_messages(
            request.app.state.llm,
            store,
            conversation_id,
            MANAGER.system_prompt(
                "اکنون در یک اپلیکیشن موبایل با رحمت‌الله گفتگو می‌کنی. "
                "اگر کاربر کار بزرگ یا چندمرحله‌ای خواست، در یک جمله بگو آن را به کارمندان می‌سپاری "
                "و از ساختن موفقیت جعلی خودداری کن."
            ),
            extra_system=(
                [f"پیوست‌های این پیام: {'، '.join(item['name'] for item in attachments)}. به آن‌ها اشاره کن."]
                if attachments
                else None
            ),
        )

        started = time.perf_counter()
        try:
            reply = await request.app.state.llm.complete(messages, temperature=0.5, max_tokens=1600)
        except LLMError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        assistant = store.add_message(
            conversation_id,
            "assistant",
            reply.text,
            provider=reply.provider,
            model=reply.model,
            meta={"latency_ms": reply.latency_ms, "attachments": []},
        )
        return {
            "message": user_message,
            "reply": assistant,
            "provider": reply.provider,
            "model": reply.model,
            "latency_ms": reply.latency_ms,
            "roundtrip_ms": int((time.perf_counter() - started) * 1000),
        }

    @app.post("/api/conversations/{conversation_id}/stream")
    async def stream_conversation_message(
        conversation_id: str, payload: MessageCreate, request: Request
    ) -> StreamingResponse:
        store = request.app.state.store
        conversation = store.get_conversation(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="این گفتگو پیدا نشد.")
        if payload.mode == "task":
            raise HTTPException(status_code=400, detail="حالت کار کامل از مسیر عادی پیام استفاده می‌کند.")
        attachments = [
            {
                "id": str(item.get("id") or ""),
                "name": str(item.get("name") or "فایل")[:160],
                "url": str(item.get("url") or ""),
                "content_type": str(item.get("content_type") or "")[:120],
                "size": int(item.get("size") or 0),
            }
            for item in payload.attachments
            if isinstance(item, dict) and item.get("url")
        ][:8]
        user_message = store.add_message(
            conversation_id,
            "user",
            payload.content,
            meta={"attachments": attachments, "mode": "stream"},
        )
        messages = await build_chat_messages(
            request.app.state.llm,
            store,
            conversation_id,
            MANAGER.system_prompt(
                "اکنون در یک اپلیکیشن موبایل با رحمت‌الله گفتگو می‌کنی. "
                "اگر کاربر کار بزرگ یا چندمرحله‌ای خواست، در یک جمله بگو آن را به کارمندان می‌سپاری "
                "و از ساختن موفقیت جعلی خودداری کن."
            ),
            extra_system=(
                [f"پیوست‌های این پیام: {'، '.join(item['name'] for item in attachments)}."]
                if attachments
                else None
            ),
        )

        async def event_stream() -> AsyncIterator[str]:
            def frame(data: dict[str, Any]) -> str:
                return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

            yield frame({"type": "meta", "user_message_id": user_message["id"], "conversation_id": conversation_id})
            partial = ""
            try:
                async for token in request.app.state.llm.stream(messages, temperature=0.5, max_tokens=1600):
                    if await request.is_disconnected():
                        break
                    partial += token
                    yield frame({"type": "delta", "text": token})
            except asyncio.CancelledError:
                if partial.strip():
                    store.add_message(
                        conversation_id,
                        "assistant",
                        partial,
                        meta={"incomplete": True, "streamed": True},
                    )
                raise
            except LLMError as exc:
                if not partial.strip():
                    try:
                        fallback = await request.app.state.llm.complete(
                            messages, temperature=0.5, max_tokens=1600
                        )
                        partial = fallback.text
                        yield frame({"type": "delta", "text": partial})
                    except LLMError:
                        yield frame({"type": "error", "message": str(exc)})
                        return
                else:
                    yield frame({"type": "error", "message": str(exc)})
                    return
            except Exception as exc:  # noqa: BLE001 - stream must report, not crash silently
                logger.exception("Streaming chat failed")
                yield frame({"type": "error", "message": str(exc)[:300]})
                return
            if not partial.strip():
                yield frame({"type": "error", "message": "پاسخ خالی از سرویس هوش مصنوعی دریافت شد."})
                return
            used = getattr(request.app.state.llm, "last_used", None) or ("", "")
            assistant = store.add_message(
                conversation_id,
                "assistant",
                partial,
                provider=used[0],
                model=used[1],
                meta={"streamed": True},
            )
            yield frame(
                {
                    "type": "done",
                    "message": assistant,
                    "provider": used[0],
                    "model": used[1],
                }
            )

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/api/chat/instant")
    async def instant_chat(payload: InstantChat, request: Request) -> dict[str, Any]:
        settings = request.app.state.settings
        llm = request.app.state.llm
        system_prompt = MANAGER.system_prompt(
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

    @app.get("/api/analytics")
    async def analytics(request: Request, days: int = 7) -> dict[str, Any]:
        store = request.app.state.store
        stats = store.stats(days)
        stats["conversations"] = store.count_conversations()
        stats["agents"] = employees_public()
        return stats

    @app.get("/api/calendar")
    async def calendar(request: Request, limit: int = 50) -> dict[str, Any]:
        store = request.app.state.store
        schedules = store.list_schedules()
        tasks = store.list_tasks(limit=limit)
        events = []
        for schedule in schedules:
            events.append(
                {
                    "type": "schedule",
                    "id": schedule["id"],
                    "title": schedule["name"],
                    "at": schedule.get("next_run_at", ""),
                    "enabled": schedule["enabled"],
                    "networks": schedule.get("networks", []),
                }
            )
        for task in tasks:
            events.append(
                {
                    "type": "task",
                    "id": task["id"],
                    "title": task["prompt"][:90],
                    "at": task.get("created_at", ""),
                    "status": task["status"],
                }
            )
        events.sort(key=lambda item: item.get("at", ""), reverse=True)
        return {"events": events[:limit], "schedules": schedules, "tasks": tasks}

    @app.get("/api/projects")
    async def projects(request: Request, limit: int = 30) -> dict[str, Any]:
        store = request.app.state.store
        items = []
        for task in store.list_tasks(limit=limit):
            steps = store.list_steps(task["id"])
            done = sum(1 for step in steps if step["status"] == "completed")
            items.append(
                {
                    "id": task["id"],
                    "title": task["prompt"][:110],
                    "status": task["status"],
                    "created_at": task["created_at"],
                    "summary": task.get("summary", ""),
                    "progress": round(done / len(steps) * 100) if steps else (100 if task["status"] == "completed" else 0),
                    "steps_total": len(steps),
                    "steps_done": done,
                }
            )
        return {"projects": items}

    @app.get("/api/tasks")
    async def list_tasks(request: Request, limit: int = 20) -> dict[str, Any]:
        limit = min(max(limit, 1), 100)
        store = request.app.state.store
        worker_status = request.app.state.worker.status()
        tasks = store.list_tasks(limit=limit)
        for task in tasks:
            task["employees"] = presence_for_task(
                store, task, worker_online=worker_status["online"]
            )
            checkpoint = store.get_checkpoint(task["id"])
            task["checkpoint"] = (
                {
                    "status": checkpoint["status"],
                    "next_step_idx": checkpoint["next_step_idx"],
                    "completed_steps": checkpoint["completed_steps"],
                    "resumed_count": checkpoint["resumed_count"],
                    "heartbeat_at": checkpoint["heartbeat_at"],
                }
                if checkpoint
                else None
            )
        return {"tasks": tasks, "worker": worker_status}

    @app.post("/api/tasks", status_code=202)
    async def create_task(payload: TaskCreate, request: Request) -> dict[str, Any]:
        task = request.app.state.orchestrator.start(payload.prompt)
        return {"task_id": task["id"], "task": task}

    @app.get("/api/tasks/{task_id}")
    async def get_task(task_id: str, request: Request) -> dict[str, Any]:
        store = request.app.state.store
        task = store.get_task(task_id)
        if not task:
            raise HTTPException(status_code=404, detail="این کار پیدا نشد.")
        worker_status = request.app.state.worker.status()
        return {
            "task": task,
            "steps": store.list_steps(task_id),
            "employees": presence_for_task(
                store, task, worker_online=worker_status["online"]
            ),
            "checkpoint": store.get_checkpoint(task_id),
            "worker": worker_status,
        }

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

    @app.post("/api/images/batch", status_code=202)
    async def create_image_batch(
        payload: ImageBatchCreate, request: Request
    ) -> dict[str, Any]:
        try:
            job = request.app.state.image_queue.create_job(
                payload.prompts,
                label=payload.label,
                width=payload.width,
                height=payload.height,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"job_id": job["id"], "job": job}

    @app.get("/api/images/jobs")
    async def list_image_batches(
        request: Request, limit: int = 20, status: str = ""
    ) -> dict[str, Any]:
        limit = min(max(limit, 1), 100)
        jobs = request.app.state.store.list_image_jobs(limit=limit, status=status)
        return {"jobs": jobs, "queue": request.app.state.image_queue.status()}

    @app.get("/api/images/jobs/{job_id}")
    async def get_image_batch(job_id: str, request: Request) -> dict[str, Any]:
        job = request.app.state.store.get_image_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="دستهٔ تصاویر پیدا نشد.")
        return {"job": job}

    @app.post("/api/images/jobs/{job_id}/cancel", status_code=202)
    async def cancel_image_batch(job_id: str, request: Request) -> dict[str, Any]:
        job = request.app.state.image_queue.cancel(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="دستهٔ تصاویر پیدا نشد.")
        return {"job": job}

    @app.get("/api/cinema/status")
    async def cinema_status(request: Request) -> dict[str, Any]:
        return {"status": await request.app.state.bamyan.status(force=True)}

    @app.post("/api/videos", status_code=202)
    async def create_video(payload: VideoCreate, request: Request) -> dict[str, Any]:
        try:
            job = request.app.state.video_studio.create_job(
                prompt=payload.prompt,
                title=payload.title,
                scene_count=payload.scenes,
            )
        except VideoError as exc:
            raise HTTPException(status_code=400, detail=exc.message) from exc
        return {"job_id": job["id"], "job": job}

    @app.get("/api/videos")
    async def list_videos(
        request: Request, limit: int = 20, status: str = ""
    ) -> dict[str, Any]:
        limit = min(max(limit, 1), 100)
        store = request.app.state.store
        return {
            "videos": store.list_video_jobs(limit=limit, status=status),
            "counts": store.video_counts(),
            "media_worker": request.app.state.media_worker.status(),
        }

    @app.get("/api/videos/{video_id}")
    async def get_video(video_id: str, request: Request) -> dict[str, Any]:
        job = request.app.state.store.get_video_job(video_id)
        if not job:
            raise HTTPException(status_code=404, detail="این ویدیو پیدا نشد.")
        return {"video": job}

    @app.post("/api/videos/{video_id}/cancel")
    async def cancel_video(video_id: str, request: Request) -> dict[str, Any]:
        job = request.app.state.media_worker.cancel_video(video_id)
        if not job:
            raise HTTPException(status_code=404, detail="این ویدیو پیدا نشد.")
        return {"video": job}

    @app.get("/api/videos/{video_id}/download")
    async def download_video(video_id: str, request: Request) -> FileResponse:
        job = request.app.state.store.get_video_job(video_id)
        if not job:
            raise HTTPException(status_code=404, detail="این ویدیو پیدا نشد.")
        if job["status"] != "completed" or not job["video_path"]:
            raise HTTPException(
                status_code=409, detail="این ویدیو هنوز کامل نشده است؛ دانلود ممکن نیست."
            )
        path = Path(job["video_path"])
        if not path.exists():
            raise HTTPException(status_code=404, detail="فایل MP4 روی سرور پیدا نشد.")
        return FileResponse(path, media_type="video/mp4", filename=f"{video_id}.mp4")

    @app.post("/api/videos/{video_id}/publish", status_code=202)
    async def publish_video(
        video_id: str, payload: VideoPublishRequest, request: Request
    ) -> dict[str, Any]:
        jobs: list[dict[str, Any]] = []
        try:
            for target in dict.fromkeys(payload.targets):
                jobs.append(
                    request.app.state.publishing.create_job(
                        target=target,
                        video_job_id=video_id,
                        title=payload.title,
                        description=payload.description,
                        privacy=payload.privacy or "",
                        chat_id=payload.chat_id,
                        page_id=payload.page_id,
                        folder_id=payload.folder_id,
                        tags=payload.tags,
                    )
                )
        except PublishError as exc:
            status_code = 409 if exc.code == "video_not_ready" else 400
            raise HTTPException(status_code=status_code, detail=exc.message) from exc
        return {
            "jobs": jobs,
            "queued": len(jobs),
            "note": "کارها در صف پایدار ثبت شدند؛ وضعیت queued به معنی انتشار نیست.",
        }

    @app.post("/api/publish", status_code=202)
    async def create_publish(payload: PublishCreate, request: Request) -> dict[str, Any]:
        try:
            job = request.app.state.publishing.create_job(
                target=payload.target,
                video_job_id=payload.video_job_id,
                source_path=payload.source_path,
                title=payload.title,
                description=payload.description,
                privacy=payload.privacy or "",
                chat_id=payload.chat_id,
                page_id=payload.page_id,
                folder_id=payload.folder_id,
                tags=payload.tags,
            )
        except PublishError as exc:
            status_code = 409 if exc.code == "video_not_ready" else 400
            raise HTTPException(status_code=status_code, detail=exc.message) from exc
        return {"job_id": job["id"], "job": job}

    @app.get("/api/publish")
    async def list_publish(
        request: Request, limit: int = 20, status: str = ""
    ) -> dict[str, Any]:
        limit = min(max(limit, 1), 100)
        store = request.app.state.store
        return {
            "publish_jobs": store.list_publish_jobs(limit=limit, status=status),
            "counts": store.publish_counts(),
            "media_worker": request.app.state.media_worker.status(),
        }

    @app.get("/api/publish/{publish_id}")
    async def get_publish(publish_id: str, request: Request) -> dict[str, Any]:
        job = request.app.state.store.get_publish_job(publish_id)
        if not job:
            raise HTTPException(status_code=404, detail="این کار انتشار پیدا نشد.")
        return {"publish_job": job}

    @app.post("/api/publish/{publish_id}/retry")
    async def retry_publish(publish_id: str, request: Request) -> dict[str, Any]:
        try:
            job = request.app.state.media_worker.retry_publish(publish_id)
        except PublishError as exc:
            raise HTTPException(status_code=409, detail=exc.message) from exc
        if not job:
            raise HTTPException(status_code=404, detail="این کار انتشار پیدا نشد.")
        return {"publish_job": job}

    @app.post("/api/publish/{publish_id}/cancel")
    async def cancel_publish(publish_id: str, request: Request) -> dict[str, Any]:
        try:
            job = request.app.state.media_worker.cancel_publish(publish_id)
        except PublishError as exc:
            raise HTTPException(status_code=409, detail=exc.message) from exc
        if not job:
            raise HTTPException(status_code=404, detail="این کار انتشار پیدا نشد.")
        return {"publish_job": job}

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
