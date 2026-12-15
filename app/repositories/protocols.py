from typing import Any, Protocol


class MonitorRepository(Protocol):

    async def create(self, data: dict) -> Any:
        ...

    async def get_all(self) -> list[Any]:
        ...

    async def get_by_id(self, monitor_id: int) -> Any | None:
        ...

    async def update(
        self,
        monitor_id: int,
        data: dict,
    ) -> Any | None:
        ...

    async def delete(self, monitor_id: int) -> bool:
        ...