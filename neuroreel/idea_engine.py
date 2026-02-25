"""
Idea Engine: generates viral 3D science short video ideas using free LLM API.
"""

import json
from typing import Any

import httpx

from neuroreel.config import IDEA_COUNT, OPENROUTER_API_KEY, OPENROUTER_BASE_URL, OPENROUTER_MODEL
from neuroreel.domain.models import VideoIdea
from neuroreel.utils import get_logger, retry_sync

logger = get_logger("idea_engine")


def _call_openrouter(prompt: str, system: str, model: str = OPENROUTER_MODEL) -> str:
    """Call OpenRouter API (free tier)."""
    if not OPENROUTER_API_KEY:
        logger.warning("OPENROUTER_API_KEY not set; using fallback ideas")
        return _fallback_ideas_json()

    url = f"{OPENROUTER_BASE_URL.rstrip('/')}/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.8,
        "max_tokens": 2048,
    }
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/neuroreel-ai",
    }

    def _request() -> str:
        with httpx.Client(timeout=60.0) as client:
            r = client.post(url, json=payload, headers=headers)
            r.raise_for_status()
            data = r.json()
            choice = data.get("choices", [{}])[0]
            return (choice.get("message") or {}).get("content", "").strip()

    return retry_sync(_request, exceptions=(httpx.HTTPError,))


def _fallback_ideas_json() -> str:
    """Return valid JSON ideas when API is unavailable."""
    ideas = [
        {
            "title": "What Happens Inside a Black Hole?",
            "description": "Journey to the event horizon with 3D visualization.",
            "hook": "You're about to see what science says happens inside a black hole.",
        },
        {
            "title": "The Secret Life of Neurons",
            "description": "How your brain cells fire and wire together.",
            "hook": "This is what actually happens when you have a thought.",
        },
        {
            "title": "DNA: The Code of You",
            "description": "Unravel the double helix in stunning 3D.",
            "hook": "Inside every cell of your body is a code that built you.",
        },
    ]
    return json.dumps({"ideas": ideas})


def generate_ideas(count: int = IDEA_COUNT) -> list[VideoIdea]:
    """
    Generate multiple viral 3D science short video ideas.
    Returns list of VideoIdea; no manual intervention.
    """
    logger.info("Generating %d video ideas", count)

    system = """You are a viral science short-form content strategist.
Output ONLY valid JSON. No markdown, no code fences.
Format: {"ideas": [{"title": "...", "description": "...", "hook": "..."}, ...]}
Ideas must be: 3D-visualizable, science-based, mind-blowing, under 60 sec.
Target: YouTube Shorts / TikTok / Reels audience."""

    prompt = f"""Generate exactly {count} viral 3D science short video ideas.
Each idea: title (catchy), description (one sentence), hook (first 3 seconds line).
Return JSON only: {{"ideas": [{{"title": "...", "description": "...", "hook": "..."}}, ...]}}"""

    raw_text = _call_openrouter(prompt, system)

    # Strip markdown code block if present
    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1]
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]
    raw_text = raw_text.strip()

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as e:
        logger.exception("Failed to parse ideas JSON: %s", e)
        data = json.loads(_fallback_ideas_json())

    ideas_list = data.get("ideas", [])
    if not ideas_list:
        ideas_list = json.loads(_fallback_ideas_json()).get("ideas", [])

    out = []
    for i, item in enumerate(ideas_list[: count + 2]):
        if not isinstance(item, dict):
            continue
        title = item.get("title") or f"Science Short #{i+1}"
        desc = item.get("description") or "A 3D science short."
        hook = item.get("hook") or title
        out.append(VideoIdea(title=title, description=desc, hook=hook, raw=item))

    logger.info("Generated %d ideas", len(out))
    return out[:count]

