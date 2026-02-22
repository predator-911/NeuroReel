"""
Domain models: data structures used across the pipeline.
No I/O; pure data.
"""

from neuroreel.domain.models import RunRecord, Scene, Script, VideoIdea

__all__ = ["VideoIdea", "Script", "Scene", "RunRecord"]
