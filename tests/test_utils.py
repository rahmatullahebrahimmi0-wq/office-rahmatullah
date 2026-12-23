from __future__ import annotations

from app.utils import (
    decode_bing_url,
    extract_json_object,
    has_persian,
    html_to_text,
    safe_filename,
    truncate,
)


def test_extract_json_from_fence_with_noise():
    text = """البته، این برنامه است:
```json
{"summary": "کار", "steps": [{"agent": "wordsmith", "title": "نوشتن"}]}
```
پایان."""
    parsed = extract_json_object(text)
    assert parsed["summary"] == "کار"
    assert parsed["steps"][0]["agent"] == "wordsmith"


def test_extract_json_handles_braces_in_strings():
    parsed = extract_json_object('متن {"summary": "a } b", "steps": []}')
    assert parsed == {"summary": "a } b", "steps": []}


def test_extract_json_returns_none_for_garbage():
    assert extract_json_object("سلام، JSON ندارم") is None


def test_html_to_text_strips_scripts_and_entities():
    raw = "<html><head><script>alert(1)</script><style>x{}</style></head><body><h1>عنوان</h1><p>متن &amp; تست</p></body></html>"
    text = html_to_text(raw)
    assert "عنوان" in text
    assert "متن & تست" in text
    assert "alert" not in text


def test_decode_bing_redirect():
    url = "https://www.bing.com/ck/a?!&&u=a1aHR0cHM6Ly9leGFtcGxlLmNvbS9wYWdl&ntb=1"
    assert decode_bing_url(url) == "https://example.com/page"


def test_persian_detection_and_truncate():
    assert has_persian("سلام دنیا")
    assert not has_persian("hello")
    assert truncate("abcdef", 4) == "abc…"


def test_safe_filename():
    assert safe_filename("../../secret.txt") == "secret.txt"
    assert safe_filename("") == "file"
