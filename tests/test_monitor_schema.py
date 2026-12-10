import pytest
from pydantic import ValidationError
from app.schemas.monitor import MonitorUpdate
from app.schemas.monitor import MonitorResponse
from datetime import datetime, timezone
from types import SimpleNamespace

@pytest.fixture
def monitor_data():
    return {
        "id": 1,
        "name": "Google",
        "url": "https://google.com/",
        "interval_seconds": 60,
        "is_active": True,
        "created_at": datetime.now(timezone.utc)
    }

def test_monitor_response(monitor_data):
    response = MonitorResponse(**monitor_data)

    assert response.id == monitor_data["id"]
    assert response.name == monitor_data["name"]
    assert str(response.url) == monitor_data["url"]
    assert response.interval_seconds == monitor_data["interval_seconds"]
    assert response.is_active == monitor_data["is_active"]
    assert response.created_at == monitor_data["created_at"]


def monitor_response_missing_id(monitor_data):
    monitor_data.pop("id")
    with pytest.raises(ValidationError):
        MonitorResponse(**monitor_data)


def monitorUpdate_db_compatibility(monitor_data):
    
    db_monitor= SimpleNamespace(**monitor_data)

    monitor=MonitorUpdate.model_validate(db_monitor)
    assert monitor.id == db_monitor.id
    assert monitor.name == db_monitor.name
    assert monitor.created_at == db_monitor.created_at

    


def test_empty_monitor():
    monitor= MonitorUpdate()
    assert monitor.model_dump(exclude_unset=True) == {}

def test_valid_interval():
    monitor= MonitorUpdate(interval_seconds=30)
    assert monitor.interval_seconds == 30

def test_invalid_interval():
    with pytest.raises(ValidationError):
        MonitorUpdate(interval_seconds=5)
def test_invalid_url():
    with pytest.raises(ValidationError):
        MonitorUpdate(url="brother")
def test_partial_update():
    monitor= MonitorUpdate(interval_seconds=120)
    result = monitor.model_dump(exclude_unset=True)
    assert result =={"interval_seconds": 120}


