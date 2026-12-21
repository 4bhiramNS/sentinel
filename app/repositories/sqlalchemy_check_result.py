from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.check_result import CheckResultModel
from app.schemas.check_result import CheckResult


class SQLAlchemyCheckResultRepository:

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, result: CheckResult) -> CheckResultModel:

        check_result = CheckResultModel(
            **result.model_dump()
        )

        self.session.add(check_result)

        try:
            await self.session.commit()
            await self.session.refresh(check_result)

        except Exception:
            await self.session.rollback()
            raise

        return check_result

    async def get_by_monitor_id(
        self,
        monitor_id: int,
        limit: int = 100,
        offset: int = 0,
    ) -> list[CheckResultModel]:

        if limit <= 0:
            raise ValueError("Limit must be greater than zero")

        if offset < 0:
            raise ValueError("Offset cannot be negative")

        statement = (
            select(CheckResultModel)
            .where(CheckResultModel.monitor_id == monitor_id)
            .order_by(
                CheckResultModel.checked_at.desc(),
                CheckResultModel.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        )

        result = await self.session.scalars(statement)

        return list(result.all())

    async def get_latest(
        self,
        monitor_id: int,
    ) -> CheckResultModel | None:

        statement = (
            select(CheckResultModel)
            .where(CheckResultModel.monitor_id == monitor_id)
            .order_by(
                CheckResultModel.checked_at.desc(),
                CheckResultModel.id.desc(),
            )
            .limit(1)
        )

        return await self.session.scalar(statement)