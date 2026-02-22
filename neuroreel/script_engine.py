"""
Script Engine: writes a cinematic 30–60 second voiceover script from selected idea.
"""

import json
from typing import Any

import httpx

from neuroreel.config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, OPENROUTER_MODEL, SCRIPT_TARGET_SEC
from neuroreel.domain.models import Script, VideoIdea
from neuroreel.utils import get_logger, retry_sync

logger = get_logger("script_engine")


def _call_openrouter(prompt: str, system: str) -> str:
    """Call OpenRouter API. Returns empty string on missing key or failure."""
    if not OPENROUTER_API_KEY:
        return ""

    url = f"{OPENROUTER_BASE_URL.rstrip('/')}/chat/completions"
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.6,
        "max_tokens": 1024,
    }
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }

    def _request() -> str:
        with httpx.Client(timeout=45.0) as client:
            r = client.post(url, json=payload, headers=headers)
            r.raise_for_status()
            data = r.json()
            return (data.get("choices", [{}])[0].get("message") or {}).get("content", "").strip()

    return retry_sync(_request, exceptions=(httpx.HTTPError,))


def _fallback_script(idea: VideoIdea) -> str:
    """Return a minimal script when API unavailable."""
    return f"""{idea.hook} {idea.description} This is the kind of science that changes how you see the world. Stay curious."""


def write_script(idea: VideoIdea) -> Script:
    """
    Write a cinematic 30–60 second script for the selected idea.
    No manual editing; pipeline uses this as-is.
    """
    low, high = SCRIPT_TARGET_SEC
    logger.info("Writing script for: %s (target %d–%d sec)", idea.title, low, high)

    system = """You are a cinematic science narrator. Write short-form voiceover script only.
No stage directions, no scene labels. Pure narration. ~150 words per 60 seconds.
Tone: awe, clarity, viral. End with a punch. Output the script text only, no JSON."""

    prompt = f"""Video idea: {idea.title}
Description: {idea.description}
Hook (first line): {idea.hook}

Write a single paragraph voiceover script for a {low}-{high} second 3D science short. No labels, no brackets. Just the spoken text."""

    raw_text = _call_openrouter(prompt, system)
    if not raw_text:
        raw_text = _fallback_script(idea)

    full_text = raw_text.strip()
    words = len(full_text.split())
    # ~2.5 words per second for natural pace
    est_sec = words / 2.5

    return Script(
        title=idea.title,
        full_text=full_text,
        word_count=words,
        estimated_duration_sec=est_sec,
        raw={"source": "script_engine", "idea": idea.raw},
    )
