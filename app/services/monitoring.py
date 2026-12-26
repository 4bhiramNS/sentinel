import httpx

from app.repositories.protocols import CheckResultRepository
from app.schemas.check_result import CheckResult
from app.services.checker import check_monitor


async def check_and_store_monitor(
    monitor_id: int,
    url: str,
    client: httpx.AsyncClient,
    repository: CheckResultRepository,
) -> CheckResult:

    result = await check_monitor(
        monitor_id=monitor_id,
        url=url,
        client=client,
    )

    await repository.create(result)

    return result