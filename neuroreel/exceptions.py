"""
NeuroReel AI — Exception hierarchy.
Clear separation: fatal vs recoverable, with context for logging and monitoring.
"""

from typing import Any, Optional


class NeuroReelError(Exception):
    """Base exception for all NeuroReel failures."""

    def __init__(
        self,
        message: str,
        *,
        code: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code or "NEUROREEL_ERROR"
        self.details = details or {}
        self.cause = cause

    def __str__(self) -> str:
        parts = [self.message]
        if self.code and self.code != "NEUROREEL_ERROR":
            parts.append(f" [{self.code}]")
        if self.cause:
            parts.append(f" (caused by: {self.cause})")
        return "".join(parts)


class ConfigurationError(NeuroReelError):
    """Invalid or missing configuration."""

    def __init__(self, message: str, **kwargs: Any) -> None:
        super().__init__(message, code="CONFIG_ERROR", **kwargs)


class PipelineError(NeuroReelError):
    """Pipeline step failed; run should be marked failed."""

    def __init__(self, message: str, *, step: Optional[str] = None, **kwargs: Any) -> None:
        super().__init__(message, code="PIPELINE_ERROR", **kwargs)
        self.step = step
        if step and "details" not in kwargs:
            self.details = {"step": step}


class RecoverableError(NeuroReelError):
    """Transient failure; caller may retry."""

    def __init__(self, message: str, **kwargs: Any) -> None:
        super().__init__(message, code="RECOVERABLE", **kwargs)
