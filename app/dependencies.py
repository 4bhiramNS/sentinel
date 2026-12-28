from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import get_db_session
from app.repositories.sqlalchemy_monitor import SQLAlchemyMonitorRepository
from app.repositories.sqlalchemy_check_result import SQLAlchemyCheckResultRepository


async def get_repository(
    session: AsyncSession = Depends(get_db_session),
) -> SQLAlchemyMonitorRepository:

    return SQLAlchemyMonitorRepository(session)
async def get_check_result_repository(
    session: AsyncSession = Depends(get_db_session),
) -> SQLAlchemyCheckResultRepository:

    return SQLAlchemyCheckResultRepository(session)