import asyncio
import time
from collections.abc import Awaitable, Callable

from app.schemas.price import Currency, PriceResponse


class InMemoryPriceCache:
    def __init__(self, ttl_seconds: int = 30) -> None:
        self._ttl_seconds = ttl_seconds
        self._store: dict[str, tuple[PriceResponse, float]] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    @staticmethod
    def _make_key(symbol: str, currency: Currency) -> str:
        return f"{symbol}:{currency}"

    def _get_valid(self, key: str) -> PriceResponse | None:
        entry = self._store.get(key)
        if entry is None:
            return None

        value, expires_at = entry
        if time.monotonic() >= expires_at:
            self._store.pop(key, None)
            return None

        return value

    async def get_or_set(
        self,
        symbol: str,
        currency: Currency,
        fetcher: Callable[[], Awaitable[PriceResponse]],
    ) -> PriceResponse:
        key = self._make_key(symbol, currency)

        cached = self._get_valid(key)
        if cached is not None:
            return cached.model_copy(update={"cached": True})

        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            cached = self._get_valid(key)
            if cached is not None:
                return cached.model_copy(update={"cached": True})

            value = await fetcher()
            self._store[key] = (value, time.monotonic() + self._ttl_seconds)
            return value

    def clear(self) -> None:
        self._store.clear()
        self._locks.clear()
