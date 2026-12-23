from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on", "بله", "فعال"}


@dataclass(frozen=True)
class Settings:
    openrouter_api_key: str = ""
    openrouter_model: str = "z-ai/glm-5.3:free"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    groq_endpoint: str = "https://api.groq.com/openai/v1/chat/completions"
    pollinations_model: str = "openai-fast"
    pollinations_min_interval: float = 46.0
    pollinations_endpoint: str = "https://text.pollinations.ai/openai"
    pollinations_image_endpoint: str = "https://image.pollinations.ai/prompt"
    composio_api_key: str = ""
    composio_base_url: str = "https://backend.composio.dev/api/v3"
    composio_user_id: str = ""
    github_token: str = ""
    github_owner: str = ""
    bamyan_api_url: str = "https://bamyancinema.onrender.com"
    bamyan_api_key: str = ""
    bamyan_timeout: float = 90.0
    schedule_timezone: str = "Asia/Tehran"
    facebook_page_id: str = ""
    telegram_chat_id: str = ""
    youtube_privacy: str = "unlisted"
    drive_archive_folder_id: str = ""
    data_dir: Path = BASE_DIR / "data"
    request_timeout: float = 120.0
    max_steps: int = 8
    max_tool_rounds: int = 1
    server_port: int = 12000
    self_heal_enabled: bool = True
    self_heal_auto_fix: bool = True
    self_heal_auto_push: bool = True
    self_heal_restart: bool = False
    self_heal_repo_dir: Path = BASE_DIR
    self_heal_remote: str = "origin"
    self_heal_branch: str = "main"
    self_heal_test_timeout: float = 180.0
    self_heal_max_files: int = 6
    self_heal_max_attempts: int = 2

    @classmethod
    def load(cls) -> "Settings":
        return cls(
            openrouter_api_key=_env("OPENROUTER_API_KEY"),
            openrouter_model=_env("OPENROUTER_MODEL", "z-ai/glm-5.3:free"),
            groq_api_key=_env("GROQ_API_KEY"),
            groq_model=_env("GROQ_MODEL", "llama-3.3-70b-versatile"),
            groq_endpoint=_env(
                "GROQ_ENDPOINT", "https://api.groq.com/openai/v1/chat/completions"
            ),
            pollinations_model=_env("POLLINATIONS_MODEL", "openai-fast"),
            pollinations_min_interval=_env_float("POLLINATIONS_MIN_INTERVAL", 46.0),
            pollinations_endpoint=_env(
                "POLLINATIONS_ENDPOINT", "https://text.pollinations.ai/openai"
            ),
            pollinations_image_endpoint=_env(
                "POLLINATIONS_IMAGE_ENDPOINT", "https://image.pollinations.ai/prompt"
            ),
            composio_api_key=_env("COMPOSIO_API_KEY"),
            composio_base_url=_env(
                "COMPOSIO_BASE_URL", "https://backend.composio.dev/api/v3"
            ).rstrip("/"),
            composio_user_id=_env("COMPOSIO_USER_ID"),
            github_token=_env("GITHUB_TOKEN"),
            github_owner=_env("GITHUB_OWNER"),
            bamyan_api_url=_env(
                "BAMYAN_API_URL", "https://bamyancinema.onrender.com"
            ).rstrip("/"),
            bamyan_api_key=_env("BAMYAN_API_KEY"),
            bamyan_timeout=_env_float("BAMYAN_TIMEOUT", 90.0),
            schedule_timezone=_env("SCHEDULE_TIMEZONE", "Asia/Tehran"),
            facebook_page_id=_env("FACEBOOK_PAGE_ID"),
            telegram_chat_id=_env("TELEGRAM_CHAT_ID"),
            youtube_privacy=_env("YOUTUBE_PRIVACY", "unlisted"),
            drive_archive_folder_id=_env("DRIVE_ARCHIVE_FOLDER_ID"),
            data_dir=Path(_env("OFFICE_DATA_DIR", str(BASE_DIR / "data"))).expanduser(),
            request_timeout=_env_float("REQUEST_TIMEOUT", 120.0),
            max_steps=_env_int("OFFICE_MAX_STEPS", 8),
            server_port=_env_int("PORT", 12000),
            self_heal_enabled=_env_bool("OFFICE_SELF_HEAL_ENABLED", True),
            self_heal_auto_fix=_env_bool("OFFICE_SELF_HEAL_AUTO_FIX", True),
            self_heal_auto_push=_env_bool("OFFICE_SELF_HEAL_AUTO_PUSH", True),
            self_heal_restart=_env_bool("OFFICE_SELF_HEAL_RESTART", False),
            self_heal_repo_dir=Path(
                _env("OFFICE_SELF_HEAL_REPO_DIR", str(BASE_DIR))
            ).expanduser(),
            self_heal_remote=_env("OFFICE_SELF_HEAL_REMOTE", "origin"),
            self_heal_branch=_env("OFFICE_SELF_HEAL_BRANCH", "main"),
            self_heal_test_timeout=_env_float("OFFICE_SELF_HEAL_TEST_TIMEOUT", 180.0),
            self_heal_max_files=_env_int("OFFICE_SELF_HEAL_MAX_FILES", 6),
            self_heal_max_attempts=_env_int("OFFICE_SELF_HEAL_MAX_ATTEMPTS", 2),
        )

    @property
    def db_path(self) -> Path:
        return self.data_dir / "office.db"

    @property
    def workspace_dir(self) -> Path:
        return self.data_dir / "workspace"

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
