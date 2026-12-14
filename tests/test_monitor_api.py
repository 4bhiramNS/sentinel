import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_repository
from app.main import app
from app.repositories.memory_monitor import InMemoryMonitorRepository


@pytest.fixture
def client():
    repository = InMemoryMonitorRepository()

    async def override_get_repository():
        return repository

    app.dependency_overrides[get_repository] = override_get_repository

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_repository, None)


@pytest.fixture
def monitor_data():
    return {"name": "Google", "url": "https://google.com/", "interval_seconds": 60}


def test_create_monitor(client, monitor_data):
    response = client.post("/monitors", json=monitor_data)

    assert response.status_code == 201

    data = response.json()

    assert data["id"] == 1
    assert data["name"] == monitor_data["name"]
    assert data["url"] == monitor_data["url"]
    assert data["interval_seconds"] == 60
    assert data["is_active"] is True
    assert "created_at" in data


def test_create_monitor_default_interval(client, monitor_data):
    monitor_data.pop("interval_seconds")

    response = client.post("/monitors", json=monitor_data)

    assert response.status_code == 201
    assert response.json()["interval_seconds"] == 60


def test_create_monitor_invalid_url(client, monitor_data):
    monitor_data["url"] = "invalid_url"

    response = client.post("/monitors", json=monitor_data)

    assert response.status_code == 422


@pytest.mark.parametrize("interval", [0, -10, 9, 3601])
def test_create_monitor_invalid_interval(client, monitor_data, interval):
    monitor_data["interval_seconds"] = interval

    response = client.post("/monitors", json=monitor_data)

    assert response.status_code == 422


@pytest.mark.parametrize("interval", [10, 3600])
def test_create_monitor_valid_boundary_interval(client, monitor_data, interval):
    monitor_data["interval_seconds"] = interval

    response = client.post("/monitors", json=monitor_data)

    assert response.status_code == 201
    assert response.json()["interval_seconds"] == interval


def test_create_monitor_missing_name(client, monitor_data):
    monitor_data.pop("name")

    response = client.post("/monitors", json=monitor_data)

    assert response.status_code == 422


def test_create_monitor_empty_name(client, monitor_data):
    monitor_data["name"] = ""

    response = client.post("/monitors", json=monitor_data)

    assert response.status_code == 422


# ==========================================================
# ADDITIONAL FIXTURE
# ==========================================================


@pytest.fixture
def created_monitor(client, monitor_data):
    response = client.post("/monitors", json=monitor_data)

    assert response.status_code == 201

    return response.json()


# ==========================================================
# GET ENDPOINT TESTS
# ==========================================================


def test_get_empty_monitors(client):
    response = client.get("/monitors")

    assert response.status_code == 200
    assert response.json() == []


def test_get_all_monitors(client, created_monitor):
    second_monitor = client.post(
        "/monitors",
        json={"name": "GitHub", "url": "https://github.com/", "interval_seconds": 120},
    )

    assert second_monitor.status_code == 201

    response = client.get("/monitors")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2
    assert created_monitor in data
    assert second_monitor.json() in data


def test_get_monitor_by_id(client, created_monitor):
    monitor_id = created_monitor["id"]

    response = client.get(f"/monitors/{monitor_id}")

    assert response.status_code == 200
    assert response.json() == created_monitor


def test_get_nonexistent_monitor(client):
    response = client.get("/monitors/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Monitor with id 999 not found"


def test_get_invalid_monitor_id(client):
    response = client.get("/monitors/abc")

    assert response.status_code == 422


# ==========================================================
# PATCH ENDPOINT TESTS
# ==========================================================


def test_update_monitor_name(client, created_monitor):
    monitor_id = created_monitor["id"]

    response = client.patch(f"/monitors/{monitor_id}", json={"name": "Google Search"})

    assert response.status_code == 200
    assert response.json()["name"] == "Google Search"


def test_update_monitor_interval(client, created_monitor):
    monitor_id = created_monitor["id"]

    response = client.patch(f"/monitors/{monitor_id}", json={"interval_seconds": 120})

    assert response.status_code == 200
    assert response.json()["interval_seconds"] == 120


def test_disable_monitor(client, created_monitor):
    monitor_id = created_monitor["id"]

    response = client.patch(f"/monitors/{monitor_id}", json={"is_active": False})

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_update_preserves_other_fields(client, created_monitor):
    monitor_id = created_monitor["id"]

    response = client.patch(f"/monitors/{monitor_id}", json={"name": "Updated Google"})

    assert response.status_code == 200

    expected = {**created_monitor, "name": "Updated Google"}

    assert response.json() == expected

    retrieved = client.get(f"/monitors/{monitor_id}")

    assert retrieved.status_code == 200
    assert retrieved.json() == expected


def test_update_null_value(client, created_monitor):
    monitor_id = created_monitor["id"]

    response = client.patch(f"/monitors/{monitor_id}", json={"name": None})

    assert response.status_code == 422
    assert response.json()["detail"] == "Fields cannot be null"


def test_update_invalid_interval(client, created_monitor):
    monitor_id = created_monitor["id"]

    response = client.patch(f"/monitors/{monitor_id}", json={"interval_seconds": 5})

    assert response.status_code == 422


def test_update_nonexistent_monitor(client):
    response = client.patch("/monitors/999", json={"name": "Updated Monitor"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Monitor with id 999 not found"


def test_empty_update(client, created_monitor):
    monitor_id = created_monitor["id"]

    response = client.patch(f"/monitors/{monitor_id}", json={})

    assert response.status_code == 200
    assert response.json() == created_monitor


# ==========================================================
# DELETE ENDPOINT TESTS
# ==========================================================


def test_delete_monitor(client, created_monitor):
    monitor_id = created_monitor["id"]

    response = client.delete(f"/monitors/{monitor_id}")

    assert response.status_code == 204
    assert response.content == b""

    # Verify that the monitor no longer exists
    get_response = client.get(f"/monitors/{monitor_id}")

    assert get_response.status_code == 404

    # Verify that the repository is empty
    all_monitors = client.get("/monitors")

    assert all_monitors.status_code == 200
    assert all_monitors.json() == []


def test_delete_nonexistent_monitor(client):
    response = client.delete("/monitors/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Monitor with id 999 not found"
