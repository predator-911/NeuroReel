"""
Persistent run index for dashboard and monitoring.
Single place for read/write of runs.json; defensive against read-only or full disk.
"""

import json
from pathlib import Path
from typing import Any

from neuroreel.core.config import get_settings
from neuroreel.core.logging import get_logger
from neuroreel.domain.models import RunRecord

logger = get_logger("run_store")
MAX_RUNS_RETAINED = 100


class RunStore:
    """Append and list run records; survives permission errors."""

    def __init__(self) -> None:
        self._path = get_settings().runs_index_path

    def append(self, record: RunRecord) -> None:
        """Prepend one run and trim to MAX_RUNS_RETAINED."""
        try:
            runs = self.list_()
            runs = [record.to_dict()] + [r for r in runs if r.get("run_id") != record.run_id]
            runs = runs[:MAX_RUNS_RETAINED]
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(runs, indent=2), encoding="utf-8")
        except OSError as e:
            logger.warning("Run store write failed (dashboard may not show this run): %s", e)

    def list_(self) -> list[dict[str, Any]]:
        """Return runs newest first; empty list on error."""
        if not self._path.exists():
            return []
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError) as e:
            logger.warning("Run store read failed: %s", e)
            return []

    def latest(self) -> dict[str, Any]:
        """Return latest run or a safe empty stub."""
        runs = self.list_()
        if not runs:
            return {
                "run_id": None,
                "title": "No runs yet",
                "status": "—",
                "render_time_sec": 0,
                "video_path": None,
                "started_at": "",
                "error": None,
            }
        return runs[0]
