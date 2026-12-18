"""Tests de los endpoints /video/* (VIDEO_PATH y FFmpeg simulados)."""

import pytest

import practice1


@pytest.fixture
def no_video(monkeypatch):
    """Simula que el MP4 fuente no existe."""
    monkeypatch.setattr(practice1, "VIDEO_PATH", None)


@pytest.fixture
def fake_video(tmp_path, monkeypatch):
    """Apunta VIDEO_PATH a un fichero falso existente."""
    video = tmp_path / "fake.mp4"
    video.write_bytes(b"fake video bytes")
    monkeypatch.setattr(practice1, "VIDEO_PATH", video)
    return video


def test_resolution_without_video(client, no_video):
    """Sin VIDEO_PATH -> 503."""
    response = client.post("/video/resolution", data={"width": "640", "height": "360"})
    assert response.status_code == 503


def test_chroma_without_video(client, no_video):
    """Sin VIDEO_PATH -> 503."""
    response = client.post("/video/chroma", data={"subsampling": "4:2:0"})
    assert response.status_code == 503


def test_bbb_container_without_video(client, no_video):
    """Sin VIDEO_PATH -> 503."""
    response = client.post("/video/bbb-container")
    assert response.status_code == 503


def test_resolution_ok(client, fake_video, fake_ffmpeg):
    """Con vídeo -> 200 video/mp4, Content-Disposition y llamada a /resolution."""
    response = client.post("/video/resolution", data={"width": "640", "height": "360"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert 'filename="bbb_640x360.mp4"' in response.headers["content-disposition"]
    assert fake_ffmpeg == [("/resolution", {"width": "640", "height": "360"})]


def test_chroma_ok(client, fake_video, fake_ffmpeg):
    """Con vídeo -> 200 video/mp4, nombre seguro y llamada a /video-chroma."""
    response = client.post("/video/chroma", data={"subsampling": "4:2:0"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert 'filename="bbb_4-2-0.mp4"' in response.headers["content-disposition"]
    assert fake_ffmpeg == [("/video-chroma", {"subsampling": "4:2:0"})]


def test_bbb_container_ok(client, fake_video, fake_ffmpeg):
    """Con vídeo -> 200 video/mp4 como adjunto y llamada a /bbb-package."""
    response = client.post("/video/bbb-container")
    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert 'filename="bbb_20s_4tracks.mp4"' in response.headers["content-disposition"]
    assert fake_ffmpeg == [("/bbb-package", {})]


def test_motion_vectors_without_video(client, no_video):
    """Sin VIDEO_PATH -> 503."""
    response = client.post("/video/motion-vectors")
    assert response.status_code == 503


def test_motion_vectors_ok(client, fake_video, fake_ffmpeg):
    """Con vídeo -> 200 video/mp4, nombre inline y llamada a /motion-vectors."""
    response = client.post("/video/motion-vectors")
    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert 'filename="bbb_motion_vectors.mp4"' in response.headers["content-disposition"]
    assert fake_ffmpeg == [("/motion-vectors", {})]


def test_yuv_histogram_without_video(client, no_video):
    """Sin VIDEO_PATH -> 503."""
    response = client.post("/video/yuv-histogram")
    assert response.status_code == 503


def test_yuv_histogram_ok(client, fake_video, fake_ffmpeg):
    """Con vídeo -> 200 video/mp4, nombre inline y llamada a /yuv-histogram."""
    response = client.post("/video/yuv-histogram")
    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert 'filename="bbb_yuv_histogram.mp4"' in response.headers["content-disposition"]
    assert fake_ffmpeg == [("/yuv-histogram", {})]


def test_gop_without_video(client, no_video):
    """Sin VIDEO_PATH -> 503."""
    response = client.post("/video/gop", data={"gop": "30", "bframes": "3"})
    assert response.status_code == 503


def test_gop_ok(client, fake_video, fake_ffmpeg):
    """Con vídeo -> 200 JSON y llamada a /gop con gop y bframes."""
    response = client.post("/video/gop", data={"gop": "30", "bframes": "3"})
    assert response.status_code == 200
    assert fake_ffmpeg == [("/gop", {"gop": "30", "bframes": "3"})]


def test_gop_invalid_params(client, fake_video):
    """gop=0 y bframes=17 -> 422."""
    assert client.post("/video/gop", data={"gop": "0", "bframes": "2"}).status_code == 422
    assert client.post("/video/gop", data={"gop": "30", "bframes": "17"}).status_code == 422


def test_video_info_passthrough(client, fake_ffmpeg):
    """POST /video/info devuelve el JSON del servicio y llama a /video-info."""
    response = client.post(
        "/video/info",
        files={"file": ("v.mp4", b"fake video bytes", "video/mp4")},
    )
    assert response.status_code == 200
    assert response.json()["jpeg"]["psnr"] == 30.0
    assert fake_ffmpeg == [("/video-info", {})]


def test_video_tracks_passthrough(client, fake_ffmpeg):
    """POST /video/tracks devuelve el JSON del servicio y llama a /track-info."""
    response = client.post(
        "/video/tracks",
        files={"file": ("v.mp4", b"fake video bytes", "video/mp4")},
    )
    assert response.status_code == 200
    assert response.json()["jpeg2000"]["ssim"] == 0.95
    assert fake_ffmpeg == [("/track-info", {})]
