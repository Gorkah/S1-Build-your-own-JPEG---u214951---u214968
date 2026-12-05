"""Tests del endpoint /health."""


def test_health_returns_ok(client):
    """GET /health responde 200 con {"status": "ok"}."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
