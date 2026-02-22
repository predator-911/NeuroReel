"""
Scheduler: runs the full pipeline on a cron-like schedule (no manual trigger).
Uses APScheduler for in-process cron or Render cron job can invoke main.
"""

import os
import signal
import sys
from pathlib import Path

from neuroreel.utils import get_logger

logger = get_logger("scheduler")

# Ensure package root on path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def run_pipeline_once() -> int:
    """Execute one full pipeline run. Returns 0 on success, 1 on failure."""
    from neuroreel.services.pipeline import run_full_pipeline
    try:
        run_full_pipeline()
        return 0
    except Exception as e:
        logger.exception("Pipeline run failed: %s", e)
        return 1


def start_scheduler() -> None:
    """
    Start in-process scheduler (e.g. for single Dyno/container).
    For Render: use Background Worker that runs main.py in loop with sleep,
    or use Render Cron to call main.py periodically.
    """
    try:
        from apscheduler.schedulers.blocking import BlockingScheduler
        from apscheduler.triggers.interval import IntervalTrigger
    except ImportError:
        logger.warning("APScheduler not installed; running once. Install apscheduler for cron.")
        sys.exit(run_pipeline_once())

    # Default: every 6 hours
    try:
        interval_hours = float(os.getenv("SCHEDULER_INTERVAL_HOURS", "6"))
    except ValueError:
        interval_hours = 6.0
    scheduler = BlockingScheduler()
    scheduler.add_job(run_pipeline_once, IntervalTrigger(hours=interval_hours))
    logger.info("Scheduler started: every %s hours", interval_hours)

    # Graceful shutdown on SIGTERM/SIGINT (e.g. Render stopping worker)
    def _shutdown(signum: int, frame: object) -> None:
        logger.info("Received signal %s, shutting down", signum)
        scheduler.shutdown(wait=False)
        sys.exit(0)

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)
    scheduler.start()


if __name__ == "__main__":
    if os.getenv("RUN_ONCE") == "1":
        sys.exit(run_pipeline_once())
    start_scheduler()
