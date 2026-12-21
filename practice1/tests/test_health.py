"""Tests de los endpoints /health y /health/ffmpeg."""

import httpx
import pytest

import practice1


@pytest.fixture
def mock_ffmpeg(monkeypatch):
    async_client = httpx.AsyncClient
    monkeypatch.setattr(practice1, "FFMPEG_SERVICE_URL", "http://ffmpeg.test:8081")

    def configure(handler):
        def make_client(**kwargs):
            return async_client(transport=httpx.MockTransport(handler), **kwargs)

        monkeypatch.setattr(practice1.httpx, "AsyncClient", make_client)

    return configure


def test_health_returns_ok(client):
    """GET /health responde 200 con {"status": "ok"}."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ffmpeg_health_returns_codecs(client, mock_ffmpeg):
    payload = {"status": "ok", "codecs": ["h264", "aac", "mjpeg"]}

    def respond(request):
        assert request.method == "GET"
        assert request.url == "http://ffmpeg.test:8081/health?codecs=1"
        return httpx.Response(200, json=payload)

    mock_ffmpeg(respond)

    response = client.get("/health/ffmpeg")
    assert response.status_code == 200
    assert response.json() == payload


@pytest.mark.parametrize(
    ("status_code", "content"),
    [(503, b"internal error"), (200, b"not JSON"), (200, b'{"status":"ok","codecs":[]}')],
)
def test_ffmpeg_health_rejects_bad_upstream(client, mock_ffmpeg, status_code, content):
    mock_ffmpeg(lambda _: httpx.Response(status_code, content=content))

    response = client.get("/health/ffmpeg")
    assert response.status_code == 502
    assert response.json() == {"detail": "FFmpeg service unavailable"}


def test_ffmpeg_health_timeout(client, mock_ffmpeg):
    def timeout(request):
        raise httpx.ReadTimeout("FFmpeg timed out", request=request)

    mock_ffmpeg(timeout)

    response = client.get("/health/ffmpeg")
    assert response.status_code == 502
