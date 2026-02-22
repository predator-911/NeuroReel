"""
Logging facade: delegates to core for structured logging with run context.
"""

from neuroreel.core.logging import get_logger, setup_logging

__all__ = ["get_logger", "setup_logging"]
