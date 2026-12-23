from __future__ import annotations

import json

import httpx
import pytest

from app.composio_client import ComposioClient, ComposioError


def _accounts() -> dict:
    return {
        "items": [
            {
                "id": "ca_drive",
                "toolkit": {"slug": "googledrive"},
                "status": "ACTIVE",
                "user_id": "user-123",
                "authScheme": "OAUTH2",
            }
        ]
    }


def _client(settings, handler) -> ComposioClient:
    return ComposioClient(
        settings,
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )


@pytest.mark.asyncio
async def test_connections_are_parsed(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/connected_accounts")
        return httpx.Response(200, json=_accounts())

    composio = _client(settings, handler)
    connections = await composio.get_connections()

    assert connections["googledrive"].connected
    assert connections["googledrive"].account_id == "ca_drive"
    assert await composio.resolve_user_id() == "user-123"


@pytest.mark.asyncio
async def test_missing_connection_is_reported_in_persian(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_accounts())

    composio = _client(settings, handler)

    with pytest.raises(ComposioError) as excinfo:
        await composio.execute("gmail", "GMAIL_SEND_EMAIL", {"to": "a@b.c"})

    assert excinfo.value.code == "not_connected"
    assert "جیمیل" in excinfo.value.message


@pytest.mark.asyncio
async def test_tool_execution_permission_error_is_explained(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/connected_accounts"):
            return httpx.Response(200, json=_accounts())
        return httpx.Response(
            403,
            json={
                "error": {
                    "message": "This API key does not have the permissions required for POST ... "
                    'This route requires "tool_execution" write access',
                    "code": 812,
                    "slug": "APIKey_InsufficientPermissions",
                }
            },
        )

    composio = _client(settings, handler)
    with pytest.raises(ComposioError) as excinfo:
        await composio.execute("googledrive", "GOOGLEDRIVE_LIST_FILES", {"pageSize": 3})

    assert excinfo.value.code == "permission"
    assert "tool_execution" in excinfo.value.message
    assert "dashboard.composio.dev" in excinfo.value.hint
    assert composio.execution_available is False


@pytest.mark.asyncio
async def test_execute_returns_data_and_uses_connected_account(settings):
    captured: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/connected_accounts"):
            return httpx.Response(200, json=_accounts())
        captured.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={"successful": True, "error": None, "data": {"files": [{"id": "f1"}]}},
        )

    composio = _client(settings, handler)
    result = await composio.execute("googledrive", "GOOGLEDRIVE_LIST_FILES", {"pageSize": 1})

    assert result == {"files": [{"id": "f1"}]}
    assert captured[0]["connected_account_id"] == "ca_drive"
    assert captured[0]["user_id"] == "user-123"
    assert composio.execution_available is True


@pytest.mark.asyncio
async def test_status_probes_permission_and_exposes_connections(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/connected_accounts"):
            return httpx.Response(200, json=_accounts())
        return httpx.Response(
            403,
            json={
                "error": {
                    "message": 'requires "tool_execution" write access',
                    "code": 812,
                    "slug": "APIKey_InsufficientPermissions",
                }
            },
        )

    composio = _client(settings, handler)
    status = await composio.status()

    assert status["reachable"] is True
    assert status["execution_available"] is False
    assert status["connections"]["googledrive"]["connected"] is True
    assert "tool_execution" in status["hint"]


@pytest.mark.asyncio
async def test_link_permission_error(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/connected_accounts"):
            return httpx.Response(200, json=_accounts())
        return httpx.Response(
            403,
            json={
                "error": {
                    "message": 'requires "connected_accounts" write access',
                    "code": 812,
                    "slug": "APIKey_InsufficientPermissions",
                }
            },
        )

    composio = _client(settings, handler)
    with pytest.raises(ComposioError) as excinfo:
        await composio.link("gmail")

    assert excinfo.value.code == "permission"


@pytest.mark.asyncio
async def test_missing_api_key_is_reported(settings):
    from dataclasses import replace

    composio = ComposioClient(replace(settings, composio_api_key=""))
    status = await composio.status()
    assert status["configured"] is False
    assert "COMPOSIO_API_KEY" in status["hint"]
