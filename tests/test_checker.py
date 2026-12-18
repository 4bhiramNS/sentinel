import asyncio

import httpx
import pytest

from app.services.checker import check_monitor


def test_successful_check():
    def handler(request):
        return httpx.Response(200)

    async def run():
        transport = httpx.MockTransport(handler)

        async with httpx.AsyncClient(transport=transport) as client:
            return await check_monitor(1, "https://example.com", client)

    result = asyncio.run(run())

    assert result.monitor_id == 1
    assert result.status_code == 200
    assert result.is_success is True
    assert result.error_message is None
    assert result.response_time_ms >= 0
    assert result.checked_at.tzinfo is not None


@pytest.mark.parametrize("status_code", [301, 400, 404, 500, 503])
def test_http_failure(status_code):
    def handler(request):
        return httpx.Response(status_code)

    async def run():
        transport = httpx.MockTransport(handler)

        async with httpx.AsyncClient(transport=transport) as client:
            return await check_monitor(1, "https://example.com", client)

    result = asyncio.run(run())

    assert result.status_code == status_code
    assert result.is_success is False
    assert result.error_message == f"HTTP {status_code}"
    assert result.response_time_ms >= 0


def test_timeout():
    def handler(request):
        raise httpx.ReadTimeout("Timed out", request=request)

    async def run():
        transport = httpx.MockTransport(handler)

        async with httpx.AsyncClient(transport=transport) as client:
            return await check_monitor(1, "https://example.com", client)

    result = asyncio.run(run())

    assert result.status_code is None
    assert result.is_success is False
    assert result.error_message == "Request timed out"


def test_network_failure():
    def handler(request):
        raise httpx.ConnectError(
            "Connection failed",
            request=request,
        )

    async def run():
        transport = httpx.MockTransport(handler)

        async with httpx.AsyncClient(transport=transport) as client:
            return await check_monitor(1, "https://example.com", client)

    result = asyncio.run(run())

    assert result.status_code is None
    assert result.is_success is False
    assert result.error_message == "Network failure: Connection failed"
