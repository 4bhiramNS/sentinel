import asyncio

import httpx

from app.services.monitoring import check_and_store_monitor


class FakeCheckResultRepository:

    def __init__(self):
        self.results = []

    async def create(self, result):
        self.results.append(result)
        return result


def test_check_and_store_successful_monitor():

    async def run():

        def handler(request):
            return httpx.Response(200)

        transport = httpx.MockTransport(handler)

        async with httpx.AsyncClient(transport=transport) as client:

            repository = FakeCheckResultRepository()

            result = await check_and_store_monitor(
                monitor_id=1,
                url="https://example.com",
                client=client,
                repository=repository,
            )

            assert result.monitor_id == 1
            assert result.is_success is True
            assert result.status_code == 200

            assert len(repository.results) == 1
            assert repository.results[0] == result

    asyncio.run(run())


def test_check_and_store_failed_monitor():

    async def run():

        def handler(request):
            return httpx.Response(500)

        transport = httpx.MockTransport(handler)

        async with httpx.AsyncClient(transport=transport) as client:

            repository = FakeCheckResultRepository()

            result = await check_and_store_monitor(
                monitor_id=2,
                url="https://example.com",
                client=client,
                repository=repository,
            )

            assert result.monitor_id == 2
            assert result.is_success is False
            assert result.status_code == 500

            assert len(repository.results) == 1
            assert repository.results[0] == result

    asyncio.run(run())