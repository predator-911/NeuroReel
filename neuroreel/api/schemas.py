"""
API request/response schemas.
"""

from typing import Any, List, Optional

# Response shapes (dict-based for FastAPI response_model compatibility)


def run_dict(
    run_id: Optional[str],
    title: str,
    status: str,
    render_time_sec: float,
    started_at: str = "",
    error: Optional[str] = None,
    video_path: Optional[str] = None,
) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "title": title,
        "status": status,
        "render_time_sec": render_time_sec,
        "started_at": started_at,
        "error": error,
        "video_path": video_path,
    }


def logs_dict(lines: List[str]) -> dict[str, Any]:
    return {"lines": lines}


def health_dict(status: str = "ok") -> dict[str, Any]:
    return {"status": status}
