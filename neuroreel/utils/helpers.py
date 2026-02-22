"""
Shared helpers: retry (delegated to core), paths, sanitization.
"""

import asyncio
import re
from pathlib import Path
from typing import Any, Callable, TypeVar

from neuroreel.config import MAX_RETRIES, RETRY_DELAY_SEC
from neuroreel.core.retry import retry_sync

T = TypeVar("T")

__all__ = ["retry_sync", "retry_async", "ensure_dir", "sanitize_filename"]


async def retry_async(
    fn: Callable[..., Any],
    *args: Any,
    max_retries: int = MAX_RETRIES,
    delay: float = RETRY_DELAY_SEC,
    exceptions: tuple[type[Exception], ...] = (Exception,),
    **kwargs: Any,
) -> T:
    """Retry an async function on failure."""
    last: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            result = fn(*args, **kwargs)
            if asyncio.iscoroutine(result):
                return await result  # type: ignore
            return result  # type: ignore
        except exceptions as e:
            last = e
            if attempt < max_retries:
                await asyncio.sleep(delay)
    raise last  # type: ignore


def ensure_dir(path: Path) -> Path:
    """Create directory if not exists; return path."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def sanitize_filename(s: str, max_len: int = 80) -> str:
    """Make string safe for filenames."""
    s = re.sub(r'[<>:"/\\|?*]', "_", s)
    s = re.sub(r"\s+", "_", s).strip("_")
    return s[:max_len] if s else "unnamed"
