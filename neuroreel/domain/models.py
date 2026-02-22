"""
Domain models: immutable data structures for the pipeline.
No dependencies on config, I/O, or engines.
"""

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=False)
class VideoIdea:
    """A single video idea (title, description, hook)."""

    title: str
    description: str
    hook: str
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class Script:
    """Voiceover script with metadata."""

    title: str
    full_text: str
    word_count: int
    estimated_duration_sec: float
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class Scene:
    """One scene: narration slice, image prompt, duration."""

    index: int
    text: str
    image_prompt: str
    duration_sec: float
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class RunRecord:
    """Persisted run metadata for dashboard and monitoring."""

    run_id: str
    title: str
    status: str  # "Success" | "Failed"
    render_time_sec: float
    started_at: str
    error: Optional[str] = None
    video_path: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "title": self.title,
            "status": self.status,
            "render_time_sec": self.render_time_sec,
            "started_at": self.started_at,
            "error": self.error,
            "video_path": self.video_path,
        }
