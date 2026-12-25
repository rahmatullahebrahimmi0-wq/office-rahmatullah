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


def _env_list(name: str, default: str = "") -> tuple[str, ...]:
    raw = os.getenv(name, default)
    return tuple(part.strip() for part in raw.split(",") if part.strip())


@dataclass(frozen=True)
class Settings:
    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "llama-3.3-70b-versatile"
    groq_fallback_models: tuple[str, ...] = (
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b",
    )
    groq_stt_model: str = "whisper-large-v3"
    groq_voice_max_tokens: int = 700
    venice_api_key: str = ""
    venice_base_url: str = "https://api.venice.ai/api/v1"
    venice_model: str = "venice-uncensored"
    venice_fallback_models: tuple[str, ...] = (
        "venice-uncensored-1-2",
        "deepseek-v3.2",
    )
    gemini_api_key: str = ""
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    gemini_model: str = "gemini-2.5-flash"
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "z-ai/glm-5.3:free"
    llm_key_cooldown_seconds: float = 30.0
    pollinations_model: str = "openai-fast"
    pollinations_min_interval: float = 46.0
    pollinations_endpoint: str = "https://text.pollinations.ai/openai"
    pollinations_image_endpoint: str = "https://image.pollinations.ai/prompt"
    cloudflare_api_token: str = ""
    cloudflare_account_id: str = ""
    cloudflare_image_model: str = "@cf/black-forest-labs/flux-1-schnell"
    cloudflare_image_steps: int = 4
    cloudflare_base_url: str = "https://api.cloudflare.com/client/v4"
    image_provider: str = "auto"
    venice_image_model: str = "flux-2-pro"
    venice_image_safe_mode: bool = True
    mobilerun_api_key: str = ""
    mobilerun_base_url: str = "https://api.mobilerun.ai/v1"
    mobilerun_device_id: str = ""
    mobilerun_model: str = "mobilerun/mobile-agent-fast"
    mobilerun_max_steps: int = 40
    mobilerun_wait_seconds: float = 90.0
    mobilerun_power_timeout: float = 180.0
    mobilerun_power_poll: float = 3.0
    mobilerun_auto_power: bool = True
    composio_api_key: str = ""
    composio_base_url: str = "https://backend.composio.dev/api/v3"
    composio_user_id: str = ""
    github_token: str = ""
    github_owner: str = ""
    office_access_token: str = ""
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
    worker_enabled: bool = True
    worker_heartbeat_seconds: float = 15.0
    worker_recover_on_start: bool = True
    worker_max_resumes: int = 3
    employee_available_seconds: float = 900.0
    persistent_disk_path: str = ""
    video_enabled: bool = True
    video_max_scenes: int = 3
    video_scene_seconds: float = 6.0
    video_max_resumes: int = 2
    video_ffmpeg_bin: str = "ffmpeg"
    video_resolution: str = "1280x720"
    video_fps: int = 24
    video_voice: str = "fa-IR-FaridNeural"
    video_require_voice: bool = False
    video_timeout: float = 600.0
    media_worker_interval: float = 2.0
    media_worker_heartbeat_seconds: float = 15.0
    publish_enabled: bool = True
    publish_max_attempts: int = 3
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
            groq_api_key=_env("GROQ_API_KEY"),
            groq_base_url=_env("GROQ_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/"),
            groq_model=_env("GROQ_MODEL", "llama-3.3-70b-versatile"),
            groq_fallback_models=_env_list(
                "GROQ_FALLBACK_MODELS",
                "openai/gpt-oss-120b,openai/gpt-oss-20b,qwen/qwen3.8-27b",
            ),
            groq_stt_model=_env("GROQ_STT_MODEL", "whisper-large-v3"),
            groq_voice_max_tokens=_env_int("GROQ_VOICE_MAX_TOKENS", 700),
            venice_api_key=_env("VENICE_API_KEY"),
            venice_base_url=_env(
                "VENICE_BASE_URL", "https://api.venice.ai/api/v1"
            ).rstrip("/"),
            venice_model=_env("VENICE_MODEL", "venice-uncensored"),
            venice_fallback_models=_env_list(
                "VENICE_FALLBACK_MODELS", "venice-uncensored-1-2,deepseek-v3.2"
            ),
            gemini_api_key=_env("GEMINI_API_KEY"),
            gemini_base_url=_env(
                "GEMINI_BASE_URL",
                "https://generativelanguage.googleapis.com/v1beta/openai",
            ).rstrip("/"),
            gemini_model=_env("GEMINI_MODEL", "gemini-2.5-flash"),
            openrouter_api_key=_env("OPENROUTER_API_KEY"),
            openrouter_base_url=_env(
                "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"
            ).rstrip("/"),
            openrouter_model=_env("OPENROUTER_MODEL", "z-ai/glm-5.3:free"),
            llm_key_cooldown_seconds=_env_float("LLM_KEY_COOLDOWN_SECONDS", 30.0),
            pollinations_model=_env("POLLINATIONS_MODEL", "openai-fast"),
            pollinations_min_interval=_env_float("POLLINATIONS_MIN_INTERVAL", 46.0),
            pollinations_endpoint=_env(
                "POLLINATIONS_ENDPOINT", "https://text.pollinations.ai/openai"
            ),
            pollinations_image_endpoint=_env(
                "POLLINATIONS_IMAGE_ENDPOINT", "https://image.pollinations.ai/prompt"
            ),
            cloudflare_api_token=_env("CLOUDFLARE_API_TOKEN"),
            cloudflare_account_id=_env("CLOUDFLARE_ACCOUNT_ID"),
            cloudflare_image_model=_env(
                "CLOUDFLARE_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell"
            ),
            cloudflare_image_steps=_env_int("CLOUDFLARE_IMAGE_STEPS", 4),
            cloudflare_base_url=_env(
                "CLOUDFLARE_BASE_URL", "https://api.cloudflare.com/client/v4"
            ).rstrip("/"),
            image_provider=_env("IMAGE_PROVIDER", "auto").lower(),
            venice_image_model=_env("VENICE_IMAGE_MODEL", "flux-2-pro"),
            venice_image_safe_mode=_env_bool("VENICE_IMAGE_SAFE_MODE", True),
            mobilerun_api_key=_env("MOBILERUN_API_KEY"),
            mobilerun_base_url=_env(
                "MOBILERUN_BASE_URL", "https://api.mobilerun.ai/v1"
            ).rstrip("/"),
            mobilerun_device_id=_env("MOBILERUN_DEVICE_ID"),
            mobilerun_model=_env("MOBILERUN_MODEL", "mobilerun/mobile-agent-fast"),
            mobilerun_max_steps=_env_int("MOBILERUN_MAX_STEPS", 40),
            mobilerun_wait_seconds=_env_float("MOBILERUN_WAIT_SECONDS", 90.0),
            mobilerun_power_timeout=_env_float("MOBILERUN_POWER_TIMEOUT", 180.0),
            mobilerun_power_poll=_env_float("MOBILERUN_POWER_POLL", 3.0),
            mobilerun_auto_power=_env_bool("MOBILERUN_AUTO_POWER", True),
            composio_api_key=_env("COMPOSIO_API_KEY"),
            composio_base_url=_env(
                "COMPOSIO_BASE_URL", "https://backend.composio.dev/api/v3"
            ).rstrip("/"),
            composio_user_id=_env("COMPOSIO_USER_ID"),
            github_token=_env("GITHUB_TOKEN"),
            github_owner=_env("GITHUB_OWNER"),
            office_access_token=_env("OFFICE_ACCESS_TOKEN"),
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
            worker_enabled=_env_bool("OFFICE_WORKER_ENABLED", True),
            worker_heartbeat_seconds=_env_float("OFFICE_WORKER_HEARTBEAT_SECONDS", 15.0),
            worker_recover_on_start=_env_bool("OFFICE_WORKER_RECOVER_ON_START", True),
            worker_max_resumes=_env_int("OFFICE_WORKER_MAX_RESUMES", 3),
            employee_available_seconds=_env_float("OFFICE_EMPLOYEE_AVAILABLE_SECONDS", 900.0),
            persistent_disk_path=_env(
                "OFFICE_PERSISTENT_DISK_PATH", os.getenv("RENDER_DISK_PATH", "")
            ),
            video_enabled=_env_bool("OFFICE_VIDEO_ENABLED", True),
            video_max_scenes=_env_int("OFFICE_VIDEO_MAX_SCENES", 3),
            video_scene_seconds=_env_float("OFFICE_VIDEO_SCENE_SECONDS", 6.0),
            video_max_resumes=_env_int("OFFICE_VIDEO_MAX_RESUMES", 2),
            video_ffmpeg_bin=_env("OFFICE_VIDEO_FFMPEG_BIN", "ffmpeg"),
            video_resolution=_env("OFFICE_VIDEO_RESOLUTION", "1280x720"),
            video_fps=_env_int("OFFICE_VIDEO_FPS", 24),
            video_voice=_env("OFFICE_VIDEO_VOICE", "fa-IR-FaridNeural"),
            video_require_voice=_env_bool("OFFICE_VIDEO_REQUIRE_VOICE", False),
            video_timeout=_env_float("OFFICE_VIDEO_TIMEOUT", 600.0),
            media_worker_interval=_env_float("OFFICE_MEDIA_WORKER_INTERVAL", 2.0),
            media_worker_heartbeat_seconds=_env_float(
                "OFFICE_MEDIA_WORKER_HEARTBEAT_SECONDS", 15.0
            ),
            publish_enabled=_env_bool("OFFICE_PUBLISH_ENABLED", True),
            publish_max_attempts=_env_int("OFFICE_PUBLISH_MAX_ATTEMPTS", 3),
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
    def groq_endpoint(self) -> str:
        return f"{self.groq_base_url}/chat/completions"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "office.db"

    @property
    def workspace_dir(self) -> Path:
        return self.data_dir / "workspace"

    @property
    def videos_dir(self) -> Path:
        return self.data_dir / "videos"

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        self.videos_dir.mkdir(parents=True, exist_ok=True)
