"""Tests de /image/resize y /image/chroma (FFmpeg simulado o caído)."""

import asyncio

import httpx
import pytest

import practice1


def test_resize_ok(client, fake_ffmpeg, make_png):
    """Resize válido -> 200 image/png y llama a /resize con factor y algorithm."""
    response = client.post(
        "/image/resize",
        files={"file": ("in.png", make_png(32, 32), "image/png")},
        data={"factor": "4", "algorithm": "neighbor"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert fake_ffmpeg == [("/resize", {"factor": "4.0", "algorithm": "neighbor"})]


def test_resize_invalid_algorithm(client, make_png):
    """Algoritmo fuera del Literal -> 422."""
    response = client.post(
        "/image/resize",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"algorithm": "lanczos"},
    )
    assert response.status_code == 422


@pytest.mark.parametrize("factor", ["0", "-1", "0.0001", "100", "1e308", "inf", "nan"])
def test_resize_factor_out_of_range(client, make_png, factor):
    """factor fuera de [0.5, 64] o no finito -> 422."""
    response = client.post(
        "/image/resize",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"factor": factor},
    )
    assert response.status_code == 422


def test_resize_factor_min_boundary(client, fake_ffmpeg, make_png):
    """factor=0.5 (límite inferior) -> 200."""
    response = client.post(
        "/image/resize",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"factor": "0.5"},
    )
    assert response.status_code == 200


def test_resize_missing_file(client):
    """Sin fichero -> 422."""
    response = client.post("/image/resize", data={"factor": "2"})
    assert response.status_code == 422


@pytest.mark.parametrize("subsampling", ["4:4:4", "4:2:2", "4:2:0"])
def test_chroma_ok(client, fake_ffmpeg, make_png, subsampling):
    """Chroma válido -> 200 image/png y llama a /chroma con el subsampling."""
    response = client.post(
        "/image/chroma",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"subsampling": subsampling},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert fake_ffmpeg == [("/chroma", {"subsampling": subsampling})]


def test_chroma_invalid_subsampling(client, make_png):
    """Subsampling no permitido (4:1:1) -> 422."""
    response = client.post(
        "/image/chroma",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"subsampling": "4:1:1"},
    )
    assert response.status_code == 422


def test_upload_too_large(client, make_png, monkeypatch):
    """Fichero por encima de MAX_UPLOAD_BYTES -> 413."""
    monkeypatch.setattr(practice1, "MAX_UPLOAD_BYTES", 1000)
    response = client.post(
        "/image/resize",
        files={"file": ("in.bin", b"x" * 1001, "application/octet-stream")},
        data={"factor": "2"},
    )
    assert response.status_code == 413


def test_image_too_many_pixels(client, fake_ffmpeg, make_png, monkeypatch):
    """Imagen por encima de MAX_PIXELS -> 413 sin llamar a FFmpeg."""
    monkeypatch.setattr(practice1, "MAX_PIXELS", 100)
    response = client.post(
        "/image/resize",
        files={"file": ("in.png", make_png(32, 32), "image/png")},
        data={"factor": "2"},
    )
    assert response.status_code == 413
    assert fake_ffmpeg == []


@pytest.mark.parametrize("endpoint", ["/image/resize", "/image/chroma"])
def test_corrupt_file_not_forwarded(client, fake_ffmpeg, endpoint):
    """Bytes que no son imagen -> 400 sin llegar a FFmpeg."""
    data = {"factor": "2"} if "resize" in endpoint else {"subsampling": "4:2:0"}
    response = client.post(
        endpoint,
        files={"file": ("in.bin", b"not an image", "application/octet-stream")},
        data=data,
    )
    assert response.status_code == 400
    assert fake_ffmpeg == []


def test_resize_ffmpeg_down(client, ffmpeg_down, make_png):
    """Con FFmpeg caído, resize devuelve 502."""
    response = client.post(
        "/image/resize",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"factor": "2"},
    )
    assert response.status_code == 502
    detail = response.json()["detail"]
    assert detail == "FFmpeg service unavailable"
    assert "127.0.0.1" not in detail and "ffmpeg:" not in detail


def test_chroma_ffmpeg_down(client, ffmpeg_down, make_png):
    """Con FFmpeg caído, chroma devuelve 502 sin filtrar datos internos."""
    response = client.post(
        "/image/chroma",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"subsampling": "4:2:0"},
    )
    assert response.status_code == 502
    assert response.json()["detail"] == "FFmpeg service unavailable"


def test_ffmpeg_slots_full_returns_503(client, make_png, monkeypatch):
    """Sin huecos en el semáforo -> 503 'Server busy'."""
    monkeypatch.setattr(practice1, "FFMPEG_SLOTS", asyncio.Semaphore(0))
    response = client.post(
        "/image/resize",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"factor": "2"},
    )
    assert response.status_code == 503


def test_upstream_400_is_generic(client, make_png, monkeypatch):
    """Un 4xx de FFmpeg -> 400 con detalle genérico (sin URL interna)."""
    async def fake_post(self, url, **kwargs):
        return httpx.Response(400, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    response = client.post(
        "/image/resize",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"factor": "2"},
    )
    assert response.status_code == 400
    detail = response.json()["detail"]
    assert detail == "FFmpeg could not process the input"
    assert "ffmpeg" not in detail and "8081" not in detail
