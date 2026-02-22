"""
Scoring Engine: scores and selects the best idea automatically (no manual pick).
"""

import json
from typing import Any

import httpx

from neuroreel.config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, OPENROUTER_MODEL
from neuroreel.idea_engine import VideoIdea
from neuroreel.utils import get_logger, retry_sync

logger = get_logger("scoring_engine")


def _call_openrouter(prompt: str, system: str) -> str:
    """Call OpenRouter API."""
    if not OPENROUTER_API_KEY:
        return "0"  # Pick first idea by default

    url = f"{OPENROUTER_BASE_URL.rstrip('/')}/chat/completions"
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 128,
    }
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }

    def _request() -> str:
        with httpx.Client(timeout=30.0) as client:
            r = client.post(url, json=payload, headers=headers)
            r.raise_for_status()
            data = r.json()
            return (data.get("choices", [{}])[0].get("message") or {}).get("content", "0").strip()

    return retry_sync(_request, exceptions=(httpx.HTTPError,))


def score_ideas(ideas: list[VideoIdea]) -> VideoIdea:
    """
    Score all ideas and return the single best one.
    Uses LLM to output index (0-based) of best idea; no human in the loop.
    """
    if not ideas:
        raise ValueError("No ideas to score")

    if len(ideas) == 1:
        logger.info("Only one idea; selecting it")
        return ideas[0]

    system = """You are a viral content analyst. Reply with ONLY a single integer: the 0-based index of the best idea.
Criteria: viral potential, 3D visual appeal, shareability, clarity. Output nothing else."""

    list_text = "\n".join(
        f"{i}. {idea.title} | {idea.description} | Hook: {idea.hook}"
        for i, idea in enumerate(ideas)
    )
    prompt = f"""Which idea is best for a 60-second 3D science short? Reply with one number only (0 to {len(ideas)-1}).\n\n{list_text}"""

    raw = _call_openrouter(prompt, system)

    # Parse index from response (might be "1" or "The best is 2" etc.)
    idx = 0
    for c in raw:
        if c.isdigit():
            idx = int(c)
            break
    # Multi-digit index
    digits = "".join(c for c in raw if c.isdigit())
    if digits:
        idx = int(digits) % len(ideas)

    idx = max(0, min(idx, len(ideas) - 1))
    selected = ideas[idx]
    logger.info("Selected idea index %d: %s", idx, selected.title)
    return selected
