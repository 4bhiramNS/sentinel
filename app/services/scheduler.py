
import asyncio
import logging

import httpx

from app.database.connection import SessionFactory
from app.repositories.sqlalchemy_check_result import (
    SQLAlchemyCheckResultRepository,
)
from app.repositories.sqlalchemy_monitor import (
    SQLAlchemyMonitorRepository,
)
from app.services.monitoring import check_and_store_monitor

logger = logging.getLogger(__name__)


class MonitoringScheduler:

    def __init__(self):
        self._task: asyncio.Task | None = None
        self._stop_event: asyncio.Event | None = None
        self._client: httpx.AsyncClient | None = None

    async def start(self):
        if self._task is not None and not self._task.done():
            return

        self._stop_event = asyncio.Event()

        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(10.0)
        )

        self._task = asyncio.create_task(self._run())
        logger.info("Monitoring scheduler started")

    async def stop(self):
        if self._stop_event is not None:
            self._stop_event.set()

        if self._task is not None:
            await self._task
            self._task = None

        if self._client is not None:
            await self._client.aclose()
            self._client = None

        self._stop_event = None

        logger.info("Monitoring scheduler stopped")

    async def _run(self):
        while self._stop_event is not None and not self._stop_event.is_set():
            try:
                await self._check_all_monitors()
            except Exception:
                logger.exception("Scheduler cycle failed")

            if self._stop_event is None or self._stop_event.is_set():
                break

            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=5,
                )
            except asyncio.TimeoutError:
                pass

    async def _check_all_monitors(self):
        async with SessionFactory() as session:
            monitor_repository = SQLAlchemyMonitorRepository(session)
            monitors = await monitor_repository.get_all()

        if not monitors:
            return

        await asyncio.gather(
            *[
                self._check_monitor(monitor.id, str(monitor.url))
                for monitor in monitors
                if monitor.is_active
            ],
            return_exceptions=True,
        )

    async def _check_monitor(self, monitor_id: int, url: str):
        if self._client is None:
            return

        async with SessionFactory() as session:
            repository = SQLAlchemyCheckResultRepository(session)

            try:
                await check_and_store_monitor(
                    monitor_id=monitor_id,
                    url=url,
                    client=self._client,
                    repository=repository,
                )
            except Exception:
                logger.exception(
                    "Failed to check monitor %s",
                    monitor_id,
                )


scheduler = MonitoringScheduler()
