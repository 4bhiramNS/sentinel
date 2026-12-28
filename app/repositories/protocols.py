from typing import Any, Protocol
from app.models.check_result import CheckResultModel
from app.schemas.check_result import CheckResult

class MonitorRepository(Protocol):
    async def create(self, data: dict) -> Any: ...

    async def get_all(self) -> list[Any]: ...

    async def get_by_id(self, monitor_id: int) -> Any | None: ...

    async def update(
        self,
        monitor_id: int,
        data: dict,
    ) -> Any | None: ...

    async def delete(self, monitor_id: int) -> bool: ...


class CheckResultRepository(Protocol):
    async def create(self, result: CheckResult) -> CheckResultModel: ...

    async def get_by_monitor_id(
        self,
        monitor_id: int,
        limit: int = 100,
        offset: int = 0,
    ) -> list[CheckResultModel]: ...

    async def get_latest(
        self,
        monitor_id: int,
    ) -> CheckResultModel | None: ...   
