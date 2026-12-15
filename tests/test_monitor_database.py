import asyncio
import selectors

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.database.connection import DATABASE_URL
from app.database.dependencies import get_db_session
from app.main import app
from app.models.monitor import Monitor


# Always use the separate test database.
TEST_DATABASE_URL = DATABASE_URL.set(
    database="sentinel_test"
)

if TEST_DATABASE_URL.database != "sentinel_test":
    raise RuntimeError("Unsafe test database configuration")


# Create a separate test engine.
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    poolclass=NullPool,
)

TestSessionFactory = async_sessionmaker(
    bind=test_engine,
    expire_on_commit=False,
)


# Give FastAPI a session connected to sentinel_test.
async def override_get_db_session():

    async with TestSessionFactory() as session:
        yield session


async def run_monitor_crud_test():

    app.dependency_overrides[get_db_session] = (
        override_get_db_session
    )

    try:

        # Start with an empty test table.
        async with TestSessionFactory() as session:
            await session.execute(delete(Monitor))
            await session.commit()

        # Send HTTP requests directly to FastAPI.
        transport = ASGITransport(app=app)

        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:

            # CREATE
            response = await client.post(
                "/monitors",
                json={
                    "name": "Integration Test API",
                    "url": "https://example.com",
                    "interval_seconds": 60,
                },
            )

            assert response.status_code == 201

            created = response.json()
            monitor_id = created["id"]

            assert created["name"] == "Integration Test API"
            assert created["interval_seconds"] == 60

            # READ ALL
            response = await client.get("/monitors")

            assert response.status_code == 200
            assert len(response.json()) == 1

            # READ ONE
            response = await client.get(
                f"/monitors/{monitor_id}"
            )

            assert response.status_code == 200

            # UPDATE
            response = await client.patch(
                f"/monitors/{monitor_id}",
                json={"interval_seconds": 120},
            )

            assert response.status_code == 200
            assert response.json()["interval_seconds"] == 120

            # DELETE
            response = await client.delete(
                f"/monitors/{monitor_id}"
            )

            assert response.status_code == 204

            # VERIFY DELETION
            response = await client.get(
                f"/monitors/{monitor_id}"
            )

            assert response.status_code == 404

            response = await client.get("/monitors")

            assert response.status_code == 200
            assert response.json() == []

    finally:

        app.dependency_overrides.pop(
            get_db_session,
            None,
        )

        # Clean up test records.
        async with TestSessionFactory() as session:
            await session.execute(delete(Monitor))
            await session.commit()

        await test_engine.dispose()


def test_monitor_crud_with_postgresql():

    asyncio.run(
        run_monitor_crud_test(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        ),
    )