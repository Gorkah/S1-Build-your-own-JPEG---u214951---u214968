"""Tests de /image/resize y /image/chroma (FFmpeg simulado o caído)."""

import pytest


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


def test_resize_factor_zero(client, make_png):
    """factor <= 0 -> 422."""
    response = client.post(
        "/image/resize",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"factor": "0"},
    )
    assert response.status_code == 422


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


def test_resize_ffmpeg_down(client, ffmpeg_down, make_png):
    """Con FFmpeg caído, resize devuelve 502."""
    response = client.post(
        "/image/resize",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"factor": "2"},
    )
    assert response.status_code == 502


def test_chroma_ffmpeg_down(client, ffmpeg_down, make_png):
    """Con FFmpeg caído, chroma devuelve 502."""
    response = client.post(
        "/image/chroma",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"subsampling": "4:2:0"},
    )
    assert response.status_code == 502
