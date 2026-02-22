"""
Configuration facade: exposes Settings as module-level names for backward compatibility.
Single source of truth: neuroreel.core.config.Settings.
"""

from neuroreel.core.config import get_settings

_s = get_settings()
_s.ensure_output_dirs()

# Paths
BASE_DIR = _s.base_dir
OUTPUT_DIR = _s.output_dir
TEMP_DIR = _s.temp_dir

# Video
VIDEO_WIDTH = _s.video_width
VIDEO_HEIGHT = _s.video_height
VIDEO_FPS = _s.video_fps
VIDEO_MAX_DURATION_SEC = _s.video_max_duration_sec
VIDEO_CODEC = _s.video_codec
VIDEO_CRF = _s.video_crf
VIDEO_PRESET = _s.video_preset

# API keys
OPENROUTER_API_KEY = _s.openrouter_api_key
OPENROUTER_BASE_URL = _s.openrouter_base_url
OPENROUTER_MODEL = _s.openrouter_model
HUGGINGFACE_API_KEY = _s.huggingface_api_key
HF_IMAGE_MODEL = _s.hf_image_model
HF_INFERENCE_ENDPOINT = None  # reserved
COQUI_TTS_API_URL = _s.coqui_tts_api_url
COQUI_VOICE = _s.coqui_voice
PIXABAY_API_KEY = _s.pixabay_api_key
YOUTUBE_CLIENT_SECRETS_FILE = _s.youtube_client_secrets_file
YOUTUBE_CREDENTIALS_JSON = _s.youtube_credentials_json

# Pipeline
IDEA_COUNT = _s.idea_count
SCRIPT_TARGET_SEC = _s.script_target_sec
MAX_RETRIES = _s.max_retries
RETRY_DELAY_SEC = _s.retry_delay_sec

# Dashboard
DASHBOARD_HOST = _s.dashboard_host
DASHBOARD_PORT = _s.dashboard_port

# Scheduler
CRON_SCHEDULE = _s.cron_schedule
