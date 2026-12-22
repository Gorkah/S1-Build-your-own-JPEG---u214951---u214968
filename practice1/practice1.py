"""FastAPI endpoints for Practice 1."""

from __future__ import annotations

import asyncio
import logging
import mimetypes
import os
import re
import shutil
import sys
import uuid
import zipfile
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image

from api.images import to_png
from api.models import FFmpegHealthResponse, RGBRequest, RGBResponse
from api.settings import (
    DEFAULT_FFMPEG_URL,
    DEFAULT_MAX_PIXELS,
    DEFAULT_MAX_UPLOAD_BYTES,
    DEFAULT_MAX_VIDEO_UPLOAD_BYTES,
    cors_origins,
    find_s1_dir,
    find_video,
    streams_dir,
)
from api.streams import extract_hls_bundle
from api.uploads import read_image, read_image_upload, read_video_upload, safe_stem

S1_DIR = find_s1_dir(__file__)
if str(S1_DIR) not in sys.path:
    sys.path.insert(0, str(S1_DIR))
from services.jpeg_image_codec import JPEGImageCodec  # noqa: E402

app = FastAPI(title="S1 Practice 1 API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
logger = logging.getLogger(__name__)
FFMPEG_SERVICE_URL = os.getenv("FFMPEG_SERVICE_URL", DEFAULT_FFMPEG_URL)
MAX_UPLOAD_BYTES = DEFAULT_MAX_UPLOAD_BYTES
MAX_VIDEO_UPLOAD_BYTES = DEFAULT_MAX_VIDEO_UPLOAD_BYTES
MAX_PIXELS = DEFAULT_MAX_PIXELS
MAX_FFMPEG_JOBS = int(os.getenv("MAX_FFMPEG_JOBS", "4"))
FFMPEG_SLOTS = asyncio.Semaphore(MAX_FFMPEG_JOBS)
VIDEO_PATH = find_video(__file__)
# HLS bundles produced by /video/hls are unpacked here and served statically.
STREAMS_DIR = streams_dir(__file__)
# Windows' mimetypes registry does not always know the HLS types.
mimetypes.add_type("application/vnd.apple.mpegurl", ".m3u8")
mimetypes.add_type("video/mp2t", ".ts")


def _read_image(content: bytes) -> Image.Image:
    return read_image(content, MAX_PIXELS)


def _to_png(image: Image.Image) -> bytes:
    return to_png(image)


async def _read_upload(file: UploadFile) -> bytes:
    return await read_image_upload(file, MAX_UPLOAD_BYTES, MAX_PIXELS)


async def _read_video_upload(file: UploadFile) -> bytes:
    return await read_video_upload(file, MAX_VIDEO_UPLOAD_BYTES)


def _safe_stem(filename: str | None) -> str:
    return safe_stem(filename)


async def _ffmpeg_transform(
    path: str, content: bytes, params: dict[str, str], timeout: float = 30.0
) -> bytes:
    return await _ffmpeg_request(path, content, params, timeout=timeout)


async def _ffmpeg_request(
    path: str,
    content: bytes,
    params: dict[str, str],
    *,
    timeout: float,
    as_json: bool = False,
):
    if FFMPEG_SLOTS.locked():
        raise HTTPException(status_code=503, detail="Server busy, try again later")
    async with FFMPEG_SLOTS:
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{FFMPEG_SERVICE_URL}{path}",
                    content=content,
                    params=params,
                )
                response.raise_for_status()
                return response.json() if as_json else response.content
        except httpx.HTTPStatusError as exc:
            logger.warning("FFmpeg %s rejected the request: %s", path, exc)
            if exc.response.status_code < 500:
                raise HTTPException(status_code=400, detail="FFmpeg could not process the input") from exc
            raise HTTPException(status_code=502, detail="FFmpeg service unavailable") from exc
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("FFmpeg %s failed: %s", path, exc)
            raise HTTPException(status_code=502, detail="FFmpeg service unavailable") from exc


async def _ffmpeg_json(path: str, content: bytes, params: dict[str, str]) -> dict:
    return await _ffmpeg_request(path, content, params, timeout=120.0, as_json=True)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get(
    "/health/ffmpeg",
    response_model=FFmpegHealthResponse,
    responses={502: {"description": "FFmpeg service unavailable"}},
)
async def ffmpeg_health():
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{FFMPEG_SERVICE_URL}/health", params={"codecs": "1"})
            response.raise_for_status()
            return FFmpegHealthResponse.model_validate(response.json())
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("FFmpeg health check failed: %s", exc)
        raise HTTPException(status_code=502, detail="FFmpeg service unavailable") from exc


@app.post("/color/rgb-to-yuv", response_model=RGBResponse)
def rgb_to_yuv(payload: RGBRequest):
    r, g, b = payload.rgb
    return {"yuv": [
        0.257 * r + 0.504 * g + 0.098 * b + 16,
        -0.148 * r - 0.291 * g + 0.439 * b + 128,
        0.439 * r - 0.368 * g - 0.071 * b + 128,
    ]}


@app.post("/image/resize", response_class=Response)
async def resize_image(
    file: Annotated[UploadFile, File(...)],
    factor: Annotated[float, Form(ge=0.5, le=64, allow_inf_nan=False)] = 2,
    algorithm: Annotated[Literal["bicubic", "neighbor"], Form()] = "bicubic",
):
    result = await _ffmpeg_transform(
        "/resize",
        await _read_upload(file),
        {"factor": str(factor), "algorithm": algorithm},
    )
    return Response(content=result, media_type="image/png")


@app.post("/image/chroma", response_class=Response)
async def chroma_subsampling(
    file: Annotated[UploadFile, File(...)],
    subsampling: Annotated[Literal["4:4:4", "4:2:2", "4:2:0"], Form()] = "4:4:4",
):
    result = await _ffmpeg_transform(
        "/chroma",
        await _read_upload(file),
        {"subsampling": subsampling},
    )
    return Response(content=result, media_type="image/png")


@app.post("/jpeg/encode")
async def jpeg_encode(
    file: Annotated[UploadFile, File(...)],
    quality: Annotated[int, Form(ge=1, le=100)] = 50,
):
    original = np.asarray(_read_image(await _read_upload(file)).convert("L"), dtype=np.uint8)
    codec = JPEGImageCodec(quality)
    compressed = codec.encode_image(original)
    reconstructed = codec.decode_image(compressed)
    saved_pixels = np.clip(np.rint(reconstructed), 0, 255).astype(np.uint8)
    mse = np.mean((original.astype(float) - saved_pixels.astype(float)) ** 2)
    psnr = None if mse == 0 else float(10 * np.log10((255 ** 2) / mse))
    return {
        "quality": quality,
        "size": codec.compressed_size(compressed),
        "psnr": psnr,
        "width": int(original.shape[1]),
        "height": int(original.shape[0]),
    }


@app.post("/battle")
async def jpeg_battle(
    file: Annotated[UploadFile, File(...)],
    target_size: Annotated[int, Form(gt=0)],
):
    content = await _read_upload(file)
    return await _ffmpeg_json("/battle", content, {"target_size": str(target_size)})


@app.post("/video/resolution", response_class=Response)
async def change_video_resolution(
    width: Annotated[int, Form(gt=0, le=3840)],
    height: Annotated[int, Form(gt=0, le=2160)],
):
    if VIDEO_PATH is None:
        raise HTTPException(status_code=503, detail="Video file not available")
    result = await _ffmpeg_transform(
        "/resolution",
        VIDEO_PATH.read_bytes(),
        {"width": str(width), "height": str(height)},
    )
    return Response(
        content=result,
        media_type="video/mp4",
        headers={"Content-Disposition": f'inline; filename="bbb_{width}x{height}.mp4"'},
    )


@app.post("/video/chroma", response_class=Response)
async def change_video_chroma(
    subsampling: Annotated[Literal["4:4:4", "4:2:2", "4:2:0"], Form()],
):
    if VIDEO_PATH is None:
        raise HTTPException(status_code=503, detail="Video file not available")
    result = await _ffmpeg_transform(
        "/video-chroma",
        VIDEO_PATH.read_bytes(),
        {"subsampling": subsampling},
    )
    safe_name = subsampling.replace(":", "-")
    return Response(
        content=result,
        media_type="video/mp4",
        headers={"Content-Disposition": f'inline; filename="bbb_{safe_name}.mp4"'},
    )


@app.post("/video/info")
async def video_info(file: Annotated[UploadFile, File(...)]):
    return await _ffmpeg_json("/video-info", await _read_video_upload(file), {})


@app.post("/video/tracks")
async def video_tracks(file: Annotated[UploadFile, File(...)]):
    return await _ffmpeg_json("/track-info", await _read_video_upload(file), {})


@app.post("/video/motion-vectors", response_class=Response)
async def motion_vectors():
    if VIDEO_PATH is None:
        raise HTTPException(status_code=503, detail="Video file not available")
    result = await _ffmpeg_transform(
        "/motion-vectors", VIDEO_PATH.read_bytes(), {}, timeout=300.0
    )
    return Response(
        content=result,
        media_type="video/mp4",
        headers={"Content-Disposition": 'inline; filename="bbb_motion_vectors.mp4"'},
    )


@app.post("/video/yuv-histogram", response_class=Response)
async def yuv_histogram():
    if VIDEO_PATH is None:
        raise HTTPException(status_code=503, detail="Video file not available")
    result = await _ffmpeg_transform(
        "/yuv-histogram", VIDEO_PATH.read_bytes(), {}, timeout=300.0
    )
    return Response(
        content=result,
        media_type="video/mp4",
        headers={"Content-Disposition": 'inline; filename="bbb_yuv_histogram.mp4"'},
    )


@app.post("/video/gop")
async def gop_explorer(
    gop: Annotated[int, Form(ge=1, le=600)] = 250,
    bframes: Annotated[int, Form(ge=0, le=16)] = 2,
):
    if VIDEO_PATH is None:
        raise HTTPException(status_code=503, detail="Video file not available")
    return await _ffmpeg_json(
        "/gop", VIDEO_PATH.read_bytes(), {"gop": str(gop), "bframes": str(bframes)}
    )


CONVERT_CONTAINERS = {
    "h264": ("mp4", "video/mp4"),
    "vp8": ("webm", "video/webm"),
    "vp9": ("webm", "video/webm"),
    "h265": ("mp4", "video/mp4"),
    "av1": ("mp4", "video/mp4"),
}


@app.post("/video/convert", response_class=Response)
async def convert_video(
    file: Annotated[UploadFile, File(...)],
    codec: Annotated[Literal["h264", "vp8", "vp9", "h265", "av1"], Form()],
    bitrate: Annotated[int, Form(ge=100, le=20000)] = 2000,
):
    content = await _read_video_upload(file)
    result = await _ffmpeg_transform(
        "/convert",
        content,
        {"codec": codec, "bitrate": str(bitrate)},
        timeout=600.0,
    )
    stem = _safe_stem(file.filename)
    extension, media_type = CONVERT_CONTAINERS[codec]
    return Response(
        content=result,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{stem}_{codec}.{extension}"'
        },
    )


@app.post("/video/ladder", response_class=Response)
async def video_ladder(
    file: Annotated[UploadFile, File(...)],
    codec: Annotated[Literal["h264", "vp8", "vp9", "h265", "av1"], Form()] = "h264",
):
    content = await _read_video_upload(file)
    result = await _ffmpeg_transform(
        "/ladder", content, {"codec": codec}, timeout=1800.0
    )
    stem = _safe_stem(file.filename)
    return Response(
        content=result,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{stem}_{codec}_ladder.zip"'
        },
    )


@app.post("/video/hls")
async def video_hls(file: Annotated[UploadFile, File(...)]):
    content = await _read_video_upload(file)
    bundle = await _ffmpeg_transform("/hls", content, {}, timeout=1800.0)
    stream_id = uuid.uuid4().hex
    destination = STREAMS_DIR / stream_id
    try:
        extract_hls_bundle(bundle, destination)
        if not (destination / "master.m3u8").exists():
            raise ValueError("Stream bundle has no master.m3u8")
    except (ValueError, zipfile.BadZipFile):
        shutil.rmtree(destination, ignore_errors=True)
        raise HTTPException(status_code=502, detail="Invalid stream bundle")
    master = (destination / "master.m3u8").read_text()
    variants = [
        {"resolution": resolution, "uri": uri}
        for resolution, uri in re.findall(
            r"#EXT-X-STREAM-INF:[^\n]*RESOLUTION=(\d+x\d+)[^\n]*\n([^\n]+)",
            master)
    ]
    return {
        "id": stream_id,
        "master_url": f"/streams/{stream_id}/master.m3u8",
        "player_url": f"/player?src=/streams/{stream_id}/master.m3u8",
        "variants": variants,
    }


@app.get("/player", response_class=FileResponse)
async def player():
    return FileResponse(Path(__file__).resolve().parent / "static" / "player.html")


@app.post("/video/bbb-container", response_class=Response)
async def bbb_container():
    if VIDEO_PATH is None:
        raise HTTPException(status_code=503, detail="Video file not available")
    result = await _ffmpeg_transform("/bbb-package", VIDEO_PATH.read_bytes(), {})
    return Response(
        content=result,
        media_type="video/mp4",
        headers={"Content-Disposition": 'attachment; filename="bbb_20s_4tracks.mp4"'},
    )


# Static mount for the HLS bundles produced by /video/hls.
STREAMS_DIR.mkdir(parents=True, exist_ok=True)
streams_app = StaticFiles(directory=str(STREAMS_DIR))
app.mount("/streams", streams_app, name="streams")
