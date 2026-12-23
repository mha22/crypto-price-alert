from fastapi import APIRouter, HTTPException, status

from app.schemas.price import ConvertRequest, ConvertResponse, Currency, PriceResponse
from app.services.price_service import get_mock_price

router = APIRouter(prefix="/prices", tags=["Prices"])


@router.get("/{symbol}", response_model=PriceResponse)
async def get_price(
    symbol: str,
    currency: Currency = "USD",
) -> PriceResponse:
    normalized_symbol = symbol.strip().upper()
    price = await get_mock_price(symbol=normalized_symbol, currency=currency)
    if price is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Symbol '{normalized_symbol}' not found",
        )
    return PriceResponse(
        symbol=normalized_symbol,
        currency=currency,
        price=price,
        source="mock",
    )


@router.post("/convert", response_model=ConvertResponse)
async def convert_price(payload: ConvertRequest) -> ConvertResponse:
    unit_price = await get_mock_price(
        symbol=payload.symbol,
        currency=payload.currency,
    )
    if unit_price is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Symbol '{payload.symbol}' not found",
        )
    return ConvertResponse(
        symbol=payload.symbol,
        amount=payload.amount,
        unit_price=unit_price,
        total_value=payload.amount * unit_price,
        currency=payload.currency,
    )
