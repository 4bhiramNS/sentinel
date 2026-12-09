import pytest
from pydantic import ValidationError
from app.schemas.monitor import MonitorUpdate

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


