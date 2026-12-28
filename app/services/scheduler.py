
import asyncio
import logging
from time import monotonic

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
    REFRESH_INTERVAL = 5

    def __init__(self):
        self._task: asyncio.Task | None = None
        self._stop_event: asyncio.Event | None = None
        self._client: httpx.AsyncClient | None = None

        # monitor_id -> (url, interval_seconds, next_run_time)
        self._schedule: dict[int, tuple[str, int, float]] = {}

        # monitor_id -> currently running check task
        self._running_checks: dict[int, asyncio.Task] = {}

    async def start(self):
        if self._task is not None and not self._task.done():
            return

        self._stop_event = asyncio.Event()
        self._schedule.clear()
        self._running_checks.clear()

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
        self._schedule.clear()
        self._running_checks.clear()

        logger.info("Monitoring scheduler stopped")

    async def _run(self):
        next_refresh = 0.0

        try:
            while (
                self._stop_event is not None
                and not self._stop_event.is_set()
            ):
                now = monotonic()

                # Remove completed check tasks.
                completed_ids = [
                    monitor_id
                    for monitor_id, task in self._running_checks.items()
                    if task.done()
                ]

                for monitor_id in completed_ids:
                    self._running_checks.pop(monitor_id)

                # Refresh monitor configuration periodically.
                if now >= next_refresh:
                    try:
                        await self._refresh_monitors()
                    except Exception:
                        logger.exception(
                            "Failed to refresh monitor configuration"
                        )

                    next_refresh = monotonic() + self.REFRESH_INTERVAL

                now = monotonic()

                # Start checks whose scheduled time has arrived.
                for monitor_id, (url, interval, next_run) in list(
                    self._schedule.items()
                ):
                    if (
                        now >= next_run
                        and monitor_id not in self._running_checks
                    ):
                        task = asyncio.create_task(
                            self._check_monitor(monitor_id, url)
                        )

                        self._running_checks[monitor_id] = task

                        self._schedule[monitor_id] = (
                            url,
                            interval,
                            now + interval,
                        )

                # Sleep until the next check, configuration refresh,
                # or shutdown signal.
                wait_time = min(
                    1.0,
                    max(0.1, next_refresh - monotonic()),
                )

                for _, _, next_run in self._schedule.values():
                    wait_time = min(
                        wait_time,
                        max(0.1, next_run - monotonic()),
                    )

                try:
                    await asyncio.wait_for(
                        self._stop_event.wait(),
                        timeout=wait_time,
                    )
                except asyncio.TimeoutError:
                    pass

        finally:
            # Allow in-progress checks to finish before shutting down.
            if self._running_checks:
                await asyncio.gather(
                    *self._running_checks.values(),
                    return_exceptions=True,
                )

            self._running_checks.clear()

    async def _refresh_monitors(self):
        async with SessionFactory() as session:
            repository = SQLAlchemyMonitorRepository(session)
            monitors = await repository.get_all()

        now = monotonic()
        active_ids = set()

        for monitor in monitors:
            if not monitor.is_active:
                continue

            monitor_id = monitor.id
            url = str(monitor.url)
            interval = monitor.interval_seconds

            active_ids.add(monitor_id)

            existing = self._schedule.get(monitor_id)

            # New monitors or changed configurations are checked promptly.
            if (
                existing is None
                or existing[0] != url
                or existing[1] != interval
            ):
                self._schedule[monitor_id] = (
                    url,
                    interval,
                    now,
                )

        # Remove deleted or inactive monitors from the schedule.
        for monitor_id in list(self._schedule):
            if monitor_id not in active_ids:
                self._schedule.pop(monitor_id)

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

                logger.info(
                    "Successfully completed check for monitor %s",
                    monitor_id,
                )

            except Exception:
                logger.exception(
                    "Failed to check monitor %s",
                    monitor_id,
                )


scheduler = MonitoringScheduler()
