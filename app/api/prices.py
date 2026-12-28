from typing import Annotated

import httpx
from fastapi import APIRouter, Depends

from app.api.deps import get_http_client, get_price_cache
from app.core.config import Settings, get_settings
from app.schemas.price import ConvertRequest, ConvertResponse, Currency, PriceResponse
from app.services.cache import InMemoryPriceCache
from app.services.price_service import fetch_price

router = APIRouter(prefix="/prices", tags=["Prices"])

HttpClientDep = Annotated[httpx.AsyncClient, Depends(get_http_client)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
PriceCacheDep = Annotated[InMemoryPriceCache, Depends(get_price_cache)]


@router.get("/{symbol}", response_model=PriceResponse)
async def get_price(
    symbol: str,
    client: HttpClientDep,
    settings: SettingsDep,
    cache: PriceCacheDep,
    currency: Currency = "USD",
) -> PriceResponse:
    return await fetch_price(
        symbol=symbol,
        currency=currency,
        client=client,
        settings=settings,
        cache=cache,
    )


@router.post("/convert", response_model=ConvertResponse)
async def convert_price(
    payload: ConvertRequest,
    client: HttpClientDep,
    settings: SettingsDep,
    cache: PriceCacheDep,
) -> ConvertResponse:
    quote = await fetch_price(
        symbol=payload.symbol,
        currency=payload.currency,
        client=client,
        settings=settings,
        cache=cache,
    )
    return ConvertResponse(
        symbol=quote.symbol,
        amount=payload.amount,
        unit_price=quote.price,
        total_value=payload.amount * quote.price,
        currency=quote.currency,
    )
