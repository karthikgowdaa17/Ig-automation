"""Optional local ffmpeg helpers for preparing Instagram Reels (1080x1920, H.264/AAC)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Optional


def ffmpeg_path() -> Optional[str]:
    return shutil.which("ffmpeg")


def normalize_to_reel(
    input_path: Path,
    output_path: Path,
    max_duration_seconds: int = 90,
) -> Path:
    """Convert any video into Instagram Reels specs: 1080x1920 9:16 H.264/AAC yuv420p +faststart."""
    binary = ffmpeg_path()
    if not binary:
        raise RuntimeError("ffmpeg is not installed or not on PATH.")
    if not input_path.exists():
        raise FileNotFoundError(f"Input video not found: {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    vf = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,setsar=1,fps=30,format=yuv420p"
    )
    cmd = [
        binary,
        "-y",
        "-i",
        str(input_path),
        "-t",
        str(max_duration_seconds),
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "23",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-ar",
        "44100",
        "-movflags",
        "+faststart",
        str(output_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\n{result.stderr[-1000:]}")
    return output_path


def ffmpeg_supports_drawtext() -> bool:
    binary = ffmpeg_path()
    if not binary:
        return False
    res = subprocess.run([binary, "-hide_banner", "-filters"], capture_output=True, text=True)
    return " drawtext " in res.stdout
