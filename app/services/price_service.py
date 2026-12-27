import httpx

from app.core.config import get_settings
from app.core.exceptions import (
    PriceProviderError,
    PriceProviderTimeoutError,
    SymbolNotFoundError,
)
from app.schemas.price import Currency, PriceResponse

SYMBOL_TO_COINGECKO_ID: dict[str, str] = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "SOL": "solana",
    "USDT": "tether",
}

settings = get_settings()


async def _fetch_usd_from_coingecko(
    symbol: str,
    client: httpx.AsyncClient,
) -> float:
    coin_id = SYMBOL_TO_COINGECKO_ID[symbol]
    headers: dict[str, str] = {}
    if settings.COINGECKO_API_KEY:
        headers["x-cg-demo-api-key"] = settings.COINGECKO_API_KEY

    try:
        response = await client.get(
            f"{settings.COINGECKO_BASE_URL}/simple/price",
            params={"ids": coin_id, "vs_currencies": "usd"},
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()
        return float(data[coin_id]["usd"])
    except httpx.TimeoutException as exc:
        raise PriceProviderTimeoutError("CoinGecko request timed out") from exc
    except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
        raise PriceProviderError("Failed to fetch price from CoinGecko") from exc


async def _fetch_irt_from_nobitex(
    symbol: str,
    client: httpx.AsyncClient,
) -> float:
    src = symbol.lower()
    pair_key = f"{src}-rls"

    try:
        response = await client.get(
            f"{settings.NOBITEX_BASE_URL}/market/stats",
            params={"srcCurrency": src, "dstCurrency": "rls"},
        )
        response.raise_for_status()
        data = response.json()
        latest_rial = float(data["stats"][pair_key]["latest"])
        return latest_rial / 10  # تبدیل ریال به تومان (IRT)
    except httpx.TimeoutException as exc:
        raise PriceProviderTimeoutError("Nobitex request timed out") from exc
    except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
        raise PriceProviderError("Failed to fetch price from Nobitex") from exc


async def fetch_price(
    symbol: str,
    currency: Currency,
    client: httpx.AsyncClient,
) -> PriceResponse:
    normalized_symbol = symbol.strip().upper()
    if normalized_symbol not in SYMBOL_TO_COINGECKO_ID:
        raise SymbolNotFoundError(f"Symbol '{normalized_symbol}' not found")

    if currency == "USD":
        price = await _fetch_usd_from_coingecko(normalized_symbol, client)
        source = "coingecko"
    elif currency == "IRT":
        price = await _fetch_irt_from_nobitex(normalized_symbol, client)
        source = "nobitex"
    else:
        raise PriceProviderError(f"Unsupported currency '{currency}'")

    return PriceResponse(
        symbol=normalized_symbol,
        currency=currency,
        price=price,
        source=source,
    )
