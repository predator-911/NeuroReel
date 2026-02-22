#!/usr/bin/env python3
"""Run NeuroReel pipeline once (for cron or manual test)."""
import sys
from pathlib import Path

# Add neuroreel to path when run from repo root
sys.path.insert(0, str(Path(__file__).resolve().parent))

from neuroreel.main import main

if __name__ == "__main__":
    main()
