"""
API route handlers: runs, logs, video download, health, version.
"""

import json
from pathlib import Path
from typing import Any, List

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from neuroreel.core.config import get_settings
from neuroreel.api.schemas import health_dict, logs_dict, run_dict
from neuroreel.services.run_store import RunStore

router = APIRouter(prefix="/api", tags=["api"])
RUNS = "runs"
LATEST = "runs/latest"
LOGS = "logs"
VIDEO = "video"


@router.get("/runs", response_model=List[dict])
def get_runs() -> List[dict[str, Any]]:
    """List pipeline runs (newest first)."""
    return RunStore().list_()


@router.get("/runs/latest", response_model=dict)
def get_latest_run() -> dict[str, Any]:
    """Latest run for dashboard hero."""
    return RunStore().latest()


@router.get("/logs")
def get_logs(tail: int = 200) -> dict[str, Any]:
    """Last N lines of pipeline log."""
    log_path = get_settings().pipeline_log_path
    if not log_path.exists():
        return logs_dict(["No logs yet."])
    try:
        lines = log_path.read_text(encoding="utf-8", errors="replace").strip().split("\n")
        return logs_dict(lines[-tail:])
    except OSError:
        return logs_dict(["Could not read log file."])


@router.get("/video/{run_id}")
def download_video(run_id: str) -> FileResponse:
    """Serve final video for download."""
    video_path = get_settings().output_dir / run_id / "final.mp4"
    if not video_path.exists():
        raise HTTPException(status_code=404, detail="Video not found")
    return FileResponse(
        video_path,
        media_type="video/mp4",
        filename=f"neuroreel_{run_id}.mp4",
    )


def serve_dashboard_html() -> HTMLResponse:
    """Serve dashboard HTML from templates."""
    templates_dir = Path(__file__).resolve().parent.parent / "dashboard" / "templates"
    html_path = templates_dir / "index.html"
    if not html_path.exists():
        return HTMLResponse("<h1>NeuroReel AI</h1><p>Dashboard template not found.</p>")
    return HTMLResponse(html_path.read_text(encoding="utf-8"))
