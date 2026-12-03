"""FastAPI endpoints for Practice 1."""

from __future__ import annotations

import io
import math
import sys
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from PIL import Image

S1_DIR = next(
    candidate for candidate in (
        Path(__file__).resolve().parent / "S1",
        Path(__file__).resolve().parents[1] / "S1",
    ) if (candidate / "services").exists()
)
if str(S1_DIR) not in sys.path:
    sys.path.insert(0, str(S1_DIR))
from services.jpeg_image_codec import JPEGImageCodec  # noqa: E402

app = FastAPI(title="S1 Practice 1 API", version="1.0.0")


class RGBRequest(BaseModel):
    rgb: list[float] = Field(..., min_length=3, max_length=3)


class RGBResponse(BaseModel):
    yuv: list[float]


def _read_image(content: bytes) -> Image.Image:
    try:
        image = Image.open(io.BytesIO(content))
        image.load()
        return image
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid image") from exc


def _to_png(image: Image.Image) -> bytes:
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/color/rgb-to-yuv", response_model=RGBResponse)
def rgb_to_yuv(payload: RGBRequest):
    if any(channel < 0 or channel > 255 for channel in payload.rgb):
        raise HTTPException(status_code=422, detail="RGB values must be between 0 and 255")
    r, g, b = payload.rgb
    return {"yuv": [
        0.257 * r + 0.504 * g + 0.098 * b + 16,
        -0.148 * r - 0.291 * g + 0.439 * b + 128,
        0.439 * r - 0.368 * g - 0.071 * b + 128,
    ]}


@app.post("/image/resize", response_class=Response)
async def resize_image(
    file: Annotated[UploadFile, File(...)],
    factor: Annotated[float, Form(gt=0)] = 2,
    algorithm: Annotated[Literal["bicubic", "neighbor"], Form()] = "bicubic",
):
    image = _read_image(await file.read())
    width = max(1, round(image.width / factor))
    height = max(1, round(image.height / factor))
    resampling = Image.Resampling.NEAREST if algorithm == "neighbor" else Image.Resampling.BICUBIC
    resized = image.resize((width, height), resampling=resampling)
    return Response(content=_to_png(resized), media_type="image/png")


@app.post("/image/chroma", response_class=Response)
async def chroma_subsampling(
    file: Annotated[UploadFile, File(...)],
    subsampling: Annotated[Literal["4:4:4", "4:2:2", "4:2:0"], Form()] = "4:4:4",
):
    image = _read_image(await file.read()).convert("RGB")
    if subsampling == "4:4:4":
        result = image
    else:
        y, cb, cr = image.convert("YCbCr").split()
        chroma_width = max(1, math.ceil(image.width / 2))
        chroma_height = image.height if subsampling == "4:2:2" else max(1, math.ceil(image.height / 2))
        cb = cb.resize((chroma_width, chroma_height), Image.Resampling.BOX).resize(image.size, Image.Resampling.BILINEAR)
        cr = cr.resize((chroma_width, chroma_height), Image.Resampling.BOX).resize(image.size, Image.Resampling.BILINEAR)
        result = Image.merge("YCbCr", (y, cb, cr)).convert("RGB")
    return Response(content=_to_png(result), media_type="image/png")


@app.post("/jpeg/encode")
async def jpeg_encode(
    file: Annotated[UploadFile, File(...)],
    quality: Annotated[int, Form(ge=1, le=100)] = 50,
):
    original = np.asarray(_read_image(await file.read()).convert("L"), dtype=np.uint8)
    codec = JPEGImageCodec(quality)
    compressed = codec.encode_image(original)
    reconstructed = codec.decode_image(compressed)
    saved_pixels = np.clip(np.rint(reconstructed), 0, 255).astype(np.uint8)
    mse = np.mean((original.astype(float) - saved_pixels.astype(float)) ** 2)
    psnr = float("inf") if mse == 0 else float(10 * np.log10((255 ** 2) / mse))
    return {
        "quality": quality,
        "size": codec.compressed_size(compressed),
        "psnr": psnr,
        "width": int(original.shape[1]),
        "height": int(original.shape[0]),
    }
