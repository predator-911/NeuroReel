"""
Pipeline orchestration: single entrypoint for full video generation.
Sets run context, runs steps in order, persists result, cleans up.
"""

import shutil
import time
import uuid
from pathlib import Path
from typing import Optional

from neuroreel.core.config import get_settings
from neuroreel.core.logging import set_run_id, get_logger, setup_logging
from neuroreel.domain.models import RunRecord
from neuroreel.exceptions import PipelineError
from neuroreel.idea_engine import generate_ideas
from neuroreel.image_engine import generate_all_scene_images
from neuroreel.music_engine import fetch_background_music
from neuroreel.scene_engine import break_into_scenes
from neuroreel.script_engine import write_script
from neuroreel.scoring_engine import score_ideas
from neuroreel.services.run_store import RunStore
from neuroreel.subtitle_engine import generate_srt
from neuroreel.voice_engine import generate_voiceover, get_voiceover_duration_sec
from neuroreel.video_engine import build_video
from neuroreel.youtube_engine import upload_to_youtube

logger = get_logger("pipeline")


def run_full_pipeline() -> None:
    """
    Execute full pipeline: ideas → score → script → scenes → images →
    voice → music → video → subtitles → export → upload.
    On failure: persist run as Failed, cleanup temp, re-raise PipelineError.
    """
    settings = get_settings()
    settings.ensure_output_dirs()

    run_id = str(uuid.uuid4())[:8]
    set_run_id(run_id)

    run_dir = settings.temp_dir / run_id
    try:
        run_dir.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        set_run_id(None)
        raise PipelineError(f"Could not create run dir: {e}", step="init") from e

    started_at = time.time()
    title = "NeuroReel Run"
    status = "Failed"
    error_message: Optional[str] = None
    final_path: Optional[Path] = None

    try:
        # 1. Ideas
        ideas = generate_ideas(settings.idea_count)
        if not ideas:
            raise PipelineError("No ideas generated", step="ideas")

        # 2. Score and select
        idea = score_ideas(ideas)
        title = idea.title

        # 3. Script
        script = write_script(idea)
        if not script.full_text:
            raise PipelineError("Empty script", step="script")

        # 4. Scenes
        scenes = break_into_scenes(script)
        if not scenes:
            raise PipelineError("No scenes", step="scenes")

        # 5. Images
        image_paths = generate_all_scene_images(scenes, run_id)
        if len(image_paths) != len(scenes):
            raise PipelineError("Image count mismatch", step="images")

        # 6. Voiceover
        voice_path = generate_voiceover(script, run_id)
        voice_duration = get_voiceover_duration_sec(voice_path)

        # 7. Music (optional)
        music_path = fetch_background_music(run_id)

        # 8. SRT
        srt_path = run_dir / "audio" / "subtitles.srt"
        srt_path.parent.mkdir(parents=True, exist_ok=True)
        generate_srt(script.full_text, voice_duration, srt_path)

        # 9. Video
        scene_durations = [s.duration_sec for s in scenes]
        final_path = build_video(
            image_paths=image_paths,
            scene_durations=scene_durations,
            voiceover_path=voice_path,
            srt_path=srt_path,
            run_id=run_id,
            music_path=music_path,
        )

        # 10. Upload (optional)
        upload_to_youtube(
            final_path,
            title=title,
            description=f"NeuroReel AI — {script.full_text[:200]}...",
            privacy="public",
        )

        status = "Success"
        logger.info("Pipeline completed: %s", final_path)

    except PipelineError:
        raise
    except Exception as e:
        error_message = str(e)
        logger.exception("Pipeline failed: %s", e)

    elapsed = time.time() - started_at
    set_run_id(None)

    record = RunRecord(
        run_id=run_id,
        title=title,
        status=status,
        render_time_sec=round(elapsed, 2),
        started_at=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(started_at)),
        error=error_message,
        video_path=str(final_path) if final_path and final_path.exists() else None,
    )
    RunStore().append(record)

    # Cleanup temp; keep final output under output/run_id
    try:
        if run_dir.exists():
            shutil.rmtree(run_dir, ignore_errors=True)
    except OSError as e:
        logger.warning("Temp cleanup failed: %s", e)

    if status != "Success":
        raise PipelineError(error_message or "Pipeline failed", step="pipeline")
