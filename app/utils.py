from __future__ import annotations

import base64
import html
import json
import re
import urllib.parse
import uuid
from datetime import datetime, timezone
from typing import Any

_WS_RE = re.compile(r"[ \t\r\f\v]+")
_NEWLINES_RE = re.compile(r"\n{3,}")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str = "") -> str:
    raw = uuid.uuid4().hex[:12]
    return f"{prefix}{raw}" if prefix else raw


def truncate(text: str, limit: int) -> str:
    text = text or ""
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def has_persian(text: str) -> bool:
    return bool(re.search(r"[\u0600-\u06FF]", text or ""))


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Best-effort extraction of the first JSON object from an LLM reply."""
    if not text:
        return None

    candidates: list[str] = []
    fenced = re.findall(r"```(?:json)?\s*(.*?)```", text, flags=re.S | re.I)
    candidates.extend(block.strip() for block in fenced)
    stripped = text.strip()
    candidates.append(stripped)

    start = stripped.find("{")
    if start != -1:
        depth = 0
        in_string = False
        escape = False
        for idx in range(start, len(stripped)):
            char = stripped[idx]
            if in_string:
                if escape:
                    escape = False
                elif char == "\\":
                    escape = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    candidates.append(stripped[start : idx + 1])
                    break

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def html_to_text(raw: str) -> str:
    text = re.sub(r"(?is)<(script|style|noscript|svg|iframe)[^>]*>.*?</\1>", " ", raw or "")
    text = re.sub(r"(?s)<!--.*?-->", " ", text)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</(p|div|li|h[1-6]|tr|section|article)>", "\n", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = html.unescape(text)
    text = _WS_RE.sub(" ", text)
    text = "\n".join(line.strip() for line in text.splitlines())
    return _NEWLINES_RE.sub("\n\n", text).strip()


def decode_bing_url(url: str) -> str:
    if not url:
        return ""
    url = html.unescape(url)
    parsed = urllib.parse.urlparse(url)
    if "bing.com" not in parsed.netloc:
        return url
    value = urllib.parse.parse_qs(parsed.query).get("u", [""])[0]
    if value.startswith("a1"):
        encoded = value[2:]
        encoded += "=" * (-len(encoded) % 4)
        try:
            return base64.urlsafe_b64decode(encoded).decode("utf-8", "replace")
        except Exception:
            return url
    return url


_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._\u0600-\u06FF-]+")


def safe_filename(name: str, fallback: str = "file") -> str:
    name = (name or "").strip().replace("\\", "/").split("/")[-1]
    name = _SAFE_NAME_RE.sub("-", name).strip(".-")
    return name or fallback
