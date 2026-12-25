from __future__ import annotations

import logging
from typing import Any, Protocol

from .utils import truncate

logger = logging.getLogger(__name__)

RECENT_WINDOW = 14
MIN_PENDING = 4
SUMMARY_MAX_CHARS = 4000
TRANSCRIPT_BUDGET = 12000

SUMMARIZER_SYSTEM_PROMPT = (
    "تو خلاصه‌ساز حافظهٔ گفتگوی «دفتر کار هوشمند رحمت‌الله» هستی. "
    "گفتگو را فشرده کن تا دستیار در پیام‌های بعدی همان زمینه را دقیق در دست داشته باشد. "
    "قواعد: فقط از محتوای داده‌شده استفاده کن و چیزی از خودت نساز؛ نام‌ها، اعداد، تاریخ‌ها، "
    "شناسه‌ها، پیوندها و تصمیم‌ها را عیناً نگه دار؛ فارسی روان و بدون تعارف بنویس؛ "
    "خروجی حداکثر ۲۰۰ واژه با این چهار بخش باشد: «موضوع»، «تصمیم‌ها»، «داده‌های کلیدی»، «کارهای باز». "
    "اگر خلاصهٔ قبلی وجود دارد، آن را با اطلاعات تازه به‌روزرسانی کن و متن تکراری ننویس."
)


class _Completer(Protocol):
    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.6,
        max_tokens: int = 1400,
        providers: list[str] | None = None,
    ) -> Any: ...


class _Store(Protocol):
    def get_conversation_summary(self, conversation_id: str) -> dict[str, str]: ...

    def save_conversation_summary(
        self, conversation_id: str, summary: str, covered_message_id: str = ""
    ) -> None: ...

    def list_recent_messages(self, conversation_id: str, limit: int = 60) -> list[dict[str, Any]]: ...


def split_history(
    messages: list[dict[str, Any]], keep: int = RECENT_WINDOW
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (older, recent) for chat messages, ignoring empty or system rows."""
    clean = [
        message
        for message in messages
        if message.get("role") in {"user", "assistant"}
        and str(message.get("content") or "").strip()
    ]
    if len(clean) <= keep:
        return [], clean
    return clean[:-keep], clean[-keep:]


def _pending(older: list[dict[str, Any]], covered_id: str) -> list[dict[str, Any]]:
    if not covered_id:
        return older
    for index, message in enumerate(older):
        if str(message.get("id") or "") == covered_id:
            return older[index + 1 :]
    return older


async def summarize_conversation(
    llm: _Completer,
    messages: list[dict[str, Any]],
    *,
    previous_summary: str = "",
    covered_id: str = "",
    keep: int = RECENT_WINDOW,
    min_pending: int = MIN_PENDING,
) -> tuple[str, str, list[dict[str, Any]]]:
    """Roll long history into a summary and return (summary, covered_id, messages_to_send)."""
    older, recent = split_history(messages, keep=keep)
    pending = _pending(older, covered_id)
    if not pending:
        return previous_summary, covered_id, recent
    if len(pending) < min_pending:
        return previous_summary, covered_id, pending + recent
    summary = await _summarize(llm, previous_summary, pending)
    if not summary:
        logger.warning(
            "Conversation summary unavailable; sending only the last %s messages", keep * 2
        )
        return previous_summary, covered_id, (pending + recent)[-2 * keep :]
    return summary, str(pending[-1].get("id") or covered_id), recent


async def _summarize(
    llm: _Completer, previous_summary: str, messages: list[dict[str, Any]]
) -> str:
    summary = previous_summary
    for batch in _batches(messages):
        summary = await _summarize_batch(llm, summary, batch)
        if not summary:
            return ""
    return truncate(summary.strip(), SUMMARY_MAX_CHARS)


async def _summarize_batch(
    llm: _Completer, previous_summary: str, batch: list[tuple[dict[str, Any], str]]
) -> str:
    transcript = "\n".join(
        f"{'کاربر' if message.get('role') == 'user' else 'دستیار'}: {text}"
        for message, text in batch
    )
    user = (
        f"خلاصهٔ قبلی:\n{previous_summary.strip() or 'ندارد'}\n\n"
        f"گفتگوی تازه:\n{transcript}\n\n"
        "خلاصهٔ به‌روزشده را با همان چهار بخش بنویس."
    )
    try:
        reply = await llm.complete(
            [
                {"role": "system", "content": SUMMARIZER_SYSTEM_PROMPT},
                {"role": "user", "content": user},
            ],
            temperature=0.2,
            max_tokens=700,
        )
    except Exception as exc:  # noqa: BLE001 - memory must never break the chat
        logger.warning("Conversation summary failed: %s", exc)
        return ""
    return reply.text.strip()


def _batches(
    messages: list[dict[str, Any]], budget: int = TRANSCRIPT_BUDGET
) -> list[list[tuple[dict[str, Any], str]]]:
    batches: list[list[tuple[dict[str, Any], str]]] = []
    current: list[tuple[dict[str, Any], str]] = []
    size = 0
    for message in messages:
        text = truncate(str(message.get("content") or ""), 1200)
        if current and size + len(text) > budget:
            batches.append(current)
            current, size = [], 0
        current.append((message, text))
        size += len(text)
    if current:
        batches.append(current)
    return batches


async def build_chat_messages(
    llm: _Completer,
    store: _Store,
    conversation_id: str,
    system_prompt: str,
    *,
    keep: int = RECENT_WINDOW,
    max_chars: int = 4000,
    extra_system: list[str] | None = None,
) -> list[dict[str, str]]:
    """Build provider messages, keeping a summary of the older part of a long chat."""
    history = store.list_recent_messages(conversation_id, limit=500)
    stored = store.get_conversation_summary(conversation_id)
    summary, covered_id, window = await summarize_conversation(
        llm,
        history,
        previous_summary=stored.get("summary", ""),
        covered_id=stored.get("covered_message_id", ""),
        keep=keep,
    )
    if summary != stored.get("summary", "") or covered_id != stored.get(
        "covered_message_id", ""
    ):
        store.save_conversation_summary(conversation_id, summary, covered_id)

    system = system_prompt
    if summary:
        system = (
            f"{system_prompt}\n\n"
            "خلاصهٔ گفتگوی قبلی (حافظهٔ همین گفتگو؛ آن را مبنا بگیر):\n"
            f"{summary}"
        )
    messages: list[dict[str, str]] = [{"role": "system", "content": system}]
    messages.extend(
        {
            "role": str(item["role"]),
            "content": truncate(str(item.get("content") or ""), max_chars),
        }
        for item in window
    )
    for note in extra_system or []:
        if note.strip():
            messages.append({"role": "system", "content": note.strip()})
    return messages
