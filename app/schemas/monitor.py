from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class MonitorBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    url: HttpUrl
    interval_seconds: int = Field(default=60, ge=10, le=3600)


class MonitorCreate(MonitorBase):
    interval_seconds: int = Field(default=60, ge=10, le=3600)


class MonitorUpdate(BaseModel):
    name: str | None = None
    url: HttpUrl | None = None
    interval_seconds: int | None = Field(default=None, ge=10, le=3600)
    is_active: bool | None = None


class MonitorResponse(MonitorBase):
    id: int
    is_active: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
