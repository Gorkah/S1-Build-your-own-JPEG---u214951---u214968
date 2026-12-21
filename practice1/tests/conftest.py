"""Fixtures compartidas para los tests de la API de Practice 1."""

import io

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

import practice1


def _png_bytes(width=32, height=32, mode="RGB"):
    """Genera un PNG en memoria con un degradado determinista."""
    y, x = np.indices((height, width))
    gradient = ((x + y) * 255 // max(width + height - 2, 1)).astype(np.uint8)
    if mode == "RGB":
        red = (x * 255 // max(width - 1, 1)).astype(np.uint8)
        array = np.stack([red, gradient, 255 - gradient], axis=-1)
    else:
        array = gradient
    output = io.BytesIO()
    Image.fromarray(array).save(output, format="PNG")
    return output.getvalue()


@pytest.fixture
def client():
    """Cliente de pruebas sobre la app FastAPI."""
    return TestClient(practice1.app)


@pytest.fixture
def make_png():
    """Factoría: make_png(width, height, mode) -> bytes de un PNG en memoria."""
    return _png_bytes


class _CallLog(list):
    """Registro de llamadas al FFmpeg falso: tuplas (path, params); .kwargs por llamada."""
    kwargs: list[dict]


@pytest.fixture
def fake_ffmpeg(monkeypatch):
    """Sustituye los helpers FFmpeg por falsos que registran (path, params)."""
    calls = _CallLog()
    calls.kwargs = []
    canned_png = _png_bytes(8, 8)

    async def fake_transform(path, content, params, **kwargs):
        calls.append((path, dict(params)))
        calls.kwargs.append(kwargs)
        return canned_png

    async def fake_json(path, content, params):
        calls.append((path, dict(params)))
        return {
            "target_size": params.get("target_size"),
            "jpeg": {"psnr": 30.0, "ssim": 0.9},
            "jpeg2000": {"psnr": 32.0, "ssim": 0.95},
        }

    monkeypatch.setattr(practice1, "_ffmpeg_transform", fake_transform)
    monkeypatch.setattr(practice1, "_ffmpeg_json", fake_json)
    return calls


@pytest.fixture
def ffmpeg_down(monkeypatch):
    """Apunta el servicio FFmpeg a un puerto cerrado -> los helpers lanzan 502."""
    monkeypatch.setattr(practice1, "FFMPEG_SERVICE_URL", "http://127.0.0.1:9")
