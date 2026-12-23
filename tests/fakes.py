"""Test helpers: deterministic fakes for external services."""
from __future__ import annotations

from typing import Any

from app.composio_client import ComposioError
from app.llm import LLMReply, Transcription


class ScriptedLLM:
    def __init__(self, replies: list[str]):
        self.replies = list(replies)
        self.calls: list[list[dict[str, str]]] = []

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.6,
        max_tokens: int = 1400,
        providers: list[str] | None = None,
    ) -> LLMReply:
        self.calls.append(messages)
        index = min(len(self.calls) - 1, len(self.replies) - 1)
        return LLMReply(
            text=self.replies[index],
            provider="fake",
            model="fake-model",
            latency_ms=1,
        )

    def status(self) -> dict[str, Any]:
        return {
            "provider": "fake",
            "model": "fake-model",
            "openrouter_configured": False,
            "openrouter_model": "",
            "pollinations_model": "fake-model",
            "last_used": None,
        }

    async def transcribe(
        self,
        audio: bytes,
        filename: str = "voice.webm",
        language: str = "fa",
        content_type: str = "audio/webm",
    ) -> Transcription:
        self.transcribed = (audio, filename, language)
        return Transcription(text="سلام مدیر", model="whisper-large-v3", latency_ms=120)

    async def aclose(self) -> None:
        return None


class FakeComposio:
    def __init__(
        self,
        *,
        execute_data: Any = None,
        execute_error: ComposioError | None = None,
        connected: bool = True,
        execution_available: bool | None = True,
    ):
        self.execute_data = execute_data or {"files": []}
        self.execute_error = execute_error
        self.connected = connected
        self.execution_available = execution_available
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    async def execute(self, toolkit: str, slug: str, arguments: dict[str, Any]) -> Any:
        self.calls.append((toolkit, slug, arguments))
        if self.execute_error:
            raise self.execute_error
        return self.execute_data

    async def status(self, force: bool = False) -> dict[str, Any]:
        connections = {}
        for slug, label in (
            ("googledrive", "گوگل درایو"),
            ("gmail", "جیمیل"),
            ("telegram", "تلگرام"),
        ):
            connections[slug] = {
                "toolkit": slug,
                "label": label,
                "connected": self.connected,
                "status": "ACTIVE" if self.connected else "",
                "account_id": "ca_test" if self.connected else "",
            }
        return {
            "configured": True,
            "reachable": True,
            "execution_available": self.execution_available,
            "user_id": "test-user",
            "connections": connections,
            "connected_toolkits": ["googledrive", "gmail", "telegram"] if self.connected else [],
            "hint": "" if self.execution_available else "کلید Composio مجوز tool_execution ندارد.",
            "dashboard_url": "https://dashboard.composio.dev",
        }

    async def link(self, toolkit: str, callback_url: str = "") -> dict[str, Any]:
        raise ComposioError(
            "کلید Composio فقط اجازهٔ خواندن حساب‌های متصل را دارد.",
            status=403,
            code="permission",
            hint="دسترسی connected_accounts را در داشبورد Composio روی write بگذارید.",
        )

    async def aclose(self) -> None:
        return None


class FakeBamyan:
    def __init__(self, reachable: bool = True):
        self.reachable = reachable

    async def status(self, force: bool = False) -> dict[str, Any]:
        return {
            "configured": True,
            "reachable": self.reachable,
            "base_url": "https://bamyancinema.onrender.com",
            "version": "2.6.0",
            "projects": 3,
            "queue": 1,
            "targets": ["youtube", "gdrive", "telegram"],
            "error": "" if self.reachable else "offline",
        }

    async def aclose(self) -> None:
        return None

