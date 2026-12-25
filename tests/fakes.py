"""Test helpers: deterministic fakes for external services."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from app.composio_client import ComposioError, Connection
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

    async def stream(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.6,
        max_tokens: int = 1400,
        providers: list[str] | None = None,
    ):
        reply = await self.complete(
            messages, temperature=temperature, max_tokens=max_tokens, providers=providers
        )
        self.last_used = (reply.provider, reply.model)
        for index in range(0, len(reply.text), 7):
            yield reply.text[index:index + 7]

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

    @property
    def configured(self) -> bool:
        return True

    async def get_connection(self, toolkit: str) -> Connection | None:
        if not self.connected:
            return None
        return Connection(
            toolkit=toolkit, account_id="ca_test", status="ACTIVE", user_id="test-user"
        )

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


class FakeImages:
    """Deterministic stand-in for ImageStudio; records every generate call."""

    def __init__(self, *, fail_on: set[int] | None = None, content: bytes = b"\x89PNG\r\n\x1a\nfake"):
        self.fail_on = fail_on or set()
        self.content = content
        self.calls: list[tuple[str, int, int]] = []

    async def generate(self, prompt: str, width: int = 1024, height: int = 1024):
        index = len(self.calls)
        self.calls.append((prompt, width, height))
        if index in self.fail_on:
            raise RuntimeError("provider rejected this prompt")
        return SimpleNamespace(
            content=self.content + str(index).encode(),
            content_type="image/png",
            provider="fake",
            model="fake-image",
            prompt=prompt,
        )

    async def check(self, force: bool = False) -> dict[str, Any]:
        return {
            "configured": True,
            "provider": "fake",
            "preferred": "fake",
            "cloudflare_model": "",
            "cloudflare_available": False,
            "fallback": "pollinations",
            "last_error": "",
            "ok": True,
        }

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


class FakeMobile:
    def __init__(self, *, run_error: Exception | None = None, power_error: Exception | None = None):
        self.run_error = run_error
        self.power_error = power_error
        self.calls: list[tuple[str, str]] = []
        self.powered = False

    async def power_on(self, device_id: str = "") -> dict[str, Any]:
        self.calls.append(("power_on", device_id))
        if self.power_error:
            raise self.power_error
        self.powered = True
        return {
            "device_id": device_id or "dev_test",
            "name": "Pixel Test",
            "state": "ready",
            "action": "started",
            "message": "گوشی آزمایشی روشن شد.",
            "waited": 0.0,
        }

    async def power_off(self, device_id: str = "") -> dict[str, Any]:
        self.calls.append(("power_off", device_id))
        self.powered = False
        return {
            "device_id": device_id,
            "name": "Pixel Test",
            "state": "stopped",
            "action": "stopped",
            "message": "گوشی آزمایشی خاموش شد.",
            "waited": 0.0,
        }

    async def run_task(self, task: str, *, device_id: str = "", **_kwargs: Any) -> dict[str, Any]:
        self.calls.append(("run_task", device_id))
        if self.run_error:
            raise self.run_error
        return {
            "id": "task_test",
            "device_id": device_id,
            "status": "completed",
            "succeeded": True,
            "output": "کار آزمایشی انجام شد.",
            "message": "done",
            "waited": 0.0,
        }

    async def list_devices(self) -> list[dict[str, Any]]:
        return [{"id": "dev_test", "name": "Pixel Test", "platform": "android", "status": "ready"}]

    async def aclose(self) -> None:
        return None
