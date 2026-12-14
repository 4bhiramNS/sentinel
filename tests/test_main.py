from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root():
    response = client.get("/")

    assert response.status_code == 200
    assert (
        response.json()["message"]
        == "Welcome to Sentinel! This is a powerful tool for monitoring your APIs."
    )
    assert response.json()["version"] == "0.1.0"


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["service"] == "Sentinel is running smoothly"


def test_invalid_endpoint():
    response = client.get("/invalid")

    assert response.status_code == 404
