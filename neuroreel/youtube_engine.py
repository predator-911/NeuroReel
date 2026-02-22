"""
YouTube Engine: uploads final MP4 to YouTube automatically using Data API v3.
Uses OAuth2 credentials (JSON file or env); no manual trigger.
"""

from pathlib import Path
from typing import Optional

from neuroreel.utils import get_logger

logger = get_logger("youtube_engine")


def _get_credentials_path() -> Optional[Path]:
    """Resolve YouTube credentials from env (file path or JSON string)."""
    from neuroreel.config import YOUTUBE_CLIENT_SECRETS_FILE, YOUTUBE_CREDENTIALS_JSON

    if YOUTUBE_CLIENT_SECRETS_FILE and Path(YOUTUBE_CLIENT_SECRETS_FILE).exists():
        return Path(YOUTUBE_CLIENT_SECRETS_FILE)
    if YOUTUBE_CREDENTIALS_JSON:
        if YOUTUBE_CREDENTIALS_JSON.endswith(".json") and Path(YOUTUBE_CREDENTIALS_JSON).exists():
            return Path(YOUTUBE_CREDENTIALS_JSON)
    return None


def _get_token_dir() -> Path:
    """Token stored in output dir but not under video run_id (avoids leaking with per-run assets)."""
    from neuroreel.config import OUTPUT_DIR
    return OUTPUT_DIR


def upload_to_youtube(
    video_path: Path,
    title: str,
    description: str = "",
    category_id: str = "28",  # Science & Technology
    tags: Optional[list[str]] = None,
    privacy: str = "public",
) -> Optional[str]:
    """
    Upload video to YouTube. Returns video ID if success, None if skipped/failed.
    Requires Google OAuth2 credentials (service account or OAuth client).
    """
    creds_path = _get_credentials_path()
    if not creds_path or not video_path.exists():
        logger.warning("YouTube upload skipped: no credentials or missing file")
        return None

    try:
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
        import pickle
    except ImportError as e:
        logger.warning("YouTube API libraries not installed: %s", e)
        return None

    SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
    token_dir = _get_token_dir()
    token_dir.mkdir(parents=True, exist_ok=True)
    token_path = token_dir / "youtube_token.pickle"

    creds = None
    if token_path.exists():
        try:
            with open(token_path, "rb") as f:
                creds = pickle.load(f)
        except Exception:
            pass

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
            # Headless: use run_local_server(port=0) or run_console for CI
            creds = flow.run_local_server(port=0)
        if token_path.parent.exists():
            with open(token_path, "wb") as f:
                pickle.dump(creds, f)

    youtube = build("youtube", "v3", credentials=creds)

    description = description or f"NeuroReel AI — {title}"
    if "#Shorts" not in description and "#Shorts" not in title:
        description = description.rstrip() + "\n\n#Shorts"
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags or ["science", "3D", "short", "neuroreel", "ai"],
            "categoryId": category_id,
        },
        "status": {"privacyStatus": privacy},
    }

    media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True, chunksize=1024 * 1024)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    try:
        response = request.execute()
        video_id = response.get("id")
        logger.info("Uploaded to YouTube: %s (id=%s)", title, video_id)
        return video_id
    except Exception as e:
        logger.exception("YouTube upload failed: %s", e)
        return None
