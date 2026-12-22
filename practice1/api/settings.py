"""Runtime configuration and resource discovery for the API."""

from __future__ import annotations

import os
from pathlib import Path

VIDEO_NAME = "bbb_sunflower_1080p_30fps_normal.mp4"
DEFAULT_FFMPEG_URL = "http://ffmpeg:8081"
DEFAULT_MAX_UPLOAD_BYTES = 20 * 1024 * 1024
DEFAULT_MAX_VIDEO_UPLOAD_BYTES = 200 * 1024 * 1024
DEFAULT_MAX_PIXELS = 4096 * 4096


def find_s1_dir(module_file: str | Path) -> Path:
    """Find the S1 services directory in local and container layouts."""
    module_path = Path(module_file).resolve()
    candidates = (
        module_path.parent / "S1",
        module_path.parents[1] / "S1",
    )
    for candidate in candidates:
        if (candidate / "services").exists():
            return candidate
    raise RuntimeError("Could not locate the S1 services directory")


def find_video(module_file: str | Path) -> Path | None:
    """Find the bundled Big Buck Bunny file, if it is mounted."""
    module_path = Path(module_file).resolve()
    candidates = (
        module_path.parent / "S2" / VIDEO_NAME,
        module_path.parents[1] / "S2" / VIDEO_NAME,
    )
    return next((candidate for candidate in candidates if candidate.exists()), None)


def cors_origins() -> list[str]:
    """Read and normalize the frontend origins allowed by CORS."""
    configured = os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    return [origin.strip() for origin in configured.split(",") if origin.strip()]


def streams_dir(module_file: str | Path) -> Path:
    """Directory where /video/hls bundles are unpacked and served."""
    return Path(os.getenv(
        "STREAMS_DIR", Path(module_file).resolve().parent / "streams"))
