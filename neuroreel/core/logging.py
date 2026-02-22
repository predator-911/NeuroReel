"""
Structured logging with optional run context.
All loggers under "neuroreel"; optional file handler; run_id in context.
"""

import logging
import sys
from contextvars import ContextVar
from pathlib import Path
from typing import Optional

# Context for current run (set by pipeline, cleared after)
run_id_ctx: ContextVar[Optional[str]] = ContextVar("run_id", default=None)

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(run_id)s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


class RunContextFilter(logging.Filter):
    """Add run_id to log record if set in context."""

    def filter(self, record: logging.LogRecord) -> bool:
        rid = run_id_ctx.get()
        record.run_id = rid or "-"  # type: ignore[attr-defined]
        return True


def setup_logging(
    *,
    level: int = logging.INFO,
    log_file: Optional[Path] = None,
    log_to_console: bool = True,
) -> None:
    """Configure root logger once. Safe to call multiple times (reconfigures)."""
    root = logging.getLogger("neuroreel")
    root.setLevel(level)
    root.handlers.clear()
    root.filters.clear()

    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)
    root.addFilter(RunContextFilter())

    if log_to_console:
        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(level)
        ch.setFormatter(formatter)
        root.addHandler(ch)

    if log_file:
        log_file = Path(log_file)
        try:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            fh = logging.FileHandler(log_file, encoding="utf-8")
            fh.setLevel(level)
            fh.setFormatter(formatter)
            root.addHandler(fh)
        except OSError:
            pass


def get_logger(name: str) -> logging.Logger:
    """Return a child logger under neuroreel. Use for all modules."""
    return logging.getLogger("neuroreel").getChild(name)


def set_run_id(run_id: Optional[str]) -> None:
    """Set current run id for log context; pass None to clear."""
    run_id_ctx.set(run_id)  # type: ignore[arg-type]
