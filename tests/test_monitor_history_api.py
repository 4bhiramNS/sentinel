
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.dependencies import (
    get_check_result_repository,
    get_repository,
)
from app.main import app
from app.repositories.memory_monitor import InMemoryMonitorRepository


class InMemoryCheckResultRepository:
    def __init__(self):
        self.results = []

    async def create(self, result):
        saved = SimpleNamespace(
            id=len(self.results) + 1,
            **result.model_dump(),
        )
        self.results.append(saved)
        return saved

    async def get_by_monitor_id(
        self,
        monitor_id: int,
        limit: int = 100,
        offset: int = 0,
    ):
        results = [
            result
            for result in self.results
            if result.monitor_id == monitor_id
        ]

        results.sort(
            key=lambda result: (result.checked_at, result.id),
            reverse=True,
        )

        return results[offset : offset + limit]

    async def get_latest(self, monitor_id: int):
        results = await self.get_by_monitor_id(
            monitor_id,
            limit=1,
        )

        return results[0] if results else None


@pytest.fixture
def repositories():
    return {
        "monitors": InMemoryMonitorRepository(),
        "checks": InMemoryCheckResultRepository(),
    }


@pytest.fixture
def client(repositories):
    async def override_get_repository():
        return repositories["monitors"]

    async def override_get_check_result_repository():
        return repositories["checks"]

    app.dependency_overrides[get_repository] = override_get_repository
    app.dependency_overrides[
        get_check_result_repository
    ] = override_get_check_result_repository

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_repository, None)
        app.dependency_overrides.pop(
            get_check_result_repository,
            None,
        )


@pytest.fixture
def created_monitor(client):
    response = client.post(
        "/monitors",
        json={
            "name": "Google",
            "url": "https://google.com/",
            "interval_seconds": 60,
        },
    )

    assert response.status_code == 201
    return response.json()


def add_check(
    repositories,
    monitor_id,
    *,
    status_code=200,
    is_success=True,
    response_time_ms=150.0,
    error_message=None,
    checked_at=None,
):
    result = SimpleNamespace(
        id=len(repositories["checks"].results) + 1,
        monitor_id=monitor_id,
        status_code=status_code,
        response_time_ms=response_time_ms,
        is_success=is_success,
        error_message=error_message,
        checked_at=checked_at or datetime.now(timezone.utc),
    )

    repositories["checks"].results.append(result)
    return result


def test_get_empty_monitor_history(client, created_monitor):
    monitor_id = created_monitor["id"]

    response = client.get(f"/monitors/{monitor_id}/checks")

    assert response.status_code == 200
    assert response.json() == []


def test_get_monitor_history(client, created_monitor, repositories):
    monitor_id = created_monitor["id"]
    now = datetime.now(timezone.utc)

    add_check(
        repositories,
        monitor_id,
        status_code=200,
        checked_at=now - timedelta(minutes=2),
    )

    add_check(
        repositories,
        monitor_id,
        status_code=503,
        is_success=False,
        error_message="HTTP 503",
        checked_at=now - timedelta(minutes=1),
    )

    response = client.get(f"/monitors/{monitor_id}/checks")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2
    assert data[0]["status_code"] == 503
    assert data[1]["status_code"] == 200
    assert data[0]["id"] is not None


def test_get_latest_monitor_check(
    client,
    created_monitor,
    repositories,
):
    monitor_id = created_monitor["id"]
    now = datetime.now(timezone.utc)

    add_check(
        repositories,
        monitor_id,
        status_code=500,
        is_success=False,
        checked_at=now - timedelta(minutes=1),
    )

    add_check(
        repositories,
        monitor_id,
        status_code=200,
        is_success=True,
        checked_at=now,
    )

    response = client.get(
        f"/monitors/{monitor_id}/checks/latest"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status_code"] == 200
    assert data["is_success"] is True


def test_latest_check_when_no_history(
    client,
    created_monitor,
):
    monitor_id = created_monitor["id"]

    response = client.get(
        f"/monitors/{monitor_id}/checks/latest"
    )

    assert response.status_code == 200
    assert response.json() is None


def test_monitor_history_pagination(
    client,
    created_monitor,
    repositories,
):
    monitor_id = created_monitor["id"]
    now = datetime.now(timezone.utc)

    for i in range(5):
        add_check(
            repositories,
            monitor_id,
            status_code=200 + i,
            checked_at=now + timedelta(seconds=i),
        )

    response = client.get(
        f"/monitors/{monitor_id}/checks?limit=2&offset=1"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2
    assert data[0]["status_code"] == 203
    assert data[1]["status_code"] == 202


def test_monitor_history_invalid_limit(
    client,
    created_monitor,
):
    monitor_id = created_monitor["id"]

    response = client.get(
        f"/monitors/{monitor_id}/checks?limit=0"
    )

    assert response.status_code == 422


def test_monitor_history_limit_exceeds_maximum(
    client,
    created_monitor,
):
    monitor_id = created_monitor["id"]

    response = client.get(
        f"/monitors/{monitor_id}/checks?limit=501"
    )

    assert response.status_code == 422


def test_monitor_history_negative_offset(
    client,
    created_monitor,
):
    monitor_id = created_monitor["id"]

    response = client.get(
        f"/monitors/{monitor_id}/checks?offset=-1"
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "endpoint",
    [
        "/monitors/999/checks",
        "/monitors/999/checks/latest",
    ],
)
def test_history_for_nonexistent_monitor(client, endpoint):
    response = client.get(endpoint)

    assert response.status_code == 404
    assert response.json()["detail"] == "Monitor with id 999 not found"
