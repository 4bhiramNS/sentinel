from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import get_db_session
from app.repositories.sqlalchemy_monitor import SQLAlchemyMonitorRepository


async def get_repository(
    session: AsyncSession = Depends(get_db_session),
) -> SQLAlchemyMonitorRepository:

    return SQLAlchemyMonitorRepository(session)
