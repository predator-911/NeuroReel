"""
Image Engine: generates hyper-realistic 3D images per scene using free APIs.
Uses HuggingFace Inference API (free tier) or local diffusers fallback.
"""

import base64
import json
from pathlib import Path
from typing import Optional

import httpx

from neuroreel.config import (
    HUGGINGFACE_API_KEY,
    HF_IMAGE_MODEL,
    TEMP_DIR,
)
from neuroreel.scene_engine import Scene
from neuroreel.utils import get_logger, retry_sync

logger = get_logger("image_engine")

# Aspect ratio for 9:16 vertical (1080x1920)
TARGET_WIDTH = 1080
TARGET_HEIGHT = 1920


def _hf_inference_api(prompt: str, out_path: Path) -> bool:
    """HuggingFace Inference API - free tier image generation. Supports raw bytes or JSON base64."""
    if not HUGGINGFACE_API_KEY:
        return False

    model = HF_IMAGE_MODEL
    url = f"https://api-inference.huggingface.co/models/{model}"
    headers = {"Authorization": f"Bearer {HUGGINGFACE_API_KEY}"}
    # Minimal payload for compatibility: many models only accept "inputs" (prompt)
    payload: dict = {"inputs": prompt[:1000]}

    def _request() -> bytes | None:
        with httpx.Client(timeout=120.0) as client:
            r = client.post(url, json=payload, headers=headers)
            if r.status_code == 503:
                raise httpx.HTTPStatusError("Model loading", request=r.request, response=r)
            r.raise_for_status()
            content = r.content
        if not content:
            return None
        if content[:6] == b'{"error':
            return None
        # Some endpoints return JSON with base64 image
        if content[:1] == b"{":
            try:
                data = json.loads(content.decode("utf-8"))
                b64 = data.get("image") or data.get("generated_image") or data.get("data")
                if b64:
                    return base64.b64decode(b64)
            except Exception:
                pass
            return None
        return content

    try:
        content = retry_sync(
            _request,
            exceptions=(httpx.HTTPError,),
            use_exponential_backoff=True,
        )
    except Exception as e:
        logger.warning("HF inference failed: %s", e)
        return False

    if not content:
        logger.warning("HF returned error or empty")
        return False

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(content)
    return True


def _hf_gradio_client(prompt: str, out_path: Path) -> bool:
    """Optional: HuggingFace Gradio client for public Spaces (no key)."""
    try:
        from gradio_client import Client
        client = Client("stabilityai/stable-diffusion-xl-base-1.0")
        result = client.predict(prompt, api_name="/predict")
        if result and isinstance(result, str) and Path(result).exists():
            Path(result).rename(out_path)
            return True
        if result and isinstance(result, str) and result.startswith("http"):
            r = httpx.get(result, timeout=60)
            if r.is_success:
                out_path.write_bytes(r.content)
                return True
    except Exception as e:
        logger.debug("Gradio client fallback failed: %s", e)
    return False


def _placeholder_image(out_path: Path, scene: Scene) -> None:
    """Generate a simple placeholder image (no API). PIL required."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        w, h = TARGET_WIDTH, TARGET_HEIGHT
        img = Image.new("RGB", (w, h), color=(20, 25, 35))
        draw = ImageDraw.Draw(img)
        text = scene.image_prompt[:80] + "..." if len(scene.image_prompt) > 80 else scene.image_prompt
        # Simple text wrap
        lines = []
        while text:
            lines.append(text[:40])
            text = text[40:]
        y = h // 2 - 30 * len(lines)
        for line in lines:
            draw.rectangle([50, y - 5, w - 50, y + 35], fill=(40, 48, 70))
            draw.text((70, y), line, fill=(200, 220, 255))
            y += 40
        img.save(out_path, "PNG")
        logger.info("Placeholder image saved: %s", out_path.name)
    except ImportError:
        # Minimal 1x1 PNG
        out_path.write_bytes(
            base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
            )
        )


def generate_scene_image(scene: Scene, run_id: str, index: int) -> Path:
    """
    Generate one image for the scene. Returns path to saved image.
    Tries: HF Inference API -> Gradio client -> placeholder.
    """
    out_dir = TEMP_DIR / run_id / "images"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"scene_{index:02d}.png"

    prompt = f"{scene.image_prompt}, hyper realistic, 3D render, cinematic lighting, 8k, vertical composition"
    prompt = prompt[:500]

    if _hf_inference_api(prompt, out_path):
        logger.info("Generated image via HF API: %s", out_path.name)
        return out_path

    if _hf_gradio_client(prompt, out_path):
        logger.info("Generated image via Gradio: %s", out_path.name)
        return out_path

    logger.warning("Using placeholder image for scene %d", index)
    _placeholder_image(out_path, scene)
    return out_path


def generate_all_scene_images(scenes: list[Scene], run_id: str) -> list[Path]:
    """Generate images for all scenes; return list of paths in order."""
    paths = []
    for i, scene in enumerate(scenes):
        p = generate_scene_image(scene, run_id, i)
        paths.append(p)
    return paths
