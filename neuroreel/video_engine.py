"""
Video Engine: assembles 1080x1920 vertical video with FFmpeg.
- Ken Burns zoom on images
- Cinematic crossfade transitions
- Background music (lower volume)
- Voiceover sync
- Burned subtitles (SRT)
- H.264, under 60 seconds
"""

import shutil
import subprocess
from pathlib import Path
from typing import List, Optional

from neuroreel.config import (
    OUTPUT_DIR,
    TEMP_DIR,
    VIDEO_CODEC,
    VIDEO_CRF,
    VIDEO_FPS,
    VIDEO_HEIGHT,
    VIDEO_MAX_DURATION_SEC,
    VIDEO_PRESET,
    VIDEO_WIDTH,
)
from neuroreel.scene_engine import Scene
from neuroreel.utils import get_logger

logger = get_logger("video_engine")


def _ensure_image_size(img_path: Path, width: int = VIDEO_WIDTH, height: int = VIDEO_HEIGHT) -> Path:
    """Scale and pad image to exact dimensions; return path (overwrite or new)."""
    out = img_path.parent / f"{img_path.stem}_scaled.png"
    cmd = [
        "ffmpeg", "-y", "-i", str(img_path),
        "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black",
        str(out),
    ]
    subprocess.run(cmd, check=True, capture_output=True, timeout=30)
    return out


def _ken_burns_filter(duration_sec: float, fps: int = VIDEO_FPS, zoom: float = 1.1) -> str:
    """FFmpeg zoompan filter for Ken Burns effect (slow zoom in)."""
    total_frames = int(duration_sec * fps)
    # zoom from 1 to zoom over duration
    return f"zoompan=z='min(zoom+0.001,{zoom})':d={total_frames}:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={fps}"


def _build_image_to_video_segment(
    image_path: Path,
    duration_sec: float,
    fps: int,
    output_segment: Path,
) -> None:
    """Create a video segment from one image with Ken Burns effect."""
    image_path = _ensure_image_size(image_path)
    zoompan = _ken_burns_filter(duration_sec, fps)
    cmd = [
        "ffmpeg", "-y", "-loop", "1", "-i", str(image_path),
        "-vf", zoompan,
        "-t", str(duration_sec),
        "-r", str(fps),
        "-pix_fmt", "yuv420p",
        "-c:v", "libx264",
        str(output_segment),
    ]
    subprocess.run(cmd, check=True, capture_output=True, timeout=int(duration_sec) + 60)


def _concat_with_crossfade(
    segment_paths: List[Path],
    crossfade_duration: float,
    fps: int,
    output_path: Path,
) -> None:
    """Concatenate segments with xfade transition between them."""
    if not segment_paths:
        raise ValueError("No segments to concat")
    if len(segment_paths) == 1:
        shutil.copy(segment_paths[0], output_path)
        return

    n = len(segment_paths)
    inputs = []
    for p in segment_paths:
        inputs.extend(["-i", str(p)])

    dur = crossfade_duration
    offsets = []
    for i in range(n - 1):
        d = max(0.1, _get_duration_sec(segment_paths[i]))
        off = (offsets[-1] + d - dur) if offsets else (d - dur)
        offsets.append(off)

    chain = []
    for i in range(n - 1):
        if i == 0:
            inp0, inp1 = "[0:v]", "[1:v]"
            out_label = "[v1]"
        else:
            inp0 = f"[v{i}]"
            inp1 = f"[{i+1}:v]"
            out_label = f"[v{i+1}]"
        off = offsets[i]
        chain.append(f"{inp0}{inp1}xfade=transition=fade:duration={dur}:offset={off}{out_label}")

    filter_complex = ";".join(chain)
    cmd = ["ffmpeg", "-y"] + inputs + ["-filter_complex", filter_complex, "-map", f"[v{n-1}]", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(output_path)]
    subprocess.run(cmd, check=True, capture_output=True, timeout=300)


def _get_duration_sec(path: Path) -> float:
    """Get duration of video/audio file."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ],
        capture_output=True,
        text=True,
        timeout=5,
    )
    if result.returncode == 0 and result.stdout.strip():
        return float(result.stdout.strip())
    return 0.0


def build_video(
    image_paths: List[Path],
    scene_durations: List[float],
    voiceover_path: Path,
    srt_path: Path,
    run_id: str,
    music_path: Optional[Path] = None,
    crossfade_sec: float = 0.5,
) -> Path:
    """
    Full pipeline: images -> segments (Ken Burns) -> concat (crossfade) -> add voice -> add music -> burn subs -> export.
    Returns path to final MP4.
    """
    run_dir = TEMP_DIR / run_id
    segments_dir = run_dir / "segments"
    segments_dir.mkdir(parents=True, exist_ok=True)

    fps = VIDEO_FPS
    segments = []

    for i, (img_path, dur) in enumerate(zip(image_paths, scene_durations)):
        seg_path = segments_dir / f"seg_{i:02d}.mp4"
        _build_image_to_video_segment(img_path, dur, fps, seg_path)
        segments.append(seg_path)

    # Concat with crossfade (copy for single segment to avoid losing file on later failure)
    video_no_audio = run_dir / "video_no_audio.mp4"
    if len(segments) == 1:
        shutil.copy(segments[0], video_no_audio)
    else:
        _concat_with_crossfade(segments, crossfade_sec, fps, video_no_audio)

    voice_duration = _get_duration_sec(voiceover_path)
    video_duration = _get_duration_sec(video_no_audio)

    # Video from images has no audio; add voiceover
    video_with_voice = run_dir / "video_voice.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-i", str(video_no_audio), "-i", str(voiceover_path),
        "-map", "0:v", "-map", "1:a", "-shortest", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        str(video_with_voice),
    ], check=True, capture_output=True, timeout=60)

    # Add background music at 20% volume if present
    if music_path and music_path.exists():
        video_with_music = run_dir / "video_music.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-i", str(video_with_voice), "-i", str(music_path),
            "-filter_complex", "[0:a]volume=1[a0];[1:a]volume=0.2,atrim=0:{voice_duration},apad[a1];[a0][a1]amix=inputs=2:duration=first[a]",
            "-map", "0:v", "-map", "[a]", "-shortest", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            str(video_with_music),
        ], capture_output=True, timeout=60)
        if video_with_music.exists():
            video_with_voice = video_with_music

    # Burn subtitles (copy SRT to safe path for FFmpeg filter; avoids Windows/special-char issues)
    final_path = OUTPUT_DIR / run_id / "final.mp4"
    final_path.parent.mkdir(parents=True, exist_ok=True)
    srt_safe = run_dir / "subtitles_safe.srt"
    shutil.copy(srt_path, srt_safe)
    srt_arg = str(srt_safe.resolve()).replace("\\", "/").replace(":", "\\:")
    subprocess.run([
        "ffmpeg", "-y", "-i", str(video_with_voice), "-vf", f"subtitles={srt_arg}:force_style='FontName=Arial,FontSize=24,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2'",
        "-c:a", "copy", "-c:v", "libx264", "-crf", str(VIDEO_CRF), "-preset", VIDEO_PRESET,
        str(final_path),
    ], check=True, capture_output=True, timeout=120)

    logger.info("Final video exported: %s", final_path)
    return final_path
