from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.monitor import Monitor


class SQLAlchemyMonitorRepository:

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: dict) -> Monitor:

        monitor = Monitor(**data)

        self.session.add(monitor)

        await self.session.commit()
        await self.session.refresh(monitor)

        return monitor

    async def get_all(self) -> list[Monitor]:

        result = await self.session.scalars(
            select(Monitor).order_by(Monitor.id)
        )

        return list(result.all())

    async def get_by_id(self, monitor_id: int) -> Monitor | None:

        return await self.session.get(Monitor, monitor_id)

    async def update(
        self,
        monitor_id: int,
        data: dict,
    ) -> Monitor | None:

        monitor = await self.session.get(Monitor, monitor_id)

        if monitor is None:
            return None

        allowed_fields = {
            "name",
            "url",
            "interval_seconds",
            "is_active",
        }

        for key, value in data.items():

            if key not in allowed_fields:
                raise ValueError(f"Cannot update field: {key}")

            if value is None:
                raise ValueError(f"{key} cannot be null")

            setattr(monitor, key, value)

        await self.session.commit()
        await self.session.refresh(monitor)

        return monitor

    async def delete(self, monitor_id: int) -> bool:

        monitor = await self.session.get(Monitor, monitor_id)

        if monitor is None:
            return False

        await self.session.delete(monitor)

        await self.session.commit()

        return True