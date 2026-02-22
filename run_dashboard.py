#!/usr/bin/env python3
"""Run NeuroReel dashboard (FastAPI)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "neuroreel.dashboard.app:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
    )
