"""Tests del endpoint /color/rgb-to-yuv."""

import pytest


def test_black_maps_to_yuv_floor(client):
    """RGB (0,0,0) -> YUV [16, 128, 128]."""
    response = client.post("/color/rgb-to-yuv", json={"rgb": [0, 0, 0]})
    assert response.status_code == 200
    assert response.json()["yuv"] == pytest.approx([16, 128, 128], abs=0.1)


def test_white_maps_to_yuv_ceiling(client):
    """RGB (255,255,255) -> YUV ~[235, 128, 128]."""
    response = client.post("/color/rgb-to-yuv", json={"rgb": [255, 255, 255]})
    assert response.status_code == 200
    assert response.json()["yuv"] == pytest.approx([235.045, 128, 128], abs=0.1)


def test_value_above_255_rejected(client):
    """Un canal > 255 devuelve 422."""
    response = client.post("/color/rgb-to-yuv", json={"rgb": [300, 0, 0]})
    assert response.status_code == 422


def test_negative_value_rejected(client):
    """Un canal negativo devuelve 422."""
    response = client.post("/color/rgb-to-yuv", json={"rgb": [-1, 0, 0]})
    assert response.status_code == 422


def test_nan_rejected(client):
    """NaN cuela por el chequeo manual -> ahora pydantic lo rechaza con 422."""
    response = client.post(
        "/color/rgb-to-yuv",
        content=b'{"rgb":[NaN,0,0]}',
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422


def test_wrong_length_rejected(client):
    """Menos de 3 componentes devuelve 422."""
    response = client.post("/color/rgb-to-yuv", json={"rgb": [0, 0]})
    assert response.status_code == 422
