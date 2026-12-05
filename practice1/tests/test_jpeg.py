"""Tests de /jpeg/encode con el códec real de S1 (sin mocks)."""

import io

import numpy as np
from PIL import Image

import practice1


def _encode(client, png, quality):
    return client.post(
        "/jpeg/encode",
        files={"file": ("in.png", png, "image/png")},
        data={"quality": str(quality)},
    )


def test_encode_returns_metrics(client, make_png):
    """Imagen 64x64 -> 200 con quality/size/psnr/width/height coherentes."""
    response = _encode(client, make_png(64, 64), 50)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"quality", "size", "psnr", "width", "height"}
    assert body["quality"] == 50
    assert body["size"] > 0
    assert body["psnr"] > 0
    assert body["width"] == 64
    assert body["height"] == 64


def test_higher_quality_not_worse_psnr(client, make_png):
    """PSNR con quality=90 >= PSNR con quality=10."""
    png = make_png(64, 64)
    psnr_low = _encode(client, png, 10).json()["psnr"]
    psnr_high = _encode(client, png, 90).json()["psnr"]
    assert psnr_high >= psnr_low


def test_non_image_rejected(client):
    """Bytes que no son imagen -> 400."""
    response = client.post(
        "/jpeg/encode",
        files={"file": ("in.bin", b"not an image", "application/octet-stream")},
        data={"quality": "50"},
    )
    assert response.status_code == 400


def test_bomb_returns_413(client, make_png, monkeypatch):
    """Imagen por encima de MAX_IMAGE_PIXELS -> 413 (DecompressionBombError)."""
    monkeypatch.setattr(practice1.Image, "MAX_IMAGE_PIXELS", 100)
    response = client.post(
        "/jpeg/encode",
        files={"file": ("in.png", make_png(32, 32), "image/png")},
        data={"quality": "50"},
    )
    assert response.status_code == 413


def test_lossless_image_psnr_null(client):
    """Imagen uniforme -> 200 con psnr null (antes: 500 por inf no serializable)."""
    buf = io.BytesIO()
    Image.fromarray(np.full((64, 64), 100, np.uint8)).save(buf, format="PNG")
    response = _encode(client, buf.getvalue(), 50)
    assert response.status_code == 200
    assert response.json()["psnr"] is None


def test_too_many_pixels_returns_413(client, make_png, monkeypatch):
    """Imagen por encima de MAX_PIXELS -> 413 (rechazada antes de decodificar)."""
    monkeypatch.setattr(practice1, "MAX_PIXELS", 100)
    response = client.post(
        "/jpeg/encode",
        files={"file": ("in.png", make_png(32, 32), "image/png")},
        data={"quality": "50"},
    )
    assert response.status_code == 413


def test_battle_bomb_returns_413(client, make_png, monkeypatch):
    """La misma bomba en /battle -> 413."""
    monkeypatch.setattr(practice1.Image, "MAX_IMAGE_PIXELS", 100)
    response = client.post(
        "/battle",
        files={"file": ("in.png", make_png(32, 32), "image/png")},
        data={"target_size": "5000"},
    )
    assert response.status_code == 413


def test_quality_out_of_range(client, make_png):
    """quality 0 y 101 -> 422."""
    for quality in (0, 101):
        response = _encode(client, make_png(), quality)
        assert response.status_code == 422
