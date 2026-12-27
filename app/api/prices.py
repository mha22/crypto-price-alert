from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_http_client
from app.core.exceptions import (
    PriceProviderError,
    PriceProviderTimeoutError,
    SymbolNotFoundError,
)
from app.schemas.price import ConvertRequest, ConvertResponse, Currency, PriceResponse
from app.services.price_service import fetch_price

router = APIRouter(prefix="/prices", tags=["Prices"])

HttpClientDep = Annotated[httpx.AsyncClient, Depends(get_http_client)]


@router.get("/{symbol}", response_model=PriceResponse)
async def get_price(
    symbol: str,
    client: HttpClientDep,
    currency: Currency = "USD",
) -> PriceResponse:
    try:
        return await fetch_price(symbol=symbol, currency=currency, client=client)
    except SymbolNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except PriceProviderTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(exc),
        ) from exc
    except PriceProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.post("/convert", response_model=ConvertResponse)
async def convert_price(
    payload: ConvertRequest,
    client: HttpClientDep,
) -> ConvertResponse:
    try:
        quote = await fetch_price(
            symbol=payload.symbol,
            currency=payload.currency,
            client=client,
        )
    except SymbolNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except PriceProviderTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(exc),
        ) from exc
    except PriceProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return ConvertResponse(
        symbol=quote.symbol,
        amount=payload.amount,
        unit_price=quote.price,
        total_value=payload.amount * quote.price,
        currency=quote.currency,
    )
