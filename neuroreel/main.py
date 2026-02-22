"""
NeuroReel AI — CLI entrypoint for one-shot pipeline run.
Thin wrapper: bootstrap logging, run pipeline, exit with correct code.
"""

from neuroreel.core.config import get_settings
from neuroreel.core.logging import setup_logging, get_logger
from neuroreel.exceptions import PipelineError
from neuroreel.services.pipeline import run_full_pipeline

logger = get_logger("main")


def main() -> None:
    """Bootstrap and run pipeline once; raise on failure."""
    settings = get_settings()
    settings.ensure_output_dirs()
    setup_logging(
        log_file=settings.pipeline_log_path,
        log_to_console=True,
    )
    run_full_pipeline()


if __name__ == "__main__":
    try:
        main()
    except PipelineError as e:
        raise RuntimeError(str(e)) from e
