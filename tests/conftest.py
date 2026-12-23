from __future__ import annotations

import base64

import pytest

from app.config import Settings


@pytest.fixture
def settings(tmp_path) -> Settings:
    resolved = Settings(
        openrouter_api_key="",
        openrouter_model="test/free",
        pollinations_model="openai-fast",
        pollinations_min_interval=0.0,
        composio_api_key="test-composio-key",
        composio_user_id="",
        data_dir=tmp_path / "data",
        request_timeout=20.0,
        max_steps=4,
    )
    resolved.ensure_dirs()
    return resolved


def bing_redirect(url: str) -> str:
    encoded = base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")
    return f"https://www.bing.com/ck/a?!&&u=a1{encoded}&ntb=1"


def bing_html(results: list[dict[str, str]]) -> str:
    blocks = []
    for item in results:
        blocks.append(
            f"""
            <li class="b_algo">
              <h2><a href="{bing_redirect(item['url'])}">{item['title']}</a></h2>
              <div class="b_caption"><p>{item['snippet']}</p></div>
            </li>
            """
        )
    return f"<html><body><ol>{''.join(blocks)}</ol></body></html>"
