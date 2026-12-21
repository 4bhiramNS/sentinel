import asyncio
import selectors

from datetime import datetime, timedelta, timezone

import pytest

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.database.connection import DATABASE_URL
from app.models.check_result import CheckResultModel
from app.models.monitor import Monitor
from app.repositories.sqlalchemy_check_result import (
    SQLAlchemyCheckResultRepository,
)
from app.schemas.check_result import CheckResult


# --------------------------------------------------
# TEST DATABASE CONFIGURATION
# --------------------------------------------------

TEST_DATABASE_URL = DATABASE_URL.set(database="sentinel_test")

if TEST_DATABASE_URL.database != "sentinel_test":
    raise RuntimeError("Tests must use sentinel_test")


# --------------------------------------------------
# TEST DATABASE RUNNER
# --------------------------------------------------

def run_database_test(scenario):

    async def run():

        test_engine = create_async_engine(
            TEST_DATABASE_URL,
            poolclass=NullPool,
        )

        TestSessionFactory = async_sessionmaker(
            bind=test_engine,
            expire_on_commit=False,
        )

        try:
            await scenario(TestSessionFactory)

        finally:
            await test_engine.dispose()

    asyncio.run(
        run(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        ),
    )


# --------------------------------------------------
# COMMON TEST HELPERS
# --------------------------------------------------

async def create_test_monitor(session_factory):

    async with session_factory() as session:

        monitor = Monitor(
            name="Check Result Test API",
            url="https://example.com/",
            interval_seconds=60,
        )

        session.add(monitor)

        await session.commit()
        await session.refresh(monitor)

        return monitor.id


async def delete_test_monitor(session_factory, monitor_id):

    async with session_factory() as session:

        await session.execute(
            delete(Monitor).where(Monitor.id == monitor_id)
        )

        await session.commit()


def make_check_result(
    monitor_id,
    *,
    status_code=200,
    response_time_ms=150.0,
    is_success=True,
    error_message=None,
    checked_at=None,
):

    return CheckResult(
        monitor_id=monitor_id,
        status_code=status_code,
        response_time_ms=response_time_ms,
        is_success=is_success,
        error_message=error_message,
        checked_at=checked_at or datetime.now(timezone.utc),
    )


async def save_check_result(session_factory, check_result):

    async with session_factory() as session:

        repository = SQLAlchemyCheckResultRepository(session)

        return await repository.create(check_result)


# ==================================================
# TEST 1: STORE SUCCESSFUL HTTP CHECK
# ==================================================

def test_store_successful_http_check():

    async def scenario(session_factory):

        monitor_id = await create_test_monitor(session_factory)

        try:

            check = make_check_result(
                monitor_id,
                status_code=200,
                response_time_ms=145.32,
                is_success=True,
            )

            saved = await save_check_result(session_factory, check)

            assert saved.id is not None
            assert saved.monitor_id == monitor_id
            assert saved.status_code == 200
            assert saved.response_time_ms == 145.32
            assert saved.is_success is True
            assert saved.error_message is None

            # Verify persistence using a new session.
            async with session_factory() as session:

                persisted = await session.get(
                    CheckResultModel,
                    saved.id,
                )

                assert persisted is not None
                assert persisted.monitor_id == monitor_id

        finally:
            await delete_test_monitor(session_factory, monitor_id)

    run_database_test(scenario)


# ==================================================
# TEST 2: STORE FAILED HTTP CHECK
# ==================================================

def test_store_failed_http_check():

    async def scenario(session_factory):

        monitor_id = await create_test_monitor(session_factory)

        try:

            check = make_check_result(
                monitor_id,
                status_code=503,
                response_time_ms=250.50,
                is_success=False,
                error_message="HTTP 503",
            )

            saved = await save_check_result(session_factory, check)

            assert saved.status_code == 503
            assert saved.is_success is False
            assert saved.error_message == "HTTP 503"

        finally:
            await delete_test_monitor(session_factory, monitor_id)

    run_database_test(scenario)


# ==================================================
# TEST 3: STORE NETWORK FAILURE
# ==================================================

def test_store_network_failure_with_null_status():

    async def scenario(session_factory):

        monitor_id = await create_test_monitor(session_factory)

        try:

            check = make_check_result(
                monitor_id,
                status_code=None,
                response_time_ms=5000.0,
                is_success=False,
                error_message="Request timed out",
            )

            saved = await save_check_result(session_factory, check)

            assert saved.status_code is None
            assert saved.is_success is False
            assert saved.error_message == "Request timed out"

        finally:
            await delete_test_monitor(session_factory, monitor_id)

    run_database_test(scenario)


# ==================================================
# TEST 4: RETRIEVE MONITORING HISTORY
# ==================================================

def test_get_monitor_history_newest_first():

    async def scenario(session_factory):

        monitor_id = await create_test_monitor(session_factory)

        try:

            now = datetime.now(timezone.utc)

            timestamps = [
                now - timedelta(minutes=2),
                now - timedelta(minutes=1),
                now,
            ]

            for timestamp in timestamps:

                check = make_check_result(
                    monitor_id,
                    checked_at=timestamp,
                )

                await save_check_result(session_factory, check)

            async with session_factory() as session:

                repository = SQLAlchemyCheckResultRepository(session)

                history = await repository.get_by_monitor_id(monitor_id)

                assert len(history) == 3

                assert [
                    result.checked_at for result in history
                ] == list(reversed(timestamps))

        finally:
            await delete_test_monitor(session_factory, monitor_id)

    run_database_test(scenario)


# ==================================================
# TEST 5: RETRIEVE LATEST CHECK
# ==================================================

def test_get_latest_check():

    async def scenario(session_factory):

        monitor_id = await create_test_monitor(session_factory)

        try:

            now = datetime.now(timezone.utc)

            await save_check_result(
                session_factory,
                make_check_result(
                    monitor_id,
                    status_code=500,
                    is_success=False,
                    checked_at=now - timedelta(minutes=1),
                ),
            )

            await save_check_result(
                session_factory,
                make_check_result(
                    monitor_id,
                    status_code=200,
                    is_success=True,
                    checked_at=now,
                ),
            )

            async with session_factory() as session:

                repository = SQLAlchemyCheckResultRepository(session)

                latest = await repository.get_latest(monitor_id)

                assert latest is not None
                assert latest.status_code == 200
                assert latest.is_success is True
                assert latest.checked_at == now

        finally:
            await delete_test_monitor(session_factory, monitor_id)

    run_database_test(scenario)


# ==================================================
# TEST 6: PAGINATION AND ORDERING
# ==================================================

def test_history_pagination_and_ordering():

    async def scenario(session_factory):

        monitor_id = await create_test_monitor(session_factory)

        try:

            now = datetime.now(timezone.utc)

            timestamps = [
                now + timedelta(seconds=i)
                for i in range(5)
            ]

            for timestamp in timestamps:

                await save_check_result(
                    session_factory,
                    make_check_result(
                        monitor_id,
                        checked_at=timestamp,
                    ),
                )

            async with session_factory() as session:

                repository = SQLAlchemyCheckResultRepository(session)

                # Retrieve the second page, containing two results.
                results = await repository.get_by_monitor_id(
                    monitor_id,
                    limit=2,
                    offset=1,
                )

                assert len(results) == 2

                # Expected order: newest first.
                assert [
                    result.checked_at for result in results
                ] == [timestamps[3], timestamps[2]]

        finally:
            await delete_test_monitor(session_factory, monitor_id)

    run_database_test(scenario)


# ==================================================
# TEST 7: FOREIGN KEY ENFORCEMENT
# ==================================================

def test_foreign_key_enforcement():

    async def scenario(session_factory):

        nonexistent_monitor_id = 2_000_000_000

        async with session_factory() as session:

            assert await session.get(
                Monitor,
                nonexistent_monitor_id,
            ) is None

            repository = SQLAlchemyCheckResultRepository(session)

            check = make_check_result(
                nonexistent_monitor_id,
            )

            with pytest.raises(IntegrityError):

                await repository.create(check)

    run_database_test(scenario)


# ==================================================
# TEST 8: CASCADE DELETE
# ==================================================

def test_cascade_delete_monitor_results():

    async def scenario(session_factory):

        monitor_id = await create_test_monitor(session_factory)

        try:

            await save_check_result(
                session_factory,
                make_check_result(monitor_id),
            )

            # Delete the parent using SQL directly.
            # PostgreSQL must delete its associated results.
            async with session_factory() as session:

                await session.execute(
                    delete(Monitor).where(
                        Monitor.id == monitor_id
                    )
                )

                await session.commit()

            # Verify the child records are gone.
            async with session_factory() as session:

                count = await session.scalar(
                    select(func.count())
                    .select_from(CheckResultModel)
                    .where(
                        CheckResultModel.monitor_id == monitor_id
                    )
                )

                assert count == 0

        finally:
            await delete_test_monitor(session_factory, monitor_id)

    run_database_test(scenario)


# ==================================================
# TEST 9: NO HISTORY EXISTS
# ==================================================

def test_monitor_without_history():

    async def scenario(session_factory):

        monitor_id = await create_test_monitor(session_factory)

        try:

            async with session_factory() as session:

                repository = SQLAlchemyCheckResultRepository(session)

                history = await repository.get_by_monitor_id(
                    monitor_id
                )

                latest = await repository.get_latest(monitor_id)

                assert history == []
                assert latest is None

        finally:
            await delete_test_monitor(session_factory, monitor_id)

    run_database_test(scenario)