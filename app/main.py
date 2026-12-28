import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exception_handlers import register_exception_handlers
from app.services.cache import InMemoryPriceCache

settings = get_settings()

logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    client = httpx.AsyncClient(timeout=settings.HTTP_TIMEOUT_SECONDS)
    price_cache = InMemoryPriceCache(ttl_seconds=settings.PRICE_CACHE_TTL_SECONDS)
    app.state.http_client = client
    app.state.price_cache = price_cache
    try:
        yield
    finally:
        price_cache.clear()
        await client.aclose()


app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG, lifespan=lifespan)

register_exception_handlers(app)
app.include_router(api_router)
