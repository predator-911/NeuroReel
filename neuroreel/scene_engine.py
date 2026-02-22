"""
Scene Engine: breaks script into structured scenes for image generation and timing.
"""

import json
from typing import Any

import httpx

from neuroreel.config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, OPENROUTER_MODEL
from neuroreel.domain.models import Scene, Script
from neuroreel.utils import get_logger, retry_sync

logger = get_logger("scene_engine")


def _call_openrouter(prompt: str, system: str) -> str:
    """Call OpenRouter API."""
    if not OPENROUTER_API_KEY:
        return ""

    url = f"{OPENROUTER_BASE_URL.rstrip('/')}/chat/completions"
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
        "max_tokens": 2048,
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


def _split_script_fallback(script: Script) -> list[Scene]:
    """Fallback: split script into 2–4 chunks by sentences."""
    import re
    sentences = re.split(r'(?<=[.!?])\s+', script.full_text.strip())
    if not sentences:
        sentences = [script.full_text]
    total = script.estimated_duration_sec or 45
    n = min(4, max(2, (len(sentences) + 1) // 2))
    chunk_size = max(1, len(sentences) // n)
    scenes = []
    for i in range(n):
        start = i * chunk_size
        end = min(start + chunk_size, len(sentences))
        if start >= len(sentences):
            break
        text = " ".join(sentences[start:end])
        dur = total / n
        prompt = f"Hyper-realistic 3D scientific visualization, cinematic lighting, 8k, concept: {script.title}. Scene: {text[:100]}"
        scenes.append(Scene(
            index=i,
            text=text,
            image_prompt=prompt,
            duration_sec=dur,
            raw={},
        ))
    return scenes


def break_into_scenes(script: Script) -> list[Scene]:
    """
    Break script into structured scenes with text, image prompt, and duration.
    Fully automatic; no manual scene editing.
    """
    logger.info("Breaking script into scenes: %s", script.title)

    system = """You are a storyboard assistant. Output ONLY valid JSON. No markdown.
Format: {"scenes": [{"text": "narration for this part", "image_prompt": "detailed 3D image prompt for stable diffusion", "duration_sec": number}, ...]}
image_prompt must be visual only, no speech. duration_sec should sum to script length (~30-60s)."""

    prompt = f"""Script title: {script.title}
Full script:
{script.full_text}

Split into 3-6 scenes. For each scene give: text (exact narration), image_prompt (one line, 3D hyper-realistic science viz), duration_sec. Total duration about {script.estimated_duration_sec:.0f} seconds. JSON only."""

    raw_text = _call_openrouter(prompt, system)
    if not raw_text:
        logger.warning("Scene API empty; using fallback split")
        return _split_script_fallback(script)

    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1]
        if raw_text.lower().startswith("json"):
            raw_text = raw_text[4:]
    raw_text = raw_text.strip()

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError:
        logger.warning("Scene JSON parse failed; using fallback")
        return _split_script_fallback(script)

    scenes_list = data.get("scenes", [])
    if not scenes_list:
        return _split_script_fallback(script)

    out = []
    for i, item in enumerate(scenes_list):
        if not isinstance(item, dict):
            continue
        text = item.get("text", "").strip() or f"Scene {i+1}"
        image_prompt = item.get("image_prompt", "").strip() or f"3D science visualization, {script.title}"
        dur = float(item.get("duration_sec", 5.0))
        out.append(Scene(index=i, text=text, image_prompt=image_prompt, duration_sec=dur, raw=item))

    if not out:
        return _split_script_fallback(script)

    logger.info("Created %d scenes", len(out))
    return out
