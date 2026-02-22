"""
Subtitle Engine: generates SRT from script and timings, for burning into video.
"""

from pathlib import Path
from typing import List, Tuple

from neuroreel.utils import get_logger

logger = get_logger("subtitle_engine")


def _format_srt_time(seconds: float) -> str:
    """Convert seconds to SRT timestamp HH:MM:SS,mmm."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def words_to_segments(text: str, total_duration_sec: float) -> List[Tuple[float, float, str]]:
    """
    Split text into segments (start_sec, end_sec, text) evenly over duration.
    For better quality, use word-level timing from TTS if available; here we approximate.
    """
    total_duration_sec = max(1.0, float(total_duration_sec))
    words = text.split()
    if not words:
        return [(0, total_duration_sec, text)]
    n = len(words)
    seg_duration = total_duration_sec / n
    segments = []
    for i, w in enumerate(words):
        start = i * seg_duration
        end = (i + 1) * seg_duration
        segments.append((start, end, w))
    # Merge into phrases of ~3-8 words for readability
    merged = []
    phrase_len = min(6, max(3, n // 5))
    i = 0
    while i < len(segments):
        batch = segments[i : i + phrase_len]
        if not batch:
            break
        start = batch[0][0]
        end = batch[-1][1]
        phrase = " ".join(s[2] for s in batch)
        merged.append((start, end, phrase))
        i += len(batch)
    return merged


def generate_srt(
    script_text: str,
    total_duration_sec: float,
    out_path: Path,
) -> Path:
    """
    Generate SRT file from script and total duration.
    Returns path to .srt file.
    """
    segments = words_to_segments(script_text, total_duration_sec)
    lines = []
    for idx, (start, end, text) in enumerate(segments, 1):
        lines.append(str(idx))
        lines.append(f"{_format_srt_time(start)} --> {_format_srt_time(end)}")
        lines.append(text.strip())
        lines.append("")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    logger.info("SRT written: %s (%d cues)", out_path, len(segments))
    return out_path
