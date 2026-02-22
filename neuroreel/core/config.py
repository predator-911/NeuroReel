"""
Validated configuration loaded once at startup.
No side effects (e.g. mkdir) at import; paths are created on first use.
"""

import os
from pathlib import Path
from typing import Optional

# Lazy singleton
_settings: Optional["Settings"] = None


def _parse_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _parse_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


class Settings:
    """Immutable settings; validate once, use everywhere."""

    __slots__ = (
        "base_dir",
        "output_dir",
        "temp_dir",
        "video_width",
        "video_height",
        "video_fps",
        "video_max_duration_sec",
        "video_codec",
        "video_crf",
        "video_preset",
        "openrouter_api_key",
        "openrouter_base_url",
        "openrouter_model",
        "huggingface_api_key",
        "hf_image_model",
        "coqui_tts_api_url",
        "coqui_voice",
        "pixabay_api_key",
        "youtube_client_secrets_file",
        "youtube_credentials_json",
        "idea_count",
        "script_target_sec",
        "max_retries",
        "retry_delay_sec",
        "dashboard_host",
        "dashboard_port",
        "scheduler_interval_hours",
        "cron_schedule",
    )

    def __init__(self) -> None:
        self.base_dir = Path(__file__).resolve().parent.parent
        self.output_dir = Path(os.getenv("NEUROREEL_OUTPUT_DIR", str(self.base_dir / "output")))
        self.temp_dir = self.output_dir / "temp"

        self.video_width = 1080
        self.video_height = 1920
        self.video_fps = 30
        self.video_max_duration_sec = 60
        self.video_codec = "libx264"
        self.video_crf = 23
        self.video_preset = "medium"

        self.openrouter_api_key = os.getenv("OPENROUTER_API_KEY") or None
        self.openrouter_base_url = (os.getenv("OPENROUTER_BASE_URL") or "https://openrouter.ai/api/v1").rstrip("/")
        self.openrouter_model = os.getenv("OPENROUTER_MODEL") or "google/gemma-2-9b-it:free"

        self.huggingface_api_key = os.getenv("HUGGINGFACE_API_KEY") or None
        self.hf_image_model = os.getenv("HF_IMAGE_MODEL") or "stabilityai/stable-diffusion-xl-base-1.0"

        self.coqui_tts_api_url = os.getenv("COQUI_TTS_API_URL") or None
        self.coqui_voice = os.getenv("COQUI_VOICE") or "en_US-libritts-high"

        self.pixabay_api_key = os.getenv("PIXABAY_API_KEY") or None

        self.youtube_client_secrets_file = os.getenv("YOUTUBE_CLIENT_SECRETS_FILE") or None
        self.youtube_credentials_json = os.getenv("YOUTUBE_CREDENTIALS_JSON") or None

        self.idea_count = _parse_int("IDEA_COUNT", 5)
        self.script_target_sec = (30, 60)
        self.max_retries = _parse_int("MAX_RETRIES", 3)
        self.retry_delay_sec = _parse_float("RETRY_DELAY_SEC", 2.0)

        self.dashboard_host = os.getenv("DASHBOARD_HOST") or "0.0.0.0"
        self.dashboard_port = _parse_int("DASHBOARD_PORT", 8000)
        self.scheduler_interval_hours = _parse_float("SCHEDULER_INTERVAL_HOURS", 6.0)
        self.cron_schedule = os.getenv("CRON_SCHEDULE", "0 */6 * * *")

    def ensure_output_dirs(self) -> None:
        """Create output and temp dirs; no-op on permission error."""
        try:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            self.temp_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass

    @property
    def runs_index_path(self) -> Path:
        return self.output_dir / "runs.json"

    @property
    def log_dir(self) -> Path:
        return self.output_dir / "logs"

    @property
    def pipeline_log_path(self) -> Path:
        return self.log_dir / "pipeline.log"


def get_settings() -> Settings:
    """Return singleton settings; safe to call from any module."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
