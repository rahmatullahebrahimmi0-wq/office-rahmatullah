"""§22.3/§22.4 — mobile rendering policy, executed against the real JS module."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

POLICY_FILE = Path(__file__).resolve().parents[1] / "static" / "render-policy.js"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="node محلی نصب نیست")

S22_UA = (
    "Mozilla/5.0 (Linux; Android 14; SM-S901B) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/121.0 Mobile Safari/537.36"
)
IPHONE_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1"
)
DESKTOP_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/121.0 Safari/537.36"
)

HARNESS = """
const policy = require(process.argv[1]);
const input = JSON.parse(process.argv[2]);
const resolved = policy.resolveRenderPolicy(input);
const out = {
  policy: resolved,
  clamp4096: policy.clampTextureSize(4096, resolved),
  clamp512: policy.clampTextureSize(512, resolved),
  clampJunk: policy.clampTextureSize("nonsense", resolved),
  pixelRatio3: policy.clampPixelRatio(3, resolved),
  noInput: policy.resolveRenderPolicy(),
  noInputClamp: policy.clampTextureSize(4096, policy.resolveRenderPolicy()),
};
process.stdout.write(JSON.stringify(out));
"""


def run_policy(**kwargs) -> dict:
    result = subprocess.run(
        [NODE, "-e", HARNESS, str(POLICY_FILE), json.dumps(kwargs)],
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    return json.loads(result.stdout)


def test_galaxy_s22_is_locked_to_thirty_fps_and_1024_textures():
    out = run_policy(userAgent=S22_UA, devicePixelRatio=3, screenWidth=360, maxTouchPoints=5)
    policy = out["policy"]
    assert policy["device"] == "samsung-galaxy-s22"
    assert policy["tier"] == "mobile"
    assert policy["maxFps"] == 30
    assert policy["lockedFps"] == 30
    assert policy["maxTextureSize"] == 1024
    assert policy["lodTextureSize"] == 512
    assert policy["pixelRatio"] == 2
    assert out["clamp4096"] == 1024
    assert out["clamp512"] == 512
    assert out["pixelRatio3"] == 2


def test_iphone_and_android_get_mobile_budget():
    for ua in (IPHONE_UA, "Mozilla/5.0 (Linux; Android 13; Pixel 7) Mobile Safari/537.36"):
        policy = run_policy(userAgent=ua, devicePixelRatio=3, screenWidth=390)["policy"]
        assert policy["tier"] == "mobile"
        assert policy["maxFps"] == 30
        assert policy["maxTextureSize"] == 1024
        assert policy["shadows"] is False


def test_desktop_gets_2048_ceiling_but_never_4096():
    out = run_policy(userAgent=DESKTOP_UA, devicePixelRatio=1, screenWidth=1920, quality="high")
    policy = out["policy"]
    assert policy["tier"] == "desktop"
    assert policy["maxTextureSize"] == 2048
    assert policy["maxFps"] <= 60
    assert out["clamp4096"] == 2048
    assert out["clampJunk"] == 64


def test_narrow_touch_device_without_mobile_user_agent_is_mobile():
    policy = run_policy(
        userAgent=DESKTOP_UA, devicePixelRatio=2, screenWidth=760, maxTouchPoints=5
    )["policy"]
    assert policy["tier"] == "mobile"
    assert policy["maxTextureSize"] == 1024


def test_policy_survives_missing_input():
    out = run_policy()
    assert out["noInput"]["maxFps"] == 30
    assert out["noInput"]["maxTextureSize"] == 2048
    assert out["noInput"]["pixelRatio"] == 1
    assert out["noInputClamp"] == 2048


def test_frontend_uses_the_shared_policy():
    app_js = (POLICY_FILE.parent / "app.js").read_text(encoding="utf-8")
    html = (POLICY_FILE.parent / "index.html").read_text(encoding="utf-8")
    service_worker = (POLICY_FILE.parent / "sw.js").read_text(encoding="utf-8")
    assert "OfficeRenderPolicy" in app_js
    assert "clampPixelRatio(" in app_js
    assert "guardTextureSize(" in app_js
    assert "render-policy.js" in html
    assert html.index("render-policy.js") < html.index("/static/app.js")
    assert "/static/render-policy.js" in service_worker
