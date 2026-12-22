"""Tests de los endpoints /video/* (VIDEO_PATH y FFmpeg simulados)."""

import importlib.util
from pathlib import Path

import pytest
from fastapi import HTTPException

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


@pytest.mark.parametrize(("codec", "ext", "media_type"), [
    ("h264", "mp4", "video/mp4"),
    ("vp8", "webm", "video/webm"), ("vp9", "webm", "video/webm"),
    ("h265", "mp4", "video/mp4"), ("av1", "mp4", "video/mp4"),
])
def test_convert_ok(client, fake_ffmpeg, codec, ext, media_type):
    """Conversión a cada códec -> 200 con media type y nombre esperados."""
    response = client.post(
        "/video/convert",
        files={"file": ("clip.mp4", b"fake video", "video/mp4")},
        data={"codec": codec, "bitrate": "2000"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == media_type
    assert f'filename="clip_{codec}.{ext}"' in response.headers["content-disposition"]
    assert fake_ffmpeg == [("/convert", {"codec": codec, "bitrate": "2000"})]
    assert fake_ffmpeg.kwargs == [{"timeout": 600.0}]


def test_convert_invalid_codec(client):
    """Códec fuera de la lista -> 422."""
    response = client.post(
        "/video/convert",
        files={"file": ("clip.mp4", b"fake video", "video/mp4")},
        data={"codec": "wmv3"},
    )
    assert response.status_code == 422


@pytest.mark.parametrize("bitrate", ["50", "25000", "abc"])
def test_convert_invalid_bitrate(client, bitrate):
    """Bitrate fuera de [100, 20000] o no numérico -> 422."""
    response = client.post(
        "/video/convert",
        files={"file": ("clip.mp4", b"fake video", "video/mp4")},
        data={"codec": "vp9", "bitrate": bitrate},
    )
    assert response.status_code == 422


def test_convert_too_large(client, monkeypatch):
    """Fichero por encima de MAX_VIDEO_UPLOAD_BYTES -> 413."""
    monkeypatch.setattr(practice1, "MAX_VIDEO_UPLOAD_BYTES", 10)
    response = client.post(
        "/video/convert",
        files={"file": ("clip.mp4", b"x" * 11, "video/mp4")},
        data={"codec": "vp8"},
    )
    assert response.status_code == 413


def test_convert_empty_file(client):
    """Fichero vacío -> 400."""
    response = client.post(
        "/video/convert",
        files={"file": ("clip.mp4", b"", "video/mp4")},
        data={"codec": "vp8"},
    )
    assert response.status_code == 400


def test_convert_ffmpeg_error(client, fake_ffmpeg, monkeypatch):
    """Error del servicio FFmpeg -> 502 propagado."""

    async def failing(path, content, params, **kwargs):
        raise HTTPException(status_code=502, detail="FFmpeg service unavailable")

    monkeypatch.setattr(practice1, "_ffmpeg_transform", failing)
    response = client.post(
        "/video/convert",
        files={"file": ("clip.mp4", b"fake video", "video/mp4")},
        data={"codec": "av1"},
    )
    assert response.status_code == 502


def test_convert_sanitizes_filename(client, fake_ffmpeg):
    """Un filename con path traversal -> nombre de salida saneado."""
    response = client.post(
        "/video/convert",
        files={"file": ("../../etc/passwd.mp4", b"fake video", "video/mp4")},
        data={"codec": "vp8"},
    )
    assert response.status_code == 200
    disposition = response.headers["content-disposition"]
    assert ".." not in disposition and "/" not in disposition.split("filename=")[-1]
    assert 'filename="passwd_vp8.webm"' in disposition


def _load_ffmpeg_server():
    """Carga ffmpeg/server.py como módulo para probar su validación."""
    path = Path(__file__).resolve().parents[1] / "ffmpeg" / "server.py"
    if not path.exists():
        pytest.skip("ffmpeg/server.py no está en la imagen de la API")
    spec = importlib.util.spec_from_file_location("ffmpeg_server", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_run_convert_validation():
    """run_convert rechaza códec y bitrate no permitidos antes de llamar a ffmpeg."""
    server = _load_ffmpeg_server()
    with pytest.raises(ValueError):
        server.run_convert(b"x", "mpeg2", 2000)
    with pytest.raises(ValueError):
        server.run_convert(b"x", "vp8", 50)
    with pytest.raises(ValueError):
        server.run_convert(b"x", "vp8", 99999)


def test_build_encode_args_convert_unchanged():
    """build_encode_args sin height/gop produce los mismos args que antes."""
    server = _load_ffmpeg_server()
    for codec, (suffix, video_args, audio_args, extra_args) in (
            server.CONVERT_CODECS.items()):
        out_suffix, args = server.build_encode_args(codec, 2000)
        assert out_suffix == suffix
        assert args == [*video_args, "-b:v", "2000k", *audio_args, *extra_args]


def test_build_encode_args_ladder_rung():
    """Una rung de ladder añade scale, maxrate/bufsize y keyframes cada 2 s."""
    server = _load_ffmpeg_server()
    suffix, args = server.build_encode_args(
        "h264", 2500, height=720, gop_seconds=2)
    assert suffix == "mp4"
    assert args[args.index("-vf") + 1] == "scale=-2:720"
    assert args[args.index("-b:v") + 1] == "2500k"
    assert args[args.index("-maxrate") + 1] == "3750k"
    assert args[args.index("-bufsize") + 1] == "5000k"
    assert "n_forced*2" in args[args.index("-force_key_frames") + 1]
    # Los args de audio y de contenedor de CONVERT_CODECS van al final.
    _s, _v, audio_args, extra_args = server.CONVERT_CODECS["h264"]
    assert args[-len(audio_args) - len(extra_args):] == audio_args + extra_args


def test_ladder_ok(client, fake_ffmpeg):
    """La escalera devuelve un ZIP y reenvía el códec al adaptador."""
    response = client.post(
        "/video/ladder",
        files={"file": ("clip.mp4", b"fake video", "video/mp4")},
        data={"codec": "vp9"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    assert 'filename="clip_vp9_ladder.zip"' in response.headers["content-disposition"]
    assert fake_ffmpeg == [("/ladder", {"codec": "vp9"})]
    assert fake_ffmpeg.kwargs == [{"timeout": 1800.0}]


def test_ladder_default_codec(client, fake_ffmpeg):
    """Sin códec explícito la escalera usa h264."""
    client.post(
        "/video/ladder",
        files={"file": ("clip.mp4", b"fake video", "video/mp4")},
    )
    assert fake_ffmpeg == [("/ladder", {"codec": "h264"})]


def test_ladder_invalid_codec(client):
    """Códec fuera de la lista -> 422."""
    response = client.post(
        "/video/ladder",
        files={"file": ("clip.mp4", b"fake video", "video/mp4")},
        data={"codec": "wmv3"},
    )
    assert response.status_code == 422


def test_ladder_empty_file(client):
    """Fichero vacío -> 400."""
    response = client.post(
        "/video/ladder",
        files={"file": ("clip.mp4", b"", "video/mp4")},
        data={"codec": "h264"},
    )
    assert response.status_code == 400


def test_ladder_too_large(client, monkeypatch):
    """Fichero por encima de MAX_VIDEO_UPLOAD_BYTES -> 413."""
    monkeypatch.setattr(practice1, "MAX_VIDEO_UPLOAD_BYTES", 10)
    response = client.post(
        "/video/ladder",
        files={"file": ("clip.mp4", b"x" * 11, "video/mp4")},
        data={"codec": "h264"},
    )
    assert response.status_code == 413


def test_ladder_ffmpeg_error(client, monkeypatch):
    """Error del servicio FFmpeg -> 502 propagado."""

    async def failing(path, content, params, **kwargs):
        raise HTTPException(status_code=502, detail="FFmpeg service unavailable")

    monkeypatch.setattr(practice1, "_ffmpeg_transform", failing)
    response = client.post(
        "/video/ladder",
        files={"file": ("clip.mp4", b"fake video", "video/mp4")},
        data={"codec": "h264"},
    )
    assert response.status_code == 502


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


@pytest.mark.parametrize("endpoint", ["/video/info", "/video/tracks"])
def test_video_upload_endpoints_reject_empty_file(client, endpoint):
    """Los endpoints que inspeccionan vídeos rechazan archivos vacíos."""
    response = client.post(
        endpoint,
        files={"file": ("v.mp4", b"", "video/mp4")},
    )
    assert response.status_code == 400


@pytest.mark.parametrize("endpoint", ["/video/info", "/video/tracks"])
def test_video_upload_endpoints_reject_oversized_file(client, monkeypatch, endpoint):
    """Los endpoints que inspeccionan vídeos aplican el límite común."""
    monkeypatch.setattr(practice1, "MAX_VIDEO_UPLOAD_BYTES", 10)
    response = client.post(
        endpoint,
        files={"file": ("v.mp4", b"x" * 11, "video/mp4")},
    )
    assert response.status_code == 413
