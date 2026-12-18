from datetime import datetime, timezone
from time import perf_counter

import httpx

from app.schemas.check_result import CheckResult


async def check_monitor(
    monitor_id: int,
    url: str,
    client: httpx.AsyncClient,
) -> CheckResult:

    checked_at = datetime.now(timezone.utc)
    start = perf_counter()

    status_code = None
    is_success = False
    error_message = None

    try:
        response = await client.get(url)

        status_code = response.status_code
        is_success = response.is_success

        if not is_success:
            error_message = f"HTTP {status_code}"

    except httpx.TimeoutException:
        error_message = "Request timed out"

    except httpx.RequestError as exc:
        error_message = f"Network failure: {exc}"

    response_time_ms = round((perf_counter() - start) * 1000, 2)

    return CheckResult(
        monitor_id=monitor_id,
        status_code=status_code,
        response_time_ms=response_time_ms,
        is_success=is_success,
        error_message=error_message,
        checked_at=checked_at,
    )
