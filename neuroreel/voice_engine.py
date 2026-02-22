"""
Voice Engine: generates voiceover from script using free TTS.
Options: Coqui TTS (open source), gTTS (Google TTS free), or HuggingFace TTS.
"""

from pathlib import Path
from typing import Optional

from neuroreel.config import COQUI_TTS_API_URL, COQUI_VOICE, TEMP_DIR
from neuroreel.script_engine import Script
from neuroreel.utils import get_logger, retry_sync

logger = get_logger("voice_engine")


def _gtts_generate(text: str, out_path: Path, lang: str = "en") -> bool:
    """Google TTS (gTTS) - free, no API key."""
    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang=lang, slow=False)
        tts.save(str(out_path))
        return out_path.exists()
    except Exception as e:
        logger.warning("gTTS failed: %s", e)
        return False


def _coqui_local(text: str, out_path: Path) -> bool:
    """Coqui TTS local (pip install TTS)."""
    try:
        from TTS.api import TTS
        model = "tts_models/en/ljspeech/tacotron2-DDC"
        tts = TTS(model_name=model)
        tts.tts_to_file(text=text[:500], file_path=str(out_path))
        return out_path.exists()
    except Exception as e:
        logger.debug("Coqui local failed: %s", e)
        return False


def _coqui_api(text: str, out_path: Path) -> bool:
    """Coqui TTS via external API (e.g. HuggingFace Space)."""
    if not COQUI_TTS_API_URL:
        return False
    try:
        import httpx
        r = httpx.post(
            COQUI_TTS_API_URL,
            json={"text": text[:1000], "voice": COQUI_VOICE},
            timeout=60,
        )
        if r.is_success and r.content:
            out_path.write_bytes(r.content)
            return True
    except Exception as e:
        logger.debug("Coqui API failed: %s", e)
    return False


def generate_voiceover(script: Script, run_id: str) -> Path:
    """
    Generate single voiceover file for full script.
    Returns path to WAV or MP3. Tries Coqui -> gTTS.
    """
    out_dir = TEMP_DIR / run_id / "audio"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "voiceover.mp3"

    text = script.full_text.strip()
    if not text:
        text = script.title

    try:
        if retry_sync(lambda: _coqui_api(text, out_path), exceptions=(Exception,)) and out_path.exists():
            logger.info("Voiceover via Coqui API: %s", out_path)
            return out_path
    except Exception:
        pass
    try:
        if retry_sync(lambda: _coqui_local(text, out_path), exceptions=(Exception,)) and out_path.exists():
            logger.info("Voiceover via Coqui local: %s", out_path)
            return out_path
    except Exception:
        pass
    try:
        if retry_sync(lambda: _gtts_generate(text, out_path), exceptions=(Exception,)) and out_path.exists():
            logger.info("Voiceover via gTTS: %s", out_path)
            return out_path
    except Exception:
        pass

    raise RuntimeError("No TTS backend succeeded; install gtts or TTS and try again.")


def get_voiceover_duration_sec(path: Path) -> float:
    """Get duration of audio file in seconds (for sync)."""
    try:
        import subprocess
        result = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(path),
            ],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0 and result.stdout.strip():
            return float(result.stdout.strip())
    except Exception as e:
        logger.warning("ffprobe duration failed: %s", e)
    return 0.0
