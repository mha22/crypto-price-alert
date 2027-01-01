from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager

import httpx
import pytest

from app.api.deps import get_http_client, get_price_cache
from app.main import app
from app.services.cache import InMemoryPriceCache

Handler = Callable[[httpx.Request], httpx.Response]
ClientFactory = Callable[[Handler], AbstractAsyncContextManager[httpx.AsyncClient]]


@pytest.fixture
def make_client() -> ClientFactory:
    @asynccontextmanager
    async def _factory(handler: Handler) -> AsyncIterator[httpx.AsyncClient]:
        mock_http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        fresh_cache = InMemoryPriceCache(ttl_seconds=30)

        app.dependency_overrides[get_http_client] = lambda: mock_http_client
        app.dependency_overrides[get_price_cache] = lambda: fresh_cache

        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                base_url="http://test",
            ) as api_client:
                yield api_client
        finally:
            app.dependency_overrides.clear()
            await mock_http_client.aclose()

    return _factory


async def test_get_btc_usd_uses_cache_on_second_call(
    make_client: ClientFactory,
) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        assert "coingecko" in str(request.url)
        assert request.url.path.endswith("/simple/price")
        assert request.url.params["ids"] == "bitcoin"
        assert request.url.params["vs_currencies"] == "usd"
        return httpx.Response(200, json={"bitcoin": {"usd": 65000.0}})

    async with make_client(handler) as client:
        first = await client.get("/api/v1/prices/btc", params={"currency": "USD"})
        second = await client.get("/api/v1/prices/btc", params={"currency": "USD"})

    assert first.status_code == 200
    assert second.status_code == 200

    first_data = first.json()
    second_data = second.json()

    assert first_data["symbol"] == "BTC"
    assert first_data["currency"] == "USD"
    assert first_data["price"] == 65000.0
    assert first_data["source"] == "coingecko"
    assert first_data["cached"] is False

    assert second_data["price"] == 65000.0
    assert second_data["cached"] is True
    assert calls == 1


async def test_get_usdt_irt_converts_rial_to_toman(
    make_client: ClientFactory,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert "nobitex" in str(request.url)
        assert request.url.path.endswith("/market/stats")
        assert request.url.params["srcCurrency"] == "usdt"
        assert request.url.params["dstCurrency"] == "rls"
        return httpx.Response(
            200,
            json={"status": "ok", "stats": {"usdt-rls": {"latest": "900000"}}},
        )

    async with make_client(handler) as client:
        response = await client.get("/api/v1/prices/usdt", params={"currency": "IRT"})

    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "USDT"
    assert data["currency"] == "IRT"
    assert data["price"] == 90000.0
    assert data["source"] == "nobitex"
    assert data["cached"] is False


async def test_convert_price_returns_total_value(
    make_client: ClientFactory,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert "coingecko" in str(request.url)
        assert request.url.path.endswith("/simple/price")
        assert request.url.params["ids"] == "bitcoin"
        assert request.url.params["vs_currencies"] == "usd"
        return httpx.Response(200, json={"bitcoin": {"usd": 60000.0}})

    async with make_client(handler) as client:
        response = await client.post(
            "/api/v1/prices/convert",
            json={"symbol": "btc", "amount": 2.5, "currency": "USD"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "BTC"
    assert data["amount"] == 2.5
    assert data["unit_price"] == 60000.0
    assert data["total_value"] == 150000.0
    assert data["currency"] == "USD"


async def test_invalid_symbol_returns_404(make_client: ClientFactory) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("Upstream client should not be called for invalid symbols")

    async with make_client(handler) as client:
        response = await client.get("/api/v1/prices/INVALID", params={"currency": "USD"})

    assert response.status_code == 404
    assert "detail" in response.json()


async def test_upstream_timeout_returns_504(make_client: ClientFactory) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert "coingecko" in str(request.url)
        raise httpx.ReadTimeout("Upstream timed out", request=request)

    async with make_client(handler) as client:
        response = await client.get("/api/v1/prices/btc", params={"currency": "USD"})

    assert response.status_code == 504
    assert "detail" in response.json()


@pytest.mark.parametrize("upstream_status", [429, 500])
async def test_upstream_http_error_returns_502(
    make_client: ClientFactory,
    upstream_status: int,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert "coingecko" in str(request.url)
        return httpx.Response(upstream_status, json={"error": "upstream failure"})

    async with make_client(handler) as client:
        response = await client.get("/api/v1/prices/btc", params={"currency": "USD"})

    assert response.status_code == 502
    assert "detail" in response.json()
