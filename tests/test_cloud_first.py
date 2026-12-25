"""§22.1/§22.2/§22.5 — cloud-first guards: no keys in the browser, heavy work queued."""
from __future__ import annotations

import dataclasses
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.llm import LLMClient
from app.main import create_app
from tests.fakes import FakeBamyan, FakeComposio, FakeImages

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"
SCRIPTS = ROOT / "scripts"
WORKFLOWS = ROOT / ".github" / "workflows"

PROVIDER_HOSTS = (
    "api.groq.com",
    "api.venice.ai",
    "generativelanguage.googleapis.com",
    "openrouter.ai/api",
    "image.pollinations.ai",
    "api.cloudflare.com",
)
KEY_PATTERNS = (
    re.compile(r"gsk_[A-Za-z0-9]{8,}"),
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._-]{10,}"),
)
SECRETS = (
    "gsk_unit_test_secret_value_1234567890",
    "venice_unit_test_secret_value_1234567890",
    "gemini_unit_test_secret_value_1234567890",
    "openrouter_unit_test_secret_value_1234567890",
)


def _browser_files() -> list[Path]:
    return sorted([*STATIC.rglob("*.js"), *STATIC.rglob("*.html")])


@pytest.fixture
def cloud_client(settings):
    secured = dataclasses.replace(
        settings,
        venice_api_key=SECRETS[1],
        gemini_api_key=SECRETS[2],
        openrouter_api_key=SECRETS[3],
    )
    app = create_app(
        settings=secured,
        llm=LLMClient(secured),
        composio=FakeComposio(),
        bamyan=FakeBamyan(),
        images=FakeImages(),
    )
    with TestClient(app) as test_client:
        yield test_client


def test_browser_code_never_calls_providers_directly():
    offenders: list[str] = []
    for path in _browser_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        for host in PROVIDER_HOSTS:
            if host in text:
                offenders.append(f"{path.name}: {host}")
    assert offenders == []


def test_browser_code_has_no_api_keys_or_bearer_tokens():
    offenders: list[str] = []
    for path in _browser_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in KEY_PATTERNS:
            if pattern.search(text):
                offenders.append(f"{path.name}: {pattern.pattern}")
        if re.search(r"API_KEY\s*[:=]\s*['\"][^'\"]{6,}", text):
            offenders.append(f"{path.name}: hardcoded API_KEY")
    assert offenders == []


def test_status_endpoint_reports_configuration_not_secrets(cloud_client, settings):
    payload = cloud_client.get("/api/status").text
    for secret in SECRETS:
        assert secret not in payload

    status = cloud_client.get("/api/status").json()
    assert status["images"]["queue"]["mode"] == "cloud-queue"

    with_groq = dataclasses.replace(settings, groq_api_key=SECRETS[0])
    groq_status = json.dumps(LLMClient(with_groq).status(), ensure_ascii=False)
    assert SECRETS[0] not in groq_status


def test_assets_workflow_compresses_webp_at_1024():
    workflow = (WORKFLOWS / "assets.yml").read_text(encoding="utf-8")
    assert "--texture-compress webp" in workflow
    assert 'default: "1024"' in workflow
    assert "gltf-transform" in workflow
    assert "upload-artifact" in workflow
    assert "512|1024|2048" in workflow


def test_heartbeat_workflow_is_scheduled_every_ten_minutes():
    workflow = (WORKFLOWS / "heartbeat.yml").read_text(encoding="utf-8")
    assert 'cron: "*/10 * * * *"' in workflow
    assert "OFFICE_URL" in workflow


def test_gen_companions_is_sfw_and_writes_to_ignored_folder():
    script = (SCRIPTS / "gen_companions.sh").read_text(encoding="utf-8")
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "static/lounge/raw" in script
    assert "static/lounge/raw/" in gitignore
    assert "safe_mode" in script
    for blocked in ("nude", "nsfw", "برهنه"):
        assert blocked in script
    assert "VENICE_API_KEY" in script
    assert not re.search(r"VENICE_API_KEY=[\"']?[A-Za-z0-9]", script)


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash محلی نصب نیست")
def test_gen_companions_dry_run_is_sfw_and_refuses_explicit_requests():
    script = SCRIPTS / "gen_companions.sh"
    dry = subprocess.run(
        ["bash", str(script), "--dry-run", "portrait", "lina"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert dry.returncode == 0, dry.stderr
    assert "modest formal business attire" in dry.stdout

    blocked = subprocess.run(
        ["bash", str(script), "--dry-run", "nude", "lina"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert blocked.returncode != 0
    assert "غیرمجاز" in blocked.stderr
    assert "modest formal business attire" not in blocked.stdout


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash محلی نصب نیست")
def test_gen_companions_supports_free_provider_and_rejects_unknown():
    script = SCRIPTS / "gen_companions.sh"
    free = subprocess.run(
        ["bash", str(script), "--provider", "pollinations", "--dry-run", "portrait", "lina"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert free.returncode == 0, free.stderr
    assert "کلید لازم نیست" in free.stdout

    unknown = subprocess.run(
        ["bash", str(script), "--provider", "evil", "--dry-run", "portrait", "lina"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert unknown.returncode != 0
    assert "سرویس نامعتبر" in unknown.stderr


def test_video_and_image_batches_are_queued_not_inline(cloud_client):
    response = cloud_client.post(
        "/api/videos", json={"prompt": "یک ویدیوی کوتاه دربارهٔ دریا و ماهیگیری"}
    )
    assert response.status_code == 202
    assert response.json()["job"]["status"] in {"queued", "running"}

    batch = cloud_client.post("/api/images/batch", json={"prompts": ["پرترهٔ اداری"]})
    assert batch.status_code == 202
    assert batch.json()["job"]["status"] in {"queued", "running", "completed"}
