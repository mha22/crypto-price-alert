import asyncio
import time

import pytest

from app.schemas.price import PriceResponse
from app.services.cache import InMemoryPriceCache


def make_price_response(
    symbol: str = "BTC",
    price: float = 50000.0,
) -> PriceResponse:
    return PriceResponse(
        symbol=symbol,
        currency="USD",
        price=price,
        source="coingecko",
        cached=False,
    )


async def test_cache_hit_and_miss() -> None:
    cache = InMemoryPriceCache(ttl_seconds=30)
    calls = 0

    async def fetcher() -> PriceResponse:
        nonlocal calls
        calls += 1
        return make_price_response()

    first = await cache.get_or_set("BTC", "USD", fetcher)
    second = await cache.get_or_set("BTC", "USD", fetcher)

    assert first.cached is False
    assert second.cached is True
    assert second.price == first.price
    assert calls == 1


async def test_cache_ttl_expiration(monkeypatch: pytest.MonkeyPatch) -> None:
    current_time = 1000.0
    monkeypatch.setattr(time, "monotonic", lambda: current_time)

    cache = InMemoryPriceCache(ttl_seconds=30)
    calls = 0

    async def fetcher() -> PriceResponse:
        nonlocal calls
        calls += 1
        return make_price_response(price=50000.0 + calls)

    first = await cache.get_or_set("BTC", "USD", fetcher)
    assert first.cached is False
    assert calls == 1

    current_time += 29.0
    before_expiry = await cache.get_or_set("BTC", "USD", fetcher)
    assert before_expiry.cached is True
    assert before_expiry.price == first.price
    assert calls == 1

    current_time += 1.0
    after_expiry = await cache.get_or_set("BTC", "USD", fetcher)
    assert after_expiry.cached is False
    assert after_expiry.price != first.price
    assert calls == 2


async def test_cache_stampede_single_fetch() -> None:
    cache = InMemoryPriceCache(ttl_seconds=30)
    calls = 0

    async def fetcher() -> PriceResponse:
        nonlocal calls
        calls += 1
        await asyncio.sleep(0.05)
        return make_price_response()

    results = await asyncio.gather(*(cache.get_or_set("BTC", "USD", fetcher) for _ in range(20)))

    assert calls == 1
    assert len(results) == 20
    assert sum(not r.cached for r in results) == 1
    assert sum(r.cached for r in results) == 19
