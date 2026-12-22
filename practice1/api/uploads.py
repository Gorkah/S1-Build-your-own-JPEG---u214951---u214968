"""Upload validation and safe filename helpers."""

from __future__ import annotations

import io
import re
from pathlib import Path

from fastapi import HTTPException, UploadFile
from PIL import Image


def read_image(content: bytes, max_pixels: int) -> Image.Image:
    """Decode an image while enforcing the pixel limit."""
    try:
        image = Image.open(io.BytesIO(content))
        if image.width * image.height > max_pixels:
            raise HTTPException(status_code=413, detail="Image too large")
        image.load()
        return image
    except Image.DecompressionBombError as exc:
        raise HTTPException(status_code=413, detail="Image too large") from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid image",
        ) from exc


async def read_image_upload(file: UploadFile, max_bytes: int, max_pixels: int) -> bytes:
    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail="File too large")
    read_image(content, max_pixels)
    return content


async def read_video_upload(file: UploadFile, max_bytes: int) -> bytes:
    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail="File too large")
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty")
    return content


def safe_stem(filename: str | None) -> str:
    """Return a short filename stem without path or shell characters."""
    return re.sub(r"[^A-Za-z0-9_-]", "", Path(filename or "").stem)[:50] or "video"
