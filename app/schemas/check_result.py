from datetime import datetime
from pydantic import BaseModel, Field


class CheckResult(BaseModel):
    monitor_id: int
    status_code: int | None = Field(default=None, ge=100, le=599)
    response_time_ms: float = Field(ge=0)
    is_success: bool
    error_message: str | None = None
    checked_at: datetime
