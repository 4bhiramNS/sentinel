from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import SessionFactory


async def get_db_session() -> AsyncIterator[AsyncSession]:

    async with SessionFactory() as session:
        yield session
