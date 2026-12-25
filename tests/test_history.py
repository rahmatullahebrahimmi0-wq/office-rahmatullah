from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.history import build_chat_messages, split_history
from app.llm import LLMClient
from app.main import create_app
from app.store import Store
from tests.fakes import FakeBamyan, FakeComposio, ScriptedLLM


def _seed(store: Store, conversation_id: str, count: int) -> None:
    for index in range(count):
        role = "user" if index % 2 == 0 else "assistant"
        store.add_message(conversation_id, role, f"پیام شماره {index}")


@pytest.mark.asyncio
async def test_short_history_is_sent_without_a_summary_call(settings):
    store = Store(settings.data_dir / "history.db")
    llm = ScriptedLLM(["پاسخ"])
    conversation = store.create_conversation("گفتگوی کوتاه")
    _seed(store, conversation["id"], 6)

    messages = await build_chat_messages(
        llm, store, conversation["id"], "دستور سیستم"
    )

    assert llm.calls == []
    assert messages[0] == {"role": "system", "content": "دستور سیستم"}
    assert [item["content"] for item in messages[1:]] == [
        f"پیام شماره {index}" for index in range(6)
    ]
    assert store.get_conversation_summary(conversation["id"])["summary"] == ""


@pytest.mark.asyncio
async def test_long_history_is_summarized_once_and_reused(settings):
    store = Store(settings.data_dir / "history.db")
    llm = ScriptedLLM(["خلاصهٔ فشرده از گفتگو"])
    conversation = store.create_conversation("گفتگوی بلند")
    conversation_id = conversation["id"]
    _seed(store, conversation_id, 30)

    messages = await build_chat_messages(llm, store, conversation_id, "دستور سیستم")

    assert len(llm.calls) == 1
    summarizer_system = llm.calls[0][0]["content"]
    assert "خلاصه‌ساز حافظه" in summarizer_system
    transcript = llm.calls[0][1]["content"]
    assert "پیام شماره 0" in transcript
    assert "پیام شماره 15" in transcript
    assert "پیام شماره 16" not in transcript

    stored = store.get_conversation_summary(conversation_id)
    assert stored["summary"] == "خلاصهٔ فشرده از گفتگو"
    assert stored["covered_message_id"]

    system = messages[0]["content"]
    assert system.startswith("دستور سیستم")
    assert "خلاصهٔ گفتگوی قبلی" in system
    assert "خلاصهٔ فشرده از گفتگو" in system
    assert len(messages) == 15
    assert messages[1]["content"] == "پیام شماره 16"
    assert messages[-1]["content"] == "پیام شماره 29"

    # Nothing new to summarize: the stored summary is reused without another call.
    again = await build_chat_messages(llm, store, conversation_id, "دستور سیستم")
    assert len(llm.calls) == 1
    assert again[0]["content"] == messages[0]["content"]


@pytest.mark.asyncio
async def test_pending_messages_are_kept_verbatim_before_the_next_summary(settings):
    store = Store(settings.data_dir / "history.db")
    llm = ScriptedLLM(["خلاصهٔ اول"])
    conversation_id = store.create_conversation("گفتگوی بلند")["id"]
    _seed(store, conversation_id, 30)
    await build_chat_messages(llm, store, conversation_id, "دستور سیستم")

    store.add_message(conversation_id, "user", "پیام تازه ۱")
    store.add_message(conversation_id, "assistant", "پیام تازه ۲")
    messages = await build_chat_messages(llm, store, conversation_id, "دستور سیستم")

    assert len(llm.calls) == 1
    assert len(messages) == 17
    assert messages[1]["content"] == "پیام شماره 16"
    assert messages[-1]["content"] == "پیام تازه ۲"


@pytest.mark.asyncio
async def test_summary_failure_falls_back_to_the_full_window(settings):
    store = Store(settings.data_dir / "history.db")
    conversation_id = store.create_conversation("گفتگوی بلند")["id"]
    _seed(store, conversation_id, 30)

    import httpx

    failing = LLMClient(
        settings,
        client=httpx.AsyncClient(
            transport=httpx.MockTransport(lambda request: httpx.Response(503, text="down"))
        ),
        retry_delay=0,
    )

    messages = await build_chat_messages(failing, store, conversation_id, "دستور سیستم")

    assert store.get_conversation_summary(conversation_id) == {
        "summary": "",
        "covered_message_id": "",
    }
    assert len(messages) == 29
    assert messages[1]["content"] == "پیام شماره 2"
    assert messages[-1]["content"] == "پیام شماره 29"


@pytest.mark.asyncio
async def test_very_long_history_is_summarized_in_batches(settings):
    store = Store(settings.data_dir / "batches.db")
    conversation_id = store.create_conversation("گفتگوی خیلی بلند")["id"]
    for index in range(26):
        role = "user" if index % 2 == 0 else "assistant"
        store.add_message(conversation_id, role, f"{index}: " + "متن بلند " * 130)
    llm = ScriptedLLM(["خلاصهٔ یک", "خلاصهٔ دو", "خلاصهٔ سه"])

    await build_chat_messages(llm, store, conversation_id, "دستور سیستم")

    assert len(llm.calls) == 2
    assert "خلاصهٔ قبلی:\nندارد" in llm.calls[0][1]["content"]
    assert "خلاصهٔ قبلی:\nخلاصهٔ یک" in llm.calls[1][1]["content"]
    assert store.get_conversation_summary(conversation_id)["summary"] == "خلاصهٔ دو"


def test_split_history_keeps_the_recent_tail():
    history = [
        {"role": "user", "content": "یک"},
        {"role": "assistant", "content": "دو"},
        {"role": "user", "content": "   "},
        {"role": "system", "content": "یادداشت"},
        {"role": "user", "content": "سه"},
    ]

    older, recent = split_history(history, keep=2)

    assert [item["content"] for item in recent] == ["دو", "سه"]
    assert [item["content"] for item in older] == ["یک"]


def test_list_recent_messages_returns_the_newest_in_order(settings):
    store = Store(settings.data_dir / "recent.db")
    conversation_id = store.create_conversation("گفتگو")["id"]
    _seed(store, conversation_id, 25)

    recent = store.list_recent_messages(conversation_id, limit=5)

    assert [item["content"] for item in recent] == [
        "پیام شماره 20",
        "پیام شماره 21",
        "پیام شماره 22",
        "پیام شماره 23",
        "پیام شماره 24",
    ]


def test_employee_chat_sends_the_stored_summary_to_the_model(settings):
    store = Store(settings.data_dir / "history-api.db")
    llm = ScriptedLLM(["خلاصهٔ حافظه", "پاسخ با حافظه"])
    app = create_app(
        settings=settings,
        llm=llm,
        composio=FakeComposio(),
        bamyan=FakeBamyan(),
        store=store,
    )

    with TestClient(app) as client:
        conversation = store.ensure_employee_conversation("writer", "گفتگو")
        _seed(store, conversation["id"], 30)

        response = client.post(
            "/api/employees/writer/chat",
            json={"content": "خلاصهٔ کارهای قبلی را بگو", "mode": "instant"},
        )

        assert response.status_code == 200
        assert response.json()["reply"]["content"] == "پاسخ با حافظه"
        system = llm.calls[-1][0]["content"]
        assert "خلاصهٔ گفتگوی قبلی" in system
        assert "خلاصهٔ حافظه" in system
        assert llm.calls[-1][-1]["content"] == "خلاصهٔ کارهای قبلی را بگو"
