import httpx
from fastapi import Request

from app.services.cache import InMemoryPriceCache


def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client


def get_price_cache(request: Request) -> InMemoryPriceCache:
    return request.app.state.price_cache
