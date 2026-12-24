from __future__ import annotations

import asyncio
import base64
import ipaddress
import json
import logging
import re
import socket
import time
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Callable

import httpx

from .bamyan import (
    BamyanClient,
    BamyanError,
    project_id,
    project_link,
    project_scenes,
    project_status,
)
from .composio_client import ComposioClient, ComposioError
from .config import Settings
from .images import ImageError
from .mobilerun import MobileRunError
from .publishing import PublishError
from .scheduler import ScheduleError
from .utils import decode_bing_url, has_persian, html_to_text, truncate
from .video_studio import VideoError

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0 Safari/537.36"
)
MAX_FETCH_BYTES = 2_500_000


@dataclass(frozen=True)
class ToolSpec:
    id: str
    label: str
    description: str
    fields: dict[str, str]
    agents: tuple[str, ...]
    kind: str = "local"

    def public(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "label": self.label,
            "description": self.description,
            "fields": self.fields,
            "agents": list(self.agents),
            "kind": self.kind,
        }


@dataclass
class ToolOutcome:
    ok: bool
    summary: str
    detail: str = ""
    payload: Any = None
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class ToolContext:
    settings: Settings
    task_id: str
    composio: ComposioClient
    http: httpx.AsyncClient
    bamyan: BamyanClient | None = None
    scheduler: Any = None
    images: Any = None
    mobile: Any = None
    media: Any = None

    @property
    def task_dir(self) -> Path:
        root = (self.settings.workspace_dir / self.task_id).resolve()
        root.mkdir(parents=True, exist_ok=True)
        return root


TOOL_SPECS: dict[str, ToolSpec] = {
    spec.id: spec
    for spec in (
        ToolSpec(
            id="web_search",
            label="جست‌وجوی وب",
            description="جست‌وجوی زنده در وب و برگرداندن عنوان، نشانی و خلاصهٔ نتایج.",
            fields={
                "query": "عبارت جست‌وجو (الزامی)",
                "limit": "تعداد نتیجه بین ۱ تا ۸ (اختیاری)",
            },
            agents=("researcher", "engineer", "writer"),
        ),
        ToolSpec(
            id="web_fetch",
            label="خواندن صفحهٔ وب",
            description="دریافت متن یک صفحهٔ عمومی وب از روی نشانی http یا https.",
            fields={"url": "نشانی کامل صفحه (الزامی)"},
            agents=("researcher",),
        ),
        ToolSpec(
            id="generate_image",
            label="ساخت تصویر",
            description="ساخت تصویر سریع با Cloudflare Workers AI (و در صورت خطا با Pollinations) از روی پرامپت انگلیسی.",
            fields={
                "prompt": "پرامپت دقیق انگلیسی تصویر (الزامی)",
                "size": "اندازه مثل 1024x1024 (اختیاری)",
            },
            agents=("writer",),
            kind="image",
        ),
        ToolSpec(
            id="save_file",
            label="ذخیرهٔ فایل محلی",
            description="ذخیرهٔ متن در پوشهٔ کار همین وظیفه (نسخهٔ محلی امن).",
            fields={
                "path": "نام یا مسیر نسبی فایل (اختیاری)",
                "content": "محتوای کامل فایل (الزامی)",
            },
            agents=("engineer", "writer", "archivist"),
        ),
        ToolSpec(
            id="read_file",
            label="خواندن فایل محلی",
            description="خواندن یک فایل متنی از پوشهٔ کار.",
            fields={"path": "مسیر نسبی فایل (الزامی)"},
            agents=("engineer",),
        ),
        ToolSpec(
            id="list_files",
            label="فهرست فایل‌های محلی",
            description="نمایش فایل‌های ذخیره‌شده در پوشهٔ کار.",
            fields={"path": "زیرپوشهٔ اختیاری"},
            agents=("engineer", "archivist"),
        ),
        ToolSpec(
            id="drive_list",
            label="فهرست/جست‌وجوی گوگل درایو",
            description="جست‌وجو یا فهرست فایل‌های گوگل درایو از طریق Composio.",
            fields={
                "query": "عبارت جست‌وجو یا خالی برای فهرست همه (اختیاری)",
                "limit": "تعداد نتیجه ۱ تا ۲۰ (اختیاری)",
            },
            agents=("archivist",),
            kind="composio",
        ),
        ToolSpec(
            id="drive_create_text",
            label="ساخت فایل متنی در درایو",
            description="ساخت فایل متنی جدید در گوگل درایو از طریق Composio (برای بایگانی متن).",
            fields={
                "name": "نام فایل (الزامی)",
                "content": "محتوای متنی فایل (الزامی)",
                "folder_id": "شناسهٔ پوشهٔ مقصد (اختیاری)",
            },
            agents=("archivist", "social"),
            kind="composio",
        ),
        ToolSpec(
            id="drive_create_folder",
            label="ساخت پوشه در درایو",
            description="ساخت پوشهٔ جدید در گوگل درایو از طریق Composio.",
            fields={
                "name": "نام پوشه (الزامی)",
                "parent_id": "شناسهٔ پوشهٔ والد (اختیاری)",
            },
            agents=("archivist",),
            kind="composio",
        ),
        ToolSpec(
            id="drive_share",
            label="اشتراک‌گذاری فایل درایو",
            description="اشتراک‌گذاری یک فایل گوگل درایو با ایمیل مشخص از طریق Composio.",
            fields={
                "file_id": "شناسهٔ فایل (الزامی)",
                "email": "ایمیل گیرنده (الزامی)",
                "role": "نقش: reader یا writer (اختیاری)",
            },
            agents=("archivist",),
            kind="composio",
        ),
        ToolSpec(
            id="gmail_send",
            label="ارسال ایمیل با جیمیل",
            description="ارسال ایمیل از حساب جیمیل متصل با Composio.",
            fields={
                "to": "ایمیل گیرنده (الزامی)",
                "subject": "موضوع ایمیل (الزامی)",
                "body": "متن ایمیل (الزامی)",
            },
            agents=("researcher",),
            kind="composio",
        ),
        ToolSpec(
            id="gmail_inbox",
            label="خواندن صندوق جیمیل",
            description="جست‌وجو در ایمیل‌های جیمیل متصل با Composio.",
            fields={
                "query": "عبارت جست‌وجوی جیمیل (اختیاری)",
                "limit": "تعداد ایمیل ۱ تا ۲۰ (اختیاری)",
            },
            agents=("researcher",),
            kind="composio",
        ),
        ToolSpec(
            id="telegram_send",
            label="ارسال پیام تلگرام",
            description="ارسال پیام یا لینک به یک چت یا کانال تلگرام با Composio.",
            fields={
                "chat_id": "شناسهٔ عددی چت یا @username (اختیاری؛ پیش‌فرض از تنظیمات)",
                "text": "متن پیام (الزامی)",
            },
            agents=("social",),
            kind="composio",
        ),
        ToolSpec(
            id="facebook_post",
            label="انتشار پست فیسبوک",
            description="انتشار پست متنی/لینک در صفحهٔ فیسبوک با Composio.",
            fields={
                "message": "متن پست (الزامی)",
                "page_id": "شناسهٔ صفحه (اختیاری؛ پیش‌فرض از تنظیمات)",
                "link": "لینک همراه پست (اختیاری)",
            },
            agents=("social",),
            kind="composio",
        ),
        ToolSpec(
            id="youtube_upload",
            label="بارگذاری ویدیو در یوتیوب",
            description="بارگذاری ویدیو در یوتیوب از طریق Composio؛ مسیر فایل باید برای Composio قابل دسترس باشد.",
            fields={
                "video_path": "نشانی یا مسیر فایل ویدیو (الزامی)",
                "title": "عنوان ویدیو (الزامی)",
                "description": "توضیحات (الزامی)",
                "tags": "برچسب‌ها، جدا با ویرگول (اختیاری)",
                "privacy": "public/private/unlisted (اختیاری)",
            },
            agents=("social",),
            kind="composio",
        ),
        ToolSpec(
            id="mobile_browser",
            label="کنترل مرورگر روی گوشی",
            description="اجرای کار مرورگری روی گوشی واقعی با MobileRun: باز کردن سایت، جست‌وجو، خواندن صفحه و ثبت نتیجه.",
            fields={
                "task": "کاری که مرورگر گوشی باید انجام دهد (الزامی)",
                "device_id": "شناسهٔ گوشی (اختیاری؛ پیش‌فرض از تنظیمات)",
            },
            agents=("engineer", "researcher", "social"),
            kind="mobile",
        ),
        ToolSpec(
            id="mobile_facebook",
            label="فیسبوک شخصی روی گوشی",
            description="اجرای کار در اپلیکیشن فیسبوک شخصی روی گوشی با MobileRun: انتشار پست، پاسخ به پیام و مدیریت صفحه.",
            fields={
                "task": "کاری که در فیسبوک شخصی انجام شود (الزامی)",
                "device_id": "شناسهٔ گوشی (اختیاری)",
            },
            agents=("social",),
            kind="mobile",
        ),
        ToolSpec(
            id="mobile_youtube",
            label="یوتیوب روی گوشی",
            description="اجرای کار در اپلیکیشن یوتیوب روی گوشی با MobileRun: جست‌وجو، تماشا، لایک و مدیریت کانال.",
            fields={
                "task": "کاری که در یوتیوب انجام شود (الزامی)",
                "device_id": "شناسهٔ گوشی (اختیاری)",
            },
            agents=("social", "cinema"),
            kind="mobile",
        ),
        ToolSpec(
            id="mobile_devices",
            label="گوشی‌های MobileRun",
            description="فهرست گوشی‌های آماده در حساب MobileRun و وضعیت هر کدام.",
            fields={},
            agents=("engineer", "social"),
            kind="mobile",
        ),
        ToolSpec(
            id="mobile_power_on",
            label="روشن کردن گوشی ابری",
            description="بررسی وضعیت گوشی MobileRun و در صورت خاموش یا متوقف بودن، روشن کردن آن و انتظار تا آماده شدن کامل.",
            fields={
                "device_id": "شناسهٔ گوشی (اختیاری؛ پیش‌فرض از تنظیمات)",
            },
            agents=("engineer", "social", "researcher", "cinema"),
            kind="mobile",
        ),
        ToolSpec(
            id="mobile_power_off",
            label="خاموش کردن گوشی ابری",
            description="خاموش کردن فوری گوشی ابری MobileRun برای جلوگیری از مصرف اعتبار دقیقه‌ای.",
            fields={
                "device_id": "شناسهٔ گوشی (اختیاری؛ پیش‌فرض از تنظیمات)",
            },
            agents=("engineer", "social", "researcher", "cinema"),
            kind="mobile",
        ),
        ToolSpec(
            id="cinema_status",
            label="وضعیت استودیوی بامیان",
            description="بررسی در دسترس بودن استودیوی بامیان سینما و شمار پروژه‌ها و صف تولید.",
            fields={},
            agents=("cinema",),
            kind="bamyan",
        ),
        ToolSpec(
            id="cinema_create_series",
            label="ساخت سریال ویدیویی",
            description="ساخت چند قسمت ویدیوی ادامه‌دار در استودیوی بامیان به‌صورت پشت سر هم.",
            fields={
                "prompt": "داستان و توضیح سریال (الزامی، حداقل ۱۰ نویسه)",
                "episodes": "تعداد قسمت ۱ تا ۴ (اختیاری، پیش‌فرض ۲)",
                "target_seconds": "طول هر قسمت به ثانیه ۱۵ تا ۳۰۰ (اختیاری)",
                "style": "سبک بصری (اختیاری)",
                "language": "زبان گفتار مثل fa یا en (اختیاری)",
                "aspect": "نسبت تصویر مثل 16:9 یا 9:16 (اختیاری)",
            },
            agents=("cinema",),
            kind="bamyan",
        ),
        ToolSpec(
            id="cinema_project_status",
            label="وضعیت پروژهٔ بامیان",
            description="خواندن وضعیت یک پروژهٔ ویدیویی و در صورت نیاز انتظار برای آماده شدن آن.",
            fields={
                "project_id": "شناسهٔ پروژهٔ بامیان (الزامی)",
                "wait_seconds": "حداکثر زمان انتظار ۰ تا ۱۵۰ ثانیه (اختیاری)",
            },
            agents=("cinema",),
            kind="bamyan",
        ),
        ToolSpec(
            id="cinema_publish",
            label="انتشار ویدیوی بامیان",
            description="انتشار پروژهٔ آمادهٔ بامیان در YouTube، گوگل درایو یا تلگرام از طریق خود استودیو.",
            fields={
                "project_id": "شناسهٔ پروژهٔ بامیان (الزامی)",
                "target": "youtube یا gdrive یا telegram (الزامی)",
                "title": "عنوان انتشار (اختیاری)",
                "description": "توضیحات (اختیاری)",
                "privacy": "public/private/unlisted (اختیاری)",
                "chat_id": "چت تلگرام (اختیاری)",
                "folder_id": "پوشهٔ درایو (اختیاری)",
                "tags": "برچسب‌ها (اختیاری)",
            },
            agents=("cinema", "social"),
            kind="bamyan",
        ),
        ToolSpec(
            id="video_compose",
            label="ساخت ویدیوی ابری",
            description=(
                "ساخت ویدیو در سرور با ترکیب FFmpeg + Edge-TTS + تصاویر صحنهٔ تولیدشده. "
                "کار در پس‌زمینه ادامه می‌یابد و خروجی MP4 در فضای پایدار ذخیره می‌شود."
            ),
            fields={
                "prompt": "موضوع و توضیح ویدیو (الزامی، حداقل ۱۰ نویسه)",
                "title": "عنوان ویدیو (اختیاری)",
                "scenes": "تعداد صحنه ۱ تا ۶ (اختیاری)",
            },
            agents=("cinema", "social"),
            kind="video",
        ),
        ToolSpec(
            id="video_status",
            label="وضعیت ویدیوی ابری",
            description="خواندن وضعیت یک ویدیوی در حال ساخت یا آماده، همراه با مرحله و خطاهای واقعی.",
            fields={"job_id": "شناسهٔ ویدیو (الزامی)"},
            agents=("cinema", "social"),
            kind="video",
        ),
        ToolSpec(
            id="publish_video",
            label="صف انتشار ویدیو",
            description=(
                "افزودن ویدیوی آماده به صف انتشار یوتیوب، فیسبوک، تلگرام یا گوگل درایو. "
                "پیش از اجرا اتصال واقعی Composio بررسی می‌شود."
            ),
            fields={
                "video_job_id": "شناسهٔ ویدیوی completed (الزامی)",
                "target": "youtube یا facebook یا telegram یا googledrive (الزامی)",
                "title": "عنوان انتشار (اختیاری)",
                "description": "توضیحات (اختیاری)",
                "privacy": "public/private/unlisted (اختیاری)",
                "chat_id": "چت تلگرام (اختیاری)",
                "page_id": "شناسهٔ صفحهٔ فیسبوک (اختیاری)",
                "folder_id": "پوشهٔ درایو (اختیاری)",
            },
            agents=("cinema", "social"),
            kind="publish",
        ),
        ToolSpec(
            id="github_publish_project",
            label="انتشار پروژه در گیت‌هاب",
            description="ساخت مخزن گیت‌هاب و آپلود همهٔ فایل‌های پروژهٔ محلی با Composio (یا GitHub API).",
            fields={
                "repo": "نام مخزن (الزامی)",
                "description": "توضیح مخزن (اختیاری)",
                "private": "خصوصی باشد؟ true/false (اختیاری)",
                "folder": "پوشهٔ پروژه داخل فضای کار (اختیاری)",
                "commit_message": "پیام کامیت (اختیاری)",
            },
            agents=("engineer",),
            kind="github",
        ),
        ToolSpec(
            id="github_list_repos",
            label="فهرست مخزن‌های گیت‌هاب",
            description="نمایش مخزن‌های حساب گیت‌هاب متصل.",
            fields={"limit": "تعداد مخزن ۱ تا ۳۰ (اختیاری)"},
            agents=("engineer",),
            kind="github",
        ),
        ToolSpec(
            id="schedule_job",
            label="ساخت زمان‌بندی خودکار",
            description="ثبت یک کار زمان‌بندی‌شدهٔ روزانه/هفتگی که در ساعت مشخص اجرا می‌شود.",
            fields={
                "name": "نام زمان‌بندی (الزامی)",
                "prompt": "دستور کامل اجرا (الزامی)",
                "time": "ساعت به شکل HH:MM به وقت تهران (الزامی)",
                "days": "روزهای هفته ۱ تا ۷؛ خالی یعنی هر روز (اختیاری)",
                "enabled": "فعال باشد؟ true/false (اختیاری)",
            },
            agents=("manager", "social"),
        ),
        ToolSpec(
            id="list_schedules",
            label="فهرست زمان‌بندی‌ها",
            description="نمایش زمان‌بندی‌های ثبت‌شده و اجرای بعدی آن‌ها.",
            fields={},
            agents=("manager", "social"),
        ),
    )
}


def catalog_for(agent_id: str) -> list[dict[str, Any]]:
    return [
        spec.public()
        for spec in TOOL_SPECS.values()
        if agent_id in spec.agents
    ]


async def run_tool(tool_id: str, raw_args: dict[str, Any] | None, ctx: ToolContext) -> ToolOutcome:
    spec = TOOL_SPECS.get(tool_id)
    handler = _HANDLERS.get(tool_id)
    if spec is None or handler is None:
        return ToolOutcome(False, f"ابزار «{tool_id}» شناخته نشد.")
    args = raw_args if isinstance(raw_args, dict) else {}
    try:
        return await handler(args, ctx)
    except ComposioError as exc:
        detail = exc.message
        if exc.hint:
            detail += f"\n\nراهنما: {exc.hint}"
        return ToolOutcome(
            False,
            exc.message,
            detail=detail,
            meta={"code": exc.code, "hint": exc.hint},
        )
    except BamyanError as exc:
        return ToolOutcome(
            False,
            exc.message,
            detail=exc.message,
            meta={"code": "bamyan", "hint": "وضعیت استودیو و تنظیمات BAMYAN_API_URL را بررسی کنید."},
        )
    except GitHubError as exc:
        detail = exc.message + (f"\n\nراهنما: {exc.hint}" if exc.hint else "")
        return ToolOutcome(
            False,
            exc.message,
            detail=detail,
            meta={"code": "github", "hint": exc.hint},
        )
    except ScheduleError as exc:
        return ToolOutcome(False, str(exc), detail=str(exc), meta={"code": "schedule"})
    except (httpx.HTTPError, OSError, ValueError) as exc:
        logger.warning("Tool %s failed: %s", tool_id, exc)
        return ToolOutcome(
            False,
            f"ابزار «{spec.label}» با خطای فنی متوقف شد: {str(exc)[:180]}",
            detail=str(exc)[:800],
        )
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("Unexpected tool failure: %s", tool_id)
        return ToolOutcome(
            False,
            f"خطای پیش‌بینی‌نشده در ابزار «{spec.label}»: {str(exc)[:180]}",
            detail=str(exc)[:800],
        )


# ------------------------------- web tools -------------------------------


async def _web_search(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    query = str(args.get("query") or "").strip()
    if not query:
        return ToolOutcome(False, "عبارت جست‌وجو خالی است.")
    try:
        limit = int(args.get("limit") or 5)
    except (TypeError, ValueError):
        limit = 5
    limit = min(max(limit, 1), 8)

    results: list[dict[str, str]] = []
    sources: list[str] = []
    try:
        results = await _bing_search(ctx.http, query, limit)
        if results:
            sources.append("Bing")
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Bing search failed: %s", exc)

    if len(results) < max(2, limit // 2):
        try:
            extra = await _duckduckgo_instant(ctx.http, query)
            if extra:
                results = _dedupe(results + extra)[:limit]
                sources.append("DuckDuckGo")
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("DDG search failed: %s", exc)

    if not results:
        try:
            results = await _wikipedia_search(ctx.http, query, limit)
            if results:
                sources.append("Wikipedia")
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("Wikipedia search failed: %s", exc)

    if not results:
        return ToolOutcome(
            False,
            f"برای «{query}» نتیجه‌ای از منابع وب به دست نیامد.",
            detail="جست‌وجو تلاش شد اما Bing، DuckDuckGo و ویکی‌پدیا نتیجه‌ای برنگرداندند.",
        )

    lines = [f"نتایج جست‌وجو برای «{query}» (منبع: {', '.join(sources) or 'وب'}):"]
    for idx, item in enumerate(results, start=1):
        lines.append(f"{idx}. {item['title']}\n   {item['url']}\n   {item['snippet']}")
    detail = "\n".join(lines)
    return ToolOutcome(
        True,
        f"{len(results)} نتیجه برای «{query}» از {', '.join(sources) or 'وب'} پیدا شد.",
        detail=truncate(detail, 7000),
        payload=results,
        meta={"query": query, "sources": sources},
    )


def parse_bing_results(html: str, limit: int = 5) -> list[dict[str, str]]:
    blocks = re.findall(r'<li class="b_algo".*?</li>', html or "", flags=re.S)
    results: list[dict[str, str]] = []
    for block in blocks:
        title_match = re.search(r"<h2[^>]*>\s*<a[^>]*href=\"([^\"]+)\"[^>]*>(.*?)</a>", block, re.S)
        if not title_match:
            continue
        url = decode_bing_url(title_match.group(1))
        title = html_to_text(title_match.group(2))
        snippet_match = re.search(r"<p[^>]*>(.*?)</p>", block, re.S)
        snippet = html_to_text(snippet_match.group(1)) if snippet_match else ""
        if not title or not url.startswith("http"):
            continue
        results.append({"title": title, "url": url, "snippet": truncate(snippet, 320)})
        if len(results) >= limit:
            break
    return results


async def _bing_search(client: httpx.AsyncClient, query: str, limit: int) -> list[dict[str, str]]:
    params = {
        "q": query,
        "count": str(limit),
        "setlang": "fa" if has_persian(query) else "en",
    }
    if has_persian(query):
        params["cc"] = "ir"
    response = await client.get(
        "https://www.bing.com/search",
        params=params,
        headers={"User-Agent": USER_AGENT, "Accept-Language": "fa,en;q=0.8"},
        timeout=30.0,
    )
    response.raise_for_status()
    return parse_bing_results(response.text, limit)


async def _duckduckgo_instant(
    client: httpx.AsyncClient, query: str
) -> list[dict[str, str]]:
    response = await client.get(
        "https://api.duckduckgo.com/",
        params={
            "q": query,
            "format": "json",
            "no_html": "1",
            "skip_disambig": "1",
        },
        headers={"User-Agent": USER_AGENT},
        timeout=20.0,
    )
    response.raise_for_status()
    data = response.json()
    results: list[dict[str, str]] = []
    if data.get("AbstractText"):
        results.append(
            {
                "title": data.get("Heading") or query,
                "url": data.get("AbstractURL") or "https://duckduckgo.com/",
                "snippet": truncate(data["AbstractText"], 320),
            }
        )
    for topic in (data.get("RelatedTopics") or [])[:3]:
        if isinstance(topic, dict) and topic.get("Text") and topic.get("FirstURL"):
            results.append(
                {
                    "title": topic["Text"].split(" - ")[0][:90],
                    "url": topic["FirstURL"],
                    "snippet": truncate(topic["Text"], 320),
                }
            )
    return results


async def _wikipedia_search(
    client: httpx.AsyncClient, query: str, limit: int
) -> list[dict[str, str]]:
    lang = "fa" if has_persian(query) else "en"
    response = await client.get(
        f"https://{lang}.wikipedia.org/w/api.php",
        params={
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srlimit": str(limit),
            "format": "json",
            "utf8": "1",
        },
        headers={"User-Agent": USER_AGENT},
        timeout=25.0,
    )
    response.raise_for_status()
    data = response.json()
    results = []
    for item in (data.get("query", {}).get("search") or [])[:limit]:
        title = item.get("title") or ""
        if not title:
            continue
        results.append(
            {
                "title": title,
                "url": f"https://{lang}.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}",
                "snippet": truncate(html_to_text(item.get("snippet", "")), 320),
            }
        )
    return results


def _dedupe(results: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[str] = set()
    output: list[dict[str, str]] = []
    for item in results:
        key = item.get("url", "").rstrip("/")
        if not key or key in seen:
            continue
        seen.add(key)
        output.append(item)
    return output


async def _web_fetch(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    url = str(args.get("url") or "").strip()
    if not url:
        return ToolOutcome(False, "نشانی صفحه خالی است.")
    await _assert_public_url(url)
    response = await _safe_get(ctx.http, url)
    if response.status_code >= 400:
        return ToolOutcome(
            False, f"صفحه با کد {response.status_code} پاسخ داد.", detail=url
        )
    content_type = response.headers.get("content-type", "")
    if content_type and not any(
        marker in content_type for marker in ("text/", "html", "json", "xml")
    ):
        return ToolOutcome(
            False, f"نوع محتوای این نشانی قابل خواندن نیست ({content_type[:40]}).", detail=url
        )
    raw = response.text[:MAX_FETCH_BYTES]
    title_match = re.search(r"(?is)<title[^>]*>(.*?)</title>", raw)
    title = html_to_text(title_match.group(1)) if title_match else url
    text = html_to_text(raw)
    if len(text) < 40:
        return ToolOutcome(False, "متن قابل استفاده‌ای در صفحه پیدا نشد.", detail=url)
    detail = f"عنوان: {title}\nنشانی: {url}\n\n{truncate(text, 7000)}"
    return ToolOutcome(
        True,
        f"صفحهٔ «{truncate(title, 80)}» خوانده شد ({len(text)} نویسه).",
        detail=detail,
        payload={"title": title, "url": url, "text": truncate(text, 12000)},
    )


async def _assert_public_url(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("فقط نشانی‌های http و https مجاز هستند.")
    if not parsed.hostname:
        raise ValueError("نشانی بدون دامنه معتبر نیست.")
    host = parsed.hostname.strip("[]").lower()
    if host in {"localhost", "metadata", "metadata.google.internal"} or host.endswith(".local"):
        raise ValueError("دسترسی به نشانی‌های داخلی مجاز نیست.")

    try:
        literal = ipaddress.ip_address(host)
        addresses = [literal]
    except ValueError:
        default_port = 443 if parsed.scheme == "https" else 80
        infos = await asyncio.to_thread(
            socket.getaddrinfo, host, parsed.port or default_port, 0, socket.SOCK_STREAM
        )
        addresses = []
        for info in infos:
            try:
                addresses.append(ipaddress.ip_address(info[4][0]))
            except ValueError:
                continue

    for address in addresses:
        if (
            address.is_private
            or address.is_loopback
            or address.is_link_local
            or address.is_multicast
            or address.is_reserved
            or address.is_unspecified
        ):
            raise ValueError("دسترسی به نشانی‌های خصوصی یا محلی مجاز نیست.")


async def _safe_get(client: httpx.AsyncClient, url: str) -> httpx.Response:
    current = url
    for _ in range(4):
        await _assert_public_url(current)
        response = await client.get(
            current,
            headers={"User-Agent": USER_AGENT, "Accept-Language": "fa,en;q=0.8"},
            follow_redirects=False,
            timeout=35.0,
        )
        if response.status_code in {301, 302, 303, 307, 308} and response.headers.get("location"):
            current = urllib.parse.urljoin(current, response.headers["location"])
            continue
        return response
    raise ValueError("تعداد بازهدایت‌های صفحه بیش از حد مجاز است.")


# ----------------------------- local files -----------------------------


def _resolve_workspace_path(ctx: ToolContext, raw_path: str) -> Path:
    base = ctx.task_dir
    cleaned = (raw_path or "").replace("\\", "/").lstrip("/").strip()
    if not cleaned:
        cleaned = f"note-{int(time.time())}.md"
    candidate = (base / cleaned).resolve()
    if candidate != base and base not in candidate.parents:
        raise ValueError("مسیر فایل باید داخل پوشهٔ کار باشد.")
    return candidate


async def _save_file(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    content = str(args.get("content") or "")
    if not content.strip():
        return ToolOutcome(False, "محتوای فایل خالی است؛ چیزی ذخیره نشد.")
    raw_path = str(args.get("path") or "").strip()
    if not raw_path:
        raw_path = f"note-{time.strftime('%Y%m%d-%H%M%S')}.md"
    if not Path(raw_path).suffix:
        raw_path += ".md"
    target = _resolve_workspace_path(ctx, raw_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    relative = target.relative_to(ctx.task_dir).as_posix()
    url = f"/files/{ctx.task_id}/{relative}"
    return ToolOutcome(
        True,
        f"فایل «{relative}» ذخیره شد ({len(content.encode('utf-8'))} بایت).",
        detail=f"فایل محلی: {relative}\nپیوند: {url}\n\n{truncate(content, 2500)}",
        payload={"path": relative, "url": url, "bytes": target.stat().st_size},
    )


async def _list_files(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    base = ctx.task_dir
    raw_path = str(args.get("path") or "").strip()
    target = _resolve_workspace_path(ctx, raw_path) if raw_path else base
    if not target.exists():
        return ToolOutcome(False, "این مسیر در پوشهٔ کار وجود ندارد.", detail=str(target))
    if target.is_file():
        files = [target]
    else:
        files = sorted(path for path in target.rglob("*") if path.is_file())[:100]
    if not files:
        return ToolOutcome(True, "پوشهٔ کار هنوز فایلی ندارد.", detail="فهرست خالی است.")
    lines = []
    for path in files:
        relative = path.relative_to(base).as_posix()
        lines.append(f"- {relative} ({path.stat().st_size} بایت) — /files/{ctx.task_id}/{relative}")
    return ToolOutcome(
        True,
        f"{len(files)} فایل در پوشهٔ کار هست.",
        detail="\n".join(lines),
        payload=[line.split(" (")[0][2:] for line in lines],
    )


async def _read_file(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    raw_path = str(args.get("path") or "").strip()
    if not raw_path:
        return ToolOutcome(False, "مسیر فایل مشخص نشده است.")
    target = _resolve_workspace_path(ctx, raw_path)
    if not target.exists() or not target.is_file():
        return ToolOutcome(False, f"فایل «{raw_path}» پیدا نشد.")
    content = target.read_text(encoding="utf-8", errors="replace")
    return ToolOutcome(
        True,
        f"فایل «{raw_path}» خوانده شد ({len(content)} نویسه).",
        detail=truncate(content, 6000),
        payload={"path": raw_path, "content": truncate(content, 12000)},
    )


# ------------------------------- image -------------------------------


async def _generate_image(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    prompt = str(args.get("prompt") or "").strip()
    if not prompt:
        return ToolOutcome(False, "پرامپت تصویر خالی است.")
    size = str(args.get("size") or "1024x1024").lower()
    match = re.fullmatch(r"(\d{3,4})x(\d{3,4})", size)
    width, height = (int(match.group(1)), int(match.group(2))) if match else (1024, 1024)
    width = min(max(width, 256), 1536)
    height = min(max(height, 256), 1536)

    if ctx.images is None:
        return ToolOutcome(False, "سرویس تصویر تنظیم نشده است.")
    try:
        result = await ctx.images.generate(prompt, width=width, height=height)
    except ImageError as exc:
        return ToolOutcome(
            False,
            exc.message,
            detail=exc.hint,
            meta={"code": "image", "hint": exc.hint},
        )
    except httpx.HTTPError as exc:
        return ToolOutcome(False, f"سرویس تصویر پاسخ نداد: {exc}")

    suffix = ".png" if "png" in result.content_type else ".jpg"
    name = f"image-{time.strftime('%H%M%S')}-{int(time.time() * 1000) % 1000}{suffix}"
    target = _resolve_workspace_path(ctx, name)
    target.write_bytes(result.content)
    relative = target.relative_to(ctx.task_dir).as_posix()
    public_url = f"/files/{ctx.task_id}/{relative}"
    provider_label = "Cloudflare Workers AI" if result.provider == "cloudflare" else "Pollinations"
    return ToolOutcome(
        True,
        f"تصویر با {provider_label} ساخته و ذخیره شد ({len(result.content) // 1024} کیلوبایت).",
        detail=f"پرامپت: {prompt}\nمدل: {result.model}\nفایل: {relative}\n\n![تصویر ساخته‌شده]({public_url})",
        payload={
            "path": relative,
            "url": public_url,
            "prompt": prompt,
            "provider": result.provider,
            "model": result.model,
        },
        meta={"image_url": public_url, "provider": result.provider, "model": result.model},
    )


# ------------------------------ composio ------------------------------


async def _composio_tool(
    ctx: ToolContext,
    *,
    toolkit: str,
    slug: str,
    arguments: dict[str, Any],
    success_summary: str,
) -> ToolOutcome:
    try:
        data = await ctx.composio.execute(toolkit, slug, arguments)
    except ComposioError as exc:
        detail = exc.message
        if exc.hint:
            detail += f"\n\nراهنما: {exc.hint}"
        return ToolOutcome(
            False,
            exc.message,
            detail=detail,
            meta={"code": exc.code, "hint": exc.hint},
        )
    pretty = json.dumps(data, ensure_ascii=False, indent=2, default=str)
    return ToolOutcome(
        True,
        success_summary,
        detail=truncate(f"پاسخ Composio ({slug}):\n{pretty}", 6000),
        payload=data,
        meta={"toolkit": toolkit, "slug": slug},
    )


def _deep_find(data: Any, keys: set[str]) -> Any:
    if isinstance(data, dict):
        for key in keys:
            if key in data and data[key] not in (None, "", []):
                return data[key]
        for value in data.values():
            found = _deep_find(value, keys)
            if found not in (None, "", []):
                return found
    elif isinstance(data, list):
        for item in data:
            found = _deep_find(item, keys)
            if found not in (None, "", []):
                return found
    return None


async def _drive_list(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    query = str(args.get("query") or "").strip()
    try:
        limit = int(args.get("limit") or 10)
    except (TypeError, ValueError):
        limit = 10
    limit = min(max(limit, 1), 20)
    composio_args: dict[str, Any] = {"pageSize": limit, "fields": "files(id,name,mimeType,webViewLink,size,modifiedTime)"}
    if query:
        escaped = query.replace("'", "\\'")
        composio_args["q"] = f"name contains '{escaped}'"
    outcome = await _composio_tool(
        ctx,
        toolkit="googledrive",
        slug="GOOGLEDRIVE_LIST_FILES",
        arguments=composio_args,
        success_summary="فهرست فایل‌های گوگل درایو دریافت شد.",
    )
    if outcome.ok:
        files = _deep_find(outcome.payload, {"files"})
        if isinstance(files, list):
            outcome.summary = f"{len(files)} فایل در گوگل درایو پیدا شد."
    return outcome


async def _drive_create_text(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    name = str(args.get("name") or args.get("file_name") or "").strip()
    content = str(args.get("content") or args.get("text_content") or "")
    if not name or not content.strip():
        return ToolOutcome(False, "نام و محتوای فایل برای ساخت در درایو لازم است.")
    composio_args: dict[str, Any] = {
        "file_name": name,
        "text_content": content,
        "mime_type": "text/plain",
    }
    folder_id = str(
        args.get("folder_id") or ctx.settings.drive_archive_folder_id or ""
    ).strip()
    if folder_id:
        composio_args["parent_id"] = folder_id
    outcome = await _composio_tool(
        ctx,
        toolkit="googledrive",
        slug="GOOGLEDRIVE_CREATE_FILE_FROM_TEXT",
        arguments=composio_args,
        success_summary=f"فایل «{name}» در گوگل درایو ساخته شد.",
    )
    if outcome.ok:
        link = _deep_find(outcome.payload, {"webViewLink", "webContentLink"})
        if link:
            outcome.summary += f" پیوند: {link}"
            outcome.detail += f"\n\nپیوند فایل: {link}"
    return outcome


async def _drive_create_folder(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    name = str(args.get("name") or args.get("folder_name") or "").strip()
    if not name:
        return ToolOutcome(False, "نام پوشه لازم است.")
    composio_args: dict[str, Any] = {"folder_name": name}
    parent_id = str(args.get("parent_id") or "").strip()
    if parent_id:
        composio_args["parent_id"] = parent_id
    return await _composio_tool(
        ctx,
        toolkit="googledrive",
        slug="GOOGLEDRIVE_CREATE_FOLDER",
        arguments=composio_args,
        success_summary=f"پوشهٔ «{name}» در گوگل درایو ساخته شد.",
    )


async def _drive_share(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    file_id = str(args.get("file_id") or "").strip()
    email = str(args.get("email") or "").strip()
    if not file_id or not email:
        return ToolOutcome(False, "شناسهٔ فایل و ایمیل گیرنده برای اشتراک‌گذاری لازم است.")
    role = str(args.get("role") or "reader").strip()
    if role not in {"reader", "writer", "commenter"}:
        role = "reader"
    return await _composio_tool(
        ctx,
        toolkit="googledrive",
        slug="GOOGLEDRIVE_ADD_FILE_SHARING_PREFERENCE",
        arguments={
            "file_id": file_id,
            "role": role,
            "type": "user",
            "email_address": email,
        },
        success_summary=f"دسترسی {role} فایل برای {email} تنظیم شد.",
    )


async def _gmail_send(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    to = str(args.get("to") or args.get("recipient_email") or "").strip()
    subject = str(args.get("subject") or "").strip()
    body = str(args.get("body") or args.get("content") or "")
    if not to or not body.strip():
        return ToolOutcome(False, "گیرنده و متن ایمیل لازم است.")
    return await _composio_tool(
        ctx,
        toolkit="gmail",
        slug="GMAIL_SEND_EMAIL",
        arguments={
            "recipient_email": to,
            "subject": subject or "پیام از دفتر کار هوشمند رحمت‌الله",
            "body": body,
            "is_html": False,
        },
        success_summary=f"ایمیل به {to} ارسال شد.",
    )


async def _gmail_inbox(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    query = str(args.get("query") or "").strip()
    try:
        limit = int(args.get("limit") or 10)
    except (TypeError, ValueError):
        limit = 10
    limit = min(max(limit, 1), 20)
    composio_args: dict[str, Any] = {
        "max_results": limit,
        "verbose": False,
        "include_payload": False,
    }
    if query:
        composio_args["query"] = query
    return await _composio_tool(
        ctx,
        toolkit="gmail",
        slug="GMAIL_FETCH_EMAILS",
        arguments=composio_args,
        success_summary="صندوق ورودی جیمیل بررسی شد.",
    )


async def _telegram_send(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    chat_id = args.get("chat_id") or ctx.settings.telegram_chat_id
    text = str(args.get("text") or "")
    if chat_id in (None, "") or not text.strip():
        return ToolOutcome(
            False,
            "شناسهٔ چت تلگرام مشخص نیست و متن پیام هم لازم است.",
            detail="TELEGRAM_CHAT_ID را در .env بگذارید یا chat_id را در دستور بیاورید.",
        )
    try:
        chat_value: int | str = int(str(chat_id))
    except (TypeError, ValueError):
        chat_value = str(chat_id)
    return await _composio_tool(
        ctx,
        toolkit="telegram",
        slug="TELEGRAM_SEND_MESSAGE",
        arguments={"chat_id": chat_value, "text": text},
        success_summary=f"پیام تلگرام به {chat_id} ارسال شد.",
    )


# ------------------------------ github ------------------------------

GITHUB_API = "https://api.github.com"
IGNORED_PARTS = {
    ".git",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    ".pytest_cache",
    "data",
    ".mypy_cache",
}
SECRET_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".db", ".sqlite3"}
MAX_UPLOAD_FILES = 20
MAX_UPLOAD_BYTES = 300_000


class GitHubError(RuntimeError):
    def __init__(self, message: str, *, hint: str = "", status: int | None = None):
        super().__init__(message)
        self.message = message
        self.hint = hint
        self.status = status


def _collect_project_files(
    ctx: ToolContext, folder: str
) -> tuple[list[tuple[str, str]], list[str]]:
    base = ctx.task_dir
    target = _resolve_workspace_path(ctx, folder) if folder else base
    if not target.exists() or not target.is_dir():
        raise GitHubError(f"پوشهٔ «{folder}» در فضای کار پیدا نشد.")
    files: list[tuple[str, str]] = []
    skipped: list[str] = []
    for path in sorted(target.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(target).as_posix()
        parts = set(relative.split("/"))
        lowered = path.name.lower()
        if parts & IGNORED_PARTS:
            continue
        if lowered.startswith(".env") and lowered != ".env.example":
            skipped.append(f"{relative} (فایل محیطی حساس)")
            continue
        if path.suffix.lower() in SECRET_SUFFIXES or "secret" in lowered or "credential" in lowered:
            skipped.append(f"{relative} (احتمال دادهٔ حساس)")
            continue
        if path.stat().st_size > MAX_UPLOAD_BYTES:
            skipped.append(f"{relative} (بزرگ‌تر از ۳۰۰ کیلوبایت)")
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            skipped.append(f"{relative} (فایل دودویی)")
            continue
        files.append((relative, content))
        if len(files) >= MAX_UPLOAD_FILES:
            skipped.append(f"بقیهٔ فایل‌ها (سقف {MAX_UPLOAD_FILES} فایل)")
            break
    return files, skipped


async def _github_api_call(
    ctx: ToolContext,
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
) -> Any:
    token = ctx.settings.github_token
    if not token:
        raise GitHubError(
            "توکن GitHub در دسترس نیست.",
            hint="برای مسیر جایگزین، GITHUB_TOKEN را در Secrets بگذارید یا حساب GitHub را در Composio وصل کنید.",
        )
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": USER_AGENT,
    }
    response = await ctx.http.request(
        method,
        f"{GITHUB_API}{path}",
        json=payload,
        headers=headers,
        timeout=60.0,
    )
    data: Any = None
    try:
        data = response.json()
    except ValueError:
        data = None
    if response.status_code >= 400:
        message = str(data.get("message") or "") if isinstance(data, dict) else ""
        if response.status_code in {401, 403}:
            hint = (
                "توکن GITHUB_TOKEN باید دسترسی repo داشته باشد؛ برای ساخت مخزن، "
                "اجازهٔ ایجاد مخزن لازم است. همچنین می‌توانید حساب GitHub را در Composio وصل کنید."
            )
        elif response.status_code == 404:
            hint = "نام مالک/مخزن یا دسترسی توکن را بررسی کنید."
        else:
            hint = ""
        raise GitHubError(
            f"GitHub با کد {response.status_code} پاسخ داد: {message[:220]}",
            hint=hint,
            status=response.status_code,
        )
    return data if data is not None else {}


async def _github_owner(ctx: ToolContext) -> str:
    if ctx.settings.github_owner:
        return ctx.settings.github_owner
    data = await _github_api_call(ctx, "GET", "/user")
    login = str(data.get("login") or "") if isinstance(data, dict) else ""
    if not login:
        raise GitHubError(
            "نام کاربری گیت‌هاب مشخص نشد.",
            hint="GITHUB_OWNER را در .env تنظیم کنید.",
        )
    return login


async def _create_repo_composio(
    ctx: ToolContext, repo: str, description: str, private: bool
) -> tuple[str, str, str]:
    data = await ctx.composio.execute(
        "github",
        "GITHUB_CREATE_A_REPOSITORY_FOR_THE_AUTHENTICATED_USER",
        {
            "name": repo,
            "description": description[:300],
            "private": bool(private),
            "auto_init": False,
        },
    )
    full_name = _deep_find(data, {"full_name"}) or ""
    html_url = _deep_find(data, {"html_url"}) or ""
    login = _deep_find(data, {"login"}) or ""
    return str(full_name), str(html_url), str(login)


async def _create_repo_rest(
    ctx: ToolContext, repo: str, description: str, private: bool
) -> tuple[str, str, str]:
    owner = await _github_owner(ctx)
    try:
        data = await _github_api_call(
            ctx,
            "POST",
            "/user/repos",
            {
                "name": repo,
                "description": description[:300],
                "private": bool(private),
                "auto_init": False,
            },
        )
    except GitHubError as exc:
        if exc.status == 422 and "exists" in exc.message.lower():
            data = await _github_api_call(ctx, "GET", f"/repos/{owner}/{repo}")
        else:
            raise
    full_name = str(data.get("full_name") or f"{owner}/{repo}")
    html_url = str(data.get("html_url") or f"https://github.com/{full_name}")
    return full_name, html_url, owner


async def _upload_file_rest(
    ctx: ToolContext,
    owner: str,
    repo: str,
    relative: str,
    content: str,
    message: str,
) -> None:
    encoded_path = urllib.parse.quote(relative, safe="/")
    body: dict[str, Any] = {
        "message": message,
        "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
    }
    try:
        await _github_api_call(
            ctx, "PUT", f"/repos/{owner}/{repo}/contents/{encoded_path}", body
        )
    except GitHubError as exc:
        if exc.status not in {409, 422}:
            raise
        existing = await _github_api_call(
            ctx, "GET", f"/repos/{owner}/{repo}/contents/{encoded_path}"
        )
        sha = existing.get("sha") if isinstance(existing, dict) else ""
        if not sha:
            raise
        body["sha"] = sha
        await _github_api_call(
            ctx, "PUT", f"/repos/{owner}/{repo}/contents/{encoded_path}", body
        )


async def _github_publish_project(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    repo = str(args.get("repo") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", repo):
        return ToolOutcome(
            False,
            "نام مخزن باید فقط شامل حروف انگلیسی، عدد، نقطه، خط تیره و زیرخط باشد.",
            detail="مثال درست: rahmat-portfolio",
        )
    description = str(
        args.get("description") or "پروژه ساخته‌شده در دفتر کار هوشمند رحمت‌الله"
    )
    private = _to_bool(args.get("private"), default=False)
    folder = str(args.get("folder") or "").strip()
    commit_message = str(
        args.get("commit_message") or "انتشار اولیه از دفتر کار هوشمند رحمت‌الله"
    )

    files, skipped = _collect_project_files(ctx, folder)
    if not files:
        return ToolOutcome(
            False,
            "فایلی برای انتشار پیدا نشد؛ ابتدا کد پروژه را در فضای کار ذخیره کنید.",
            detail="با ابزار save_file فایل‌ها را بسازید و مسیر پوشه را درست بدهید.",
        )
    if not any(name.lower() == "readme.md" for name, _ in files):
        files.insert(
            0,
            (
                "README.md",
                f"# {repo}\n\n{description}\n\nساخته‌شده با دفتر کار هوشمند رحمت‌الله.\n",
            ),
        )

    full_name = ""
    html_url = ""
    owner = ctx.settings.github_owner
    source = ""
    composio_failure = ""

    try:
        full_name, html_url, login = await _create_repo_composio(
            ctx, repo, description, private
        )
        source = "composio"
        if "/" in full_name:
            owner = full_name.split("/", 1)[0]
        elif login:
            owner = login
    except ComposioError as exc:
        composio_failure = exc.message
        if "already exists" in f"{exc.message} {exc.raw}".lower():
            source = "composio"
            full_name = full_name or (f"{owner}/{repo}" if owner else repo)
        else:
            try:
                full_name, html_url, owner = await _create_repo_rest(
                    ctx, repo, description, private
                )
                source = "api"
            except GitHubError as rest_exc:
                hint = rest_exc.hint or exc.hint
                raise GitHubError(
                    "ساخت مخزن از طریق Composio و GitHub API ممکن نشد. "
                    f"GitHub: {rest_exc.message} | Composio: {composio_failure}",
                    hint=hint,
                    status=rest_exc.status,
                ) from exc

    if not owner:
        owner = await _github_owner(ctx)
    if not full_name:
        full_name = f"{owner}/{repo}"
    if not html_url:
        html_url = f"https://github.com/{full_name}"

    uploaded: list[str] = []
    failures: list[str] = []
    for relative, content in files:
        try:
            if source == "composio":
                try:
                    await ctx.composio.execute(
                        "github",
                        "GITHUB_CREATE_OR_UPDATE_FILE_CONTENTS",
                        {
                            "owner": owner,
                            "repo": repo,
                            "path": relative,
                            "message": commit_message,
                            "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
                        },
                    )
                except ComposioError:
                    if not ctx.settings.github_token:
                        raise
                    await _upload_file_rest(
                        ctx, owner, repo, relative, content, commit_message
                    )
            else:
                await _upload_file_rest(ctx, owner, repo, relative, content, commit_message)
            uploaded.append(relative)
        except (ComposioError, GitHubError, httpx.HTTPError) as exc:
            failures.append(f"{relative}: {str(exc)[:160]}")

    if not uploaded:
        return ToolOutcome(
            False,
            f"مخزن ساخته شد اما هیچ فایلی آپلود نشد ({len(failures)} خطا).",
            detail="\n".join(failures[:10]),
            payload={"repo": full_name, "url": html_url, "source": source},
            meta={
                "code": "github_upload_failed",
                "hint": "اتصال GitHub و دسترسی نوشتن را بررسی کنید.",
            },
        )

    summary = f"مخزن {full_name} ساخته شد و {len(uploaded)} فایل آپلود شد."
    if failures:
        summary += f" {len(failures)} فایل ناموفق بود."
    detail_lines = [
        f"مخزن: {full_name}",
        f"پیوند: {html_url}",
        f"روش: {'Composio' if source == 'composio' else 'GitHub API'}",
        f"فایل‌های آپلودشده ({len(uploaded)}):",
        *[f"- {name}" for name in uploaded],
    ]
    if failures:
        detail_lines.extend(["", "خطاها:", *[f"- {item}" for item in failures[:10]]])
    if skipped:
        detail_lines.extend(["", "ردشده‌ها:", *[f"- {item}" for item in skipped[:10]]])
    return ToolOutcome(
        True,
        summary,
        detail="\n".join(detail_lines),
        payload={
            "repo": full_name,
            "url": html_url,
            "uploaded": uploaded,
            "failed": failures,
            "skipped": skipped,
            "source": source,
        },
        meta={"repo_url": html_url, "source": source},
    )


async def _github_list_repos(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    try:
        limit = int(args.get("limit") or 10)
    except (TypeError, ValueError):
        limit = 10
    limit = min(max(limit, 1), 30)
    source = "Composio"
    try:
        data = await ctx.composio.execute(
            "github",
            "GITHUB_LIST_REPOSITORIES_FOR_THE_AUTHENTICATED_USER",
            {"per_page": limit, "sort": "updated"},
        )
        items = _deep_find(data, {"repositories", "items"})
        if not isinstance(items, list):
            items = [data] if isinstance(data, dict) and data.get("full_name") else []
    except ComposioError:
        source = "GitHub API"
        try:
            items = await _github_api_call(
                ctx, "GET", f"/user/repos?per_page={limit}&sort=updated"
            )
        except GitHubError as exc:
            return ToolOutcome(False, exc.message, detail=exc.hint)
        if not isinstance(items, list):
            items = []
    if not items:
        return ToolOutcome(
            False,
            "مخزنی برای نمایش پیدا نشد.",
            detail="اتصال GitHub و دسترسی توکن را بررسی کنید.",
        )
    lines = []
    for item in items[:limit]:
        if not isinstance(item, dict):
            continue
        name = item.get("full_name") or item.get("name") or "—"
        url = item.get("html_url") or ""
        lines.append(f"- {name} {('- ' + url) if url else ''}")
    return ToolOutcome(
        True,
        f"{len(lines)} مخزن از {source} دریافت شد.",
        detail="\n".join(lines),
        payload=items[:limit],
    )


# ------------------------------ bamyan cinema ------------------------------


def _require_bamyan(ctx: ToolContext) -> BamyanClient:
    if ctx.bamyan is None:
        raise BamyanError("کلاینت استودیوی بامیان تنظیم نشده است.")
    return ctx.bamyan


async def _cinema_status(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    bamyan = _require_bamyan(ctx)
    status = await bamyan.status(force=True)
    if not status.get("reachable"):
        return ToolOutcome(
            False,
            "استودیوی بامیان سینما در دسترس نیست.",
            detail=str(status.get("error") or "پس از بیدار شدن سرویس دوباره تلاش کنید."),
        )
    return ToolOutcome(
        True,
        f"استودیو در دسترس است؛ {status.get('projects', 0)} پروژه و {status.get('queue', 0)} کار در صف.",
        detail=json.dumps(status, ensure_ascii=False, indent=2)[:4000],
        payload=status,
    )


async def _cinema_create_series(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    bamyan = _require_bamyan(ctx)
    prompt = str(args.get("prompt") or "").strip()
    if len(prompt) < 10:
        return ToolOutcome(False, "توضیح داستان باید حداقل ۱۰ نویسه باشد.")
    try:
        episodes = int(args.get("episodes") or 2)
    except (TypeError, ValueError):
        episodes = 2
    episodes = min(max(episodes, 1), 4)
    try:
        target_seconds = int(args.get("target_seconds") or 96)
    except (TypeError, ValueError):
        target_seconds = 96
    target_seconds = min(max(target_seconds, 15), 300)
    style = str(args.get("style") or "cinematic documentary")
    language = str(args.get("language") or "fa")
    aspect = str(args.get("aspect") or "16:9")

    created: list[dict[str, Any]] = []
    failures: list[str] = []
    for index in range(episodes):
        episode_prompt = prompt
        if episodes > 1:
            episode_prompt = (
                f"{prompt}\n\nاین قسمت {index + 1} از {episodes} است. "
                "داستان را از قسمت قبل ادامه بده، قلاب پایانی بساز و زمینهٔ قسمت بعد را آماده کن."
            )
        try:
            data = await bamyan.create_project(
                prompt=episode_prompt,
                language=language,
                aspect=aspect,
                target_seconds=target_seconds,
                style=style,
            )
        except BamyanError as exc:
            failures.append(f"قسمت {index + 1}: {exc.message}")
            continue
        pid = project_id(data)
        created.append(
            {
                "episode": index + 1,
                "project_id": pid,
                "status": project_status(data) or "در صف",
                "link": project_link(data),
            }
        )

    if not created:
        return ToolOutcome(
            False,
            "ساخت هیچ قسمتی در استودیو ثبت نشد.",
            detail="\n".join(failures)[:2000],
        )
    lines = [
        f"قسمت {item['episode']}: {item['project_id'] or 'بدون شناسه'} — {item['status']}"
        + (f" — {item['link']}" if item["link"] else "")
        for item in created
    ]
    summary = f"{len(created)} قسمت از {episodes} قسمت در استودیوی بامیان ساخته شد."
    if failures:
        summary += f" {len(failures)} قسمت ثبت نشد."
    detail = "\n".join(lines)
    if failures:
        detail += "\n\nخطاها:\n" + "\n".join(failures)
    detail += "\n\nتولید در صف استودیو ادامه دارد؛ با ابزار cinema_project_status وضعیت را پیگیری کنید."
    return ToolOutcome(
        True,
        summary,
        detail=detail,
        payload=created,
        meta={
            "project_ids": [item["project_id"] for item in created if item["project_id"]]
        },
    )


async def _cinema_project_status(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    bamyan = _require_bamyan(ctx)
    pid = str(args.get("project_id") or "").strip()
    if not pid:
        return ToolOutcome(False, "شناسهٔ پروژهٔ بامیان لازم است.")
    try:
        wait_seconds = int(args.get("wait_seconds") or 0)
    except (TypeError, ValueError):
        wait_seconds = 0
    wait_seconds = min(max(wait_seconds, 0), 150)
    data = await bamyan.wait_for_project(pid, wait_seconds=wait_seconds)
    status = project_status(data) or "نامشخص"
    scenes = project_scenes(data)
    link = project_link(data)
    timed_out = bool(data.get("_timed_out"))
    summary = f"وضعیت پروژهٔ {pid}: {status}"
    if timed_out:
        summary += " (هنوز در حال تولید است)"
    detail = f"شناسه: {pid}\nوضعیت: {status}\nتعداد صحنه: {scenes}\n"
    if link:
        detail += f"پیوند: {link}\n"
    detail += "\n" + json.dumps(data, ensure_ascii=False, indent=2)[:4000]
    return ToolOutcome(
        True,
        summary,
        detail=detail,
        payload=data,
        meta={"project_id": pid, "status": status, "link": link, "timed_out": timed_out},
    )


async def _cinema_publish(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    bamyan = _require_bamyan(ctx)
    pid = str(args.get("project_id") or "").strip()
    target = str(args.get("target") or "").strip().lower()
    if not pid:
        return ToolOutcome(False, "شناسهٔ پروژهٔ بامیان لازم است.")
    if target not in {"youtube", "gdrive", "telegram"}:
        return ToolOutcome(
            False,
            "مقصد انتشار باید youtube یا gdrive یا telegram باشد.",
            detail="برای فیسبوک از ابزار facebook_post استفاده کنید.",
        )
    body: dict[str, Any] = {}
    title = str(args.get("title") or "").strip()
    description = str(args.get("description") or "").strip()
    privacy = str(args.get("privacy") or ctx.settings.youtube_privacy or "unlisted").strip()
    if title:
        body["title"] = title
    if description:
        body["description"] = description
    if privacy:
        body["privacy"] = privacy
    if target == "telegram":
        chat_id = str(args.get("chat_id") or ctx.settings.telegram_chat_id or "").strip()
        if not chat_id:
            return ToolOutcome(
                False,
                "برای انتشار در تلگرام، chat_id لازم است.",
                detail="TELEGRAM_CHAT_ID را در .env تنظیم کنید یا chat_id را در دستور بیاورید.",
            )
        body["chat_id"] = chat_id
    if target == "gdrive":
        folder_id = str(
            args.get("folder_id") or ctx.settings.drive_archive_folder_id or ""
        ).strip()
        if folder_id:
            body["folder_id"] = folder_id
    tags = _parse_list(args.get("tags"))
    if tags:
        body["tags"] = tags
    data = await bamyan.publish(pid, target, body)
    if isinstance(data, dict) and data.get("ok") is False:
        return ToolOutcome(
            False,
            f"انتشار در {target} ناموفق بود: {data.get('error') or 'خطای نامشخص'}",
            detail=json.dumps(data, ensure_ascii=False, indent=2)[:3000],
        )
    link = project_link(data) or str(data.get("link") or "")
    summary = f"انتشار پروژه در {target} انجام شد."
    if link:
        summary += f" پیوند: {link}"
    return ToolOutcome(
        True,
        summary,
        detail=json.dumps(data, ensure_ascii=False, indent=2)[:4000],
        payload=data,
        meta={"project_id": pid, "target": target, "link": link},
    )


# --------------------------- social publishing ---------------------------


async def _video_compose(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    media = _require_media(ctx)
    prompt = str(args.get("prompt") or "").strip()
    title = str(args.get("title") or "").strip()
    try:
        scenes = int(args.get("scenes") or 0)
    except (TypeError, ValueError):
        scenes = 0
    try:
        job = media.create_video_job(
            prompt=prompt,
            title=title,
            scene_count=scenes,
            task_id=ctx.task_id,
        )
    except VideoError as exc:
        return ToolOutcome(False, exc.message, detail=exc.hint)
    detail = (
        f"شناسه: {job['id']}\nوضعیت: {job['status']}\n"
        f"مراحل: {' → '.join(job['plan'])}\n"
        "ساخت در سرور ادامه دارد و به اتصال گوشی وابسته نیست؛ "
        "با ابزار video_status وضعیت را پیگیری کنید."
    )
    return ToolOutcome(
        True,
        f"ویدیو در صف ساخت ابری قرار گرفت ({job['id']}).",
        detail=detail,
        payload=job,
        meta={"video_job_id": job["id"]},
    )


async def _video_status(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    media = _require_media(ctx)
    job_id = str(args.get("job_id") or "").strip()
    if not job_id:
        return ToolOutcome(False, "شناسهٔ ویدیو لازم است.")
    job = media.store.get_video_job(job_id)
    if not job:
        return ToolOutcome(False, "ویدیویی با این شناسه پیدا نشد.")
    summary = (
        f"وضعیت ویدیو {job_id}: {job['status']} — مرحلهٔ "
        f"{job['stage'] or '—'} ({job['progress']}%)"
    )
    detail = json.dumps(
        {
            "id": job["id"],
            "status": job["status"],
            "stage": job["stage"],
            "progress": job["progress"],
            "voice_status": job["voice_status"],
            "video_path": job["video_path"],
            "error": job["error"],
            "completed_stages": job["completed_stages"],
        },
        ensure_ascii=False,
        indent=2,
    )[:3000]
    return ToolOutcome(
        True,
        summary,
        detail=detail,
        payload=job,
        meta={"video_job_id": job["id"], "status": job["status"]},
    )


async def _publish_video(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    media = _require_media(ctx)
    video_job_id = str(args.get("video_job_id") or "").strip()
    target = str(args.get("target") or "").strip().lower()
    if not video_job_id or not target:
        return ToolOutcome(False, "شناسهٔ ویدیو و مقصد انتشار لازم است.")
    try:
        job = media.create_publish_job(
            target=target,
            video_job_id=video_job_id,
            title=str(args.get("title") or "").strip(),
            description=str(args.get("description") or "").strip(),
            privacy=str(args.get("privacy") or "").strip(),
            chat_id=str(args.get("chat_id") or "").strip(),
            page_id=str(args.get("page_id") or "").strip(),
            folder_id=str(args.get("folder_id") or "").strip(),
            tags=_parse_list(args.get("tags")),
        )
    except PublishError as exc:
        return ToolOutcome(False, exc.message, detail=exc.hint)
    detail = (
        f"شناسهٔ انتشار: {job['id']}\nمقصد: {target}\nوضعیت: {job['status']}\n"
        "پیش از اجرا، اتصال واقعی Composio بررسی می‌شود؛ "
        "وضعیت queued به معنی منتشرشدن نیست."
    )
    return ToolOutcome(
        True,
        f"انتشار در {target} به صف پایدار اضافه شد ({job['id']}).",
        detail=detail,
        payload=job,
        meta={"publish_job_id": job["id"], "target": target},
    )


def _require_media(ctx: ToolContext) -> Any:
    if ctx.media is None:
        raise VideoError(
            "سرویس رسانه (ساخت ویدیو و صف انتشار) در این اجرا تنظیم نشده است."
        )
    return ctx.media


async def _facebook_post(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    page_id = str(args.get("page_id") or ctx.settings.facebook_page_id or "").strip()
    message = str(args.get("message") or "").strip()
    if not message:
        return ToolOutcome(False, "متن پست فیسبوک لازم است.")
    if not page_id:
        return ToolOutcome(
            False,
            "شناسهٔ صفحهٔ فیسبوک تنظیم نشده است.",
            detail="FACEBOOK_PAGE_ID را در .env بگذارید یا page_id را در دستور بیاورید.",
            meta={"code": "config", "hint": "FACEBOOK_PAGE_ID را تنظیم کنید."},
        )
    payload: dict[str, Any] = {"page_id": page_id, "message": message, "published": True}
    link = str(args.get("link") or "").strip()
    if link:
        payload["link"] = link
    return await _composio_tool(
        ctx,
        toolkit="facebook",
        slug="FACEBOOK_CREATE_POST",
        arguments=payload,
        success_summary="پست فیسبوک منتشر شد.",
    )


async def _youtube_upload(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    video_path = str(args.get("video_path") or args.get("videoFilePath") or "").strip()
    title = str(args.get("title") or "").strip()
    description = str(args.get("description") or "").strip()
    if not video_path or not title:
        return ToolOutcome(False, "مسیر ویدیو و عنوان برای بارگذاری یوتیوب لازم است.")
    tags = _parse_list(args.get("tags"))
    privacy = str(args.get("privacy") or ctx.settings.youtube_privacy or "unlisted")
    if privacy not in {"public", "private", "unlisted"}:
        privacy = "unlisted"
    outcome = await _composio_tool(
        ctx,
        toolkit="youtube",
        slug="YOUTUBE_UPLOAD_VIDEO",
        arguments={
            "title": title,
            "description": description,
            "tags": tags or ["office", "rahmatullah"],
            "categoryId": str(args.get("category_id") or "22"),
            "privacyStatus": privacy,
            "videoFilePath": video_path,
        },
        success_summary="ویدیو در یوتیوب بارگذاری شد.",
    )
    if outcome.ok:
        link = _deep_find(outcome.payload, {"url", "video_url", "youtube_url"})
        if link:
            outcome.summary += f" پیوند: {link}"
    return outcome


# ------------------------------- mobile -------------------------------


def _require_mobile(ctx: ToolContext) -> Any:
    if ctx.mobile is None:
        raise MobileRunError("کلاینت MobileRun تنظیم نشده است.", code="missing_client")
    return ctx.mobile


async def _run_mobile(
    ctx: ToolContext,
    args: dict[str, Any],
    *,
    instruction: str,
    label: str,
) -> ToolOutcome:
    task = str(args.get("task") or "").strip()
    if len(task) < 3:
        return ToolOutcome(False, f"متن کار برای {label} خیلی کوتاه است.")
    device_id = str(args.get("device_id") or "").strip()
    try:
        mobile = _require_mobile(ctx)
        result = await mobile.run_task(f"{instruction}\n\nکار: {task}", device_id=device_id)
    except MobileRunError as exc:
        return ToolOutcome(
            False,
            exc.message,
            detail=exc.hint,
            meta={"code": exc.code, "hint": exc.hint},
        )

    task_id = str(result.get("id") or "")
    status = str(result.get("status") or "queued")
    succeeded = result.get("succeeded")
    output = str(result.get("output") or "").strip()
    message = str(result.get("message") or "").strip()
    detail_lines = [
        f"شناسهٔ کار: {task_id}",
        f"گوشی: {result.get('device_id') or device_id or 'پیش‌فرض'}",
        f"وضعیت: {status}",
    ]
    if output:
        detail_lines.append(f"خروجی:\n{truncate(output, 3000)}")
    if message:
        detail_lines.append(f"پیام: {message}")
    detail = "\n".join(detail_lines)

    if succeeded is False or status.lower() in {"failed", "error", "cancelled", "canceled"}:
        return ToolOutcome(
            False,
            f"{label} روی گوشی کامل نشد ({status}).",
            detail=detail,
            payload=result,
            meta={"task_id": task_id, "code": "mobile_task"},
        )
    if succeeded is True or status.lower() in {"completed", "succeeded", "success", "done"}:
        summary = f"{label} روی گوشی انجام شد."
        if output:
            summary += f" {truncate(output, 160)}"
        return ToolOutcome(
            True,
            summary,
            detail=detail,
            payload=result,
            meta={"task_id": task_id},
        )
    return ToolOutcome(
        True,
        f"{label} روی گوشی ثبت شد و در حال اجراست ({status}).",
        detail=detail + "\n\nبرای پیگیری، شناسهٔ کار را در پنل MobileRun ببینید.",
        payload=result,
        meta={"task_id": task_id, "pending": True},
    )


async def _mobile_browser(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    return await _run_mobile(
        ctx,
        args,
        instruction="روی گوشی، مرورگر کروم را باز کن و این کار را انجام بده.",
        label="کنترل مرورگر",
    )


async def _mobile_facebook(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    return await _run_mobile(
        ctx,
        args,
        instruction="روی گوشی، اپلیکیشن فیسبوک با حساب شخصی را باز کن و این کار را انجام بده.",
        label="فیسبوک شخصی",
    )


async def _mobile_youtube(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    return await _run_mobile(
        ctx,
        args,
        instruction="روی گوشی، اپلیکیشن یوتیوب را باز کن و این کار را انجام بده.",
        label="یوتیوب",
    )


async def _mobile_power_on(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    device_id = str(args.get("device_id") or "").strip()
    try:
        mobile = _require_mobile(ctx)
        result = await mobile.power_on(device_id)
    except MobileRunError as exc:
        return ToolOutcome(
            False,
            exc.message,
            detail=exc.hint,
            meta={"code": exc.code, "hint": exc.hint},
        )
    detail = "\n".join(
        [
            f"گوشی: {result.get('name') or result.get('device_id')}",
            f"شناسه: {result.get('device_id')}",
            f"وضعیت: {result.get('state') or 'ready'}",
            f"عملیات: {result.get('action') or 'started'}",
            f"انتظار: {result.get('waited', 0)} ثانیه",
        ]
    )
    return ToolOutcome(
        True,
        str(result.get("message") or "گوشی ابری روشن و آماده شد."),
        detail=detail,
        payload=result,
        meta={
            "device_id": result.get("device_id"),
            "state": result.get("state"),
            "action": result.get("action"),
        },
    )


async def _mobile_power_off(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    device_id = str(args.get("device_id") or "").strip()
    try:
        mobile = _require_mobile(ctx)
        result = await mobile.power_off(device_id)
    except MobileRunError as exc:
        return ToolOutcome(
            False,
            exc.message,
            detail=exc.hint,
            meta={"code": exc.code, "hint": exc.hint},
        )
    detail = "\n".join(
        [
            f"گوشی: {result.get('name') or result.get('device_id')}",
            f"شناسه: {result.get('device_id')}",
            f"وضعیت: {result.get('state') or 'stopped'}",
            f"عملیات: {result.get('action') or 'stopped'}",
            f"انتظار: {result.get('waited', 0)} ثانیه",
        ]
    )
    return ToolOutcome(
        True,
        str(result.get("message") or "گوشی ابری خاموش شد."),
        detail=detail,
        payload=result,
        meta={
            "device_id": result.get("device_id"),
            "state": result.get("state"),
            "action": result.get("action"),
        },
    )


async def _mobile_devices(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    try:
        mobile = _require_mobile(ctx)
        devices = await mobile.list_devices()
    except MobileRunError as exc:
        return ToolOutcome(
            False,
            exc.message,
            detail=exc.hint,
            meta={"code": exc.code, "hint": exc.hint},
        )
    if not devices:
        return ToolOutcome(
            True,
            "هیچ گوشی‌ای در حساب MobileRun ثبت نشده است.",
            detail="در cloud.mobilerun.ai یک گوشی بسازید یا گوشی خودتان را وصل کنید.",
            payload=[],
        )
    lines = [
        f"- {device['name']} | {device['platform'] or '—'} | {device['status'] or '—'} | {device['id']}"
        for device in devices
    ]
    return ToolOutcome(
        True,
        f"{len(devices)} گوشی در MobileRun آماده است.",
        detail="\n".join(lines),
        payload=devices,
    )


# ------------------------------- scheduler -------------------------------


def _parse_days(value: Any) -> list[int]:
    if value in (None, "", []):
        return []
    if isinstance(value, (int, float)):
        items = [value]
    elif isinstance(value, str):
        translated = str(value).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
        items = [part for part in re.split(r"[,،\s]+", translated) if part]
    elif isinstance(value, list):
        items = value
    else:
        return []
    days: list[int] = []
    for item in items:
        try:
            day = int(item)
        except (TypeError, ValueError):
            continue
        if 1 <= day <= 7:
            days.append(day)
    return sorted(set(days))


async def _schedule_job(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    if ctx.scheduler is None:
        return ToolOutcome(False, "زمان‌بند در دسترس نیست.")
    name = str(args.get("name") or "کار زمان‌بندی‌شده").strip()
    prompt = str(args.get("prompt") or "").strip()
    time_value = str(args.get("time") or args.get("time_of_day") or "").strip()
    days = _parse_days(args.get("days"))
    enabled = _to_bool(args.get("enabled"), default=True)
    try:
        created = ctx.scheduler.create_schedule(
            name=name,
            prompt=prompt,
            time_of_day=time_value,
            days=days,
            enabled=enabled,
        )
    except ScheduleError as exc:
        return ToolOutcome(False, str(exc), detail=str(exc), meta={"code": "schedule"})
    public = ctx.scheduler.public_schedule(created)
    next_local = public.get("next_run_local") or "—"
    return ToolOutcome(
        True,
        f"زمان‌بندی «{name}» ثبت شد؛ اجرای بعدی: {next_local}",
        detail=(
            f"ساعت: {public['time_of_day']} ({public['timezone']})\n"
            f"روزها: {_days_label(public['days'])}\n"
            f"فعال: {'بله' if public['enabled'] else 'خیر'}\n"
            f"اجرای بعدی: {next_local}\n"
            f"شناسه: {public['id']}"
        ),
        payload=public,
        meta={"schedule_id": public["id"], "next_run_local": next_local},
    )


async def _list_schedules(args: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
    if ctx.scheduler is None:
        return ToolOutcome(False, "زمان‌بند در دسترس نیست.")
    schedules = ctx.scheduler.store.list_schedules()
    if not schedules:
        return ToolOutcome(
            True,
            "هنوز زمان‌بندی‌ای ثبت نشده است.",
            detail="از پنل زمان‌بند یا ابزار schedule_job یک کار بسازید.",
            payload=[],
        )
    lines = []
    for schedule in schedules:
        public = ctx.scheduler.public_schedule(schedule)
        lines.append(
            f"- {public['name']} | {public['time_of_day']} | {_days_label(public['days'])} | "
            f"{'فعال' if public['enabled'] else 'غیرفعال'} | بعدی: {public.get('next_run_local') or '—'}"
        )
    status = ctx.scheduler.status()
    return ToolOutcome(
        True,
        f"{len(schedules)} زمان‌بندی ثبت شده است؛ {status['enabled_jobs']} مورد فعال.",
        detail="\n".join(lines),
        payload=schedules,
    )


DAYS_FA = {
    1: "دوشنبه",
    2: "سه‌شنبه",
    3: "چهارشنبه",
    4: "پنجشنبه",
    5: "جمعه",
    6: "شنبه",
    7: "یکشنبه",
}


def _days_label(days: list[int]) -> str:
    return "، ".join(DAYS_FA.get(day, str(day)) for day in days) if days else "هر روز"


def _parse_list(value: Any) -> list[str]:
    if value in (None, "", []):
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [part.strip() for part in re.split(r"[,،]", str(value)) if part.strip()]


def _to_bool(value: Any, *, default: bool = False) -> bool:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on", "فعال", "بله", "درست"}


_HANDLERS: dict[str, Callable[[dict[str, Any], ToolContext], Awaitable[ToolOutcome]]] = {
    "web_search": _web_search,
    "web_fetch": _web_fetch,
    "generate_image": _generate_image,
    "save_file": _save_file,
    "read_file": _read_file,
    "list_files": _list_files,
    "drive_list": _drive_list,
    "drive_create_text": _drive_create_text,
    "drive_create_folder": _drive_create_folder,
    "drive_share": _drive_share,
    "gmail_send": _gmail_send,
    "gmail_inbox": _gmail_inbox,
    "telegram_send": _telegram_send,
    "facebook_post": _facebook_post,
    "youtube_upload": _youtube_upload,
    "mobile_browser": _mobile_browser,
    "mobile_facebook": _mobile_facebook,
    "mobile_youtube": _mobile_youtube,
    "mobile_devices": _mobile_devices,
    "mobile_power_on": _mobile_power_on,
    "mobile_power_off": _mobile_power_off,
    "cinema_status": _cinema_status,
    "cinema_create_series": _cinema_create_series,
    "cinema_project_status": _cinema_project_status,
    "cinema_publish": _cinema_publish,
    "video_compose": _video_compose,
    "video_status": _video_status,
    "publish_video": _publish_video,
    "github_publish_project": _github_publish_project,
    "github_list_repos": _github_list_repos,
    "schedule_job": _schedule_job,
    "list_schedules": _list_schedules,
}


def tools_public() -> list[dict[str, Any]]:
    return [spec.public() for spec in TOOL_SPECS.values()]
