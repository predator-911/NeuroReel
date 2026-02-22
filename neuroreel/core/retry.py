"""
Retry with exponential backoff.
Uses core config for defaults; no circular import (config has no retry dependency).
"""

import time
from typing import Any, Callable, Optional, TypeVar

from neuroreel.core.config import get_settings

T = TypeVar("T")


def retry_sync(
    fn: Callable[..., T],
    *args: Any,
    max_retries: Optional[int] = None,
    delay: Optional[float] = None,
    use_exponential_backoff: bool = False,
    exceptions: tuple[type[Exception], ...] = (Exception,),
    **kwargs: Any,
) -> T:
    """Retry a sync call. Raises last exception after exhausting retries."""
    s = get_settings()
    max_retries = max_retries if max_retries is not None else s.max_retries
    delay = delay if delay is not None else s.retry_delay_sec

    last: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            return fn(*args, **kwargs)
        except exceptions as e:
            last = e
            if attempt < max_retries:
                wait = delay * (2**attempt) if use_exponential_backoff else delay
                time.sleep(wait)
    raise last  # type: ignore[misc]
