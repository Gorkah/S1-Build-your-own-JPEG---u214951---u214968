"""Tests del endpoint /battle (FFmpeg simulado o caído)."""


def test_battle_ok(client, fake_ffmpeg, make_png):
    """Imagen válida -> 200, JSON del servicio y llamada a /battle con target_size."""
    response = client.post(
        "/battle",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"target_size": "5000"},
    )
    assert response.status_code == 200
    assert response.json() == {
        "target_size": "5000",
        "jpeg": {"psnr": 30.0, "ssim": 0.9},
        "jpeg2000": {"psnr": 32.0, "ssim": 0.95},
    }
    assert fake_ffmpeg == [("/battle", {"target_size": "5000"})]


def test_battle_non_image(client, fake_ffmpeg):
    """Bytes que no son imagen -> 400 (se valida antes de llamar a FFmpeg)."""
    response = client.post(
        "/battle",
        files={"file": ("in.bin", b"not an image", "application/octet-stream")},
        data={"target_size": "5000"},
    )
    assert response.status_code == 400
    assert fake_ffmpeg == []


def test_battle_target_size_zero(client, make_png):
    """target_size <= 0 -> 422."""
    response = client.post(
        "/battle",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"target_size": "0"},
    )
    assert response.status_code == 422


def test_battle_missing_target_size(client, make_png):
    """Sin target_size -> 422."""
    response = client.post(
        "/battle",
        files={"file": ("in.png", make_png(), "image/png")},
    )
    assert response.status_code == 422


def test_battle_ffmpeg_down(client, ffmpeg_down, make_png):
    """Con FFmpeg caído -> 502."""
    response = client.post(
        "/battle",
        files={"file": ("in.png", make_png(), "image/png")},
        data={"target_size": "5000"},
    )
    assert response.status_code == 502
    detail = response.json()["detail"]
    assert detail == "FFmpeg service unavailable"
    assert "127.0.0.1" not in detail and "ffmpeg:" not in detail
