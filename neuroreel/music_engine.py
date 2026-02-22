"""
Music Engine: fetches free background music (Pixabay API).
"""

import subprocess
from pathlib import Path
from typing import Optional
from urllib.parse import quote_plus

import httpx

from neuroreel.config import PIXABAY_API_KEY, TEMP_DIR
from neuroreel.utils import get_logger, retry_sync

logger = get_logger("music_engine")

PIXABAY_VIDEO_API = "https://pixabay.com/api/videos/"
# Pixabay also has free music; we use video API for short clips or fallback to local/silent


def _fetch_pixabay_music(query: str, run_id: str, duration_max_sec: int = 60) -> Optional[Path]:
    """Fetch a free music/video clip from Pixabay (free API)."""
    if not PIXABAY_API_KEY:
        return None

    url = (
        f"{PIXABAY_VIDEO_API}?key={PIXABAY_API_KEY}&q={quote_plus(query)}"
        "&video_type=all&min_duration=10&max_duration=60&per_page=5"
    )

    def _request() -> dict:
        with httpx.Client(timeout=15.0) as client:
            r = client.get(url)
            r.raise_for_status()
            return r.json()

    try:
        data = retry_sync(_request, exceptions=(httpx.HTTPError,))
    except Exception as e:
        logger.warning("Pixabay request failed: %s", e)
        return None

    hits = data.get("hits", [])
    if not hits:
        logger.warning("No Pixabay hits for query: %s", query)
        return None

    # Prefer medium quality video (we'll extract audio)
    hit = hits[0]
    videos = hit.get("videos") or {}
    medium = videos.get("medium", {}) or videos.get("small", {}) or videos.get("tiny", {})
    video_url = medium.get("url") or (list(videos.values())[0].get("url") if videos else None)
    if not video_url:
        return None

    out_dir = TEMP_DIR / run_id / "audio"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "background_music.mp3"

    def _download() -> None:
        with httpx.Client(timeout=60.0, follow_redirects=True) as client:
            r = client.get(video_url)
            r.raise_for_status()
            # Pixabay returns video; we need audio. Save as temp and extract with ffmpeg later
            video_path = out_dir / "bg_video_temp.mp4"
            video_path.write_bytes(r.content)
            # Extract audio to MP3
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", str(video_path),
                    "-vn", "-acodec", "libmp3lame", "-q:a", "4", str(out_path),
                ],
                check=True,
                capture_output=True,
                timeout=30,
            )
            video_path.unlink(missing_ok=True)

    try:
        retry_sync(_download, exceptions=(httpx.HTTPError, OSError, subprocess.CalledProcessError))
        if out_path.exists():
            logger.info("Background music saved: %s", out_path)
            return out_path
    except Exception as e:
        logger.warning("Music download/extract failed: %s", e)

    return None


def fetch_background_music(run_id: str, mood: str = "cinematic ambient") -> Optional[Path]:
    """
    Fetch background music for the video. Returns path to MP3 or None.
    Pipeline continues without music if None (video_engine will handle it).
    """
    query = f"{mood} instrumental no copyright"
    path = _fetch_pixabay_music(query, run_id)
    if path:
        return path
    # Try generic
    path = _fetch_pixabay_music("ambient background", run_id)
    return path
