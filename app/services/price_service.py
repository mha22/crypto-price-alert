import logging

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import (
    PriceProviderError,
    PriceProviderTimeoutError,
    SymbolNotFoundError,
)
from app.schemas.price import Currency, PriceResponse
from app.services.cache import InMemoryPriceCache

logger = logging.getLogger(__name__)

SYMBOL_TO_COINGECKO_ID: dict[str, str] = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "SOL": "solana",
    "USDT": "tether",
}


async def _fetch_usd_from_coingecko(
    symbol: str,
    client: httpx.AsyncClient,
    settings: Settings,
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
        logger.warning("CoinGecko request timed out for symbol=%s", symbol)
        raise PriceProviderTimeoutError("CoinGecko request timed out") from exc
    except httpx.HTTPStatusError as exc:
        logger.error(
            "CoinGecko returned HTTP %s for symbol=%s: %s",
            exc.response.status_code,
            symbol,
            exc.response.text[:200],
        )
        raise PriceProviderError("Failed to fetch price from CoinGecko") from exc
    except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
        logger.error(
            "CoinGecko fetch/parse failed for symbol=%s (%s): %s",
            symbol,
            type(exc).__name__,
            exc,
        )
        raise PriceProviderError("Failed to fetch price from CoinGecko") from exc


async def _fetch_irt_from_nobitex(
    symbol: str,
    client: httpx.AsyncClient,
    settings: Settings,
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
        return latest_rial / 10
    except httpx.TimeoutException as exc:
        logger.warning("Nobitex request timed out for symbol=%s", symbol)
        raise PriceProviderTimeoutError("Nobitex request timed out") from exc
    except httpx.HTTPStatusError as exc:
        logger.error(
            "Nobitex returned HTTP %s for symbol=%s: %s",
            exc.response.status_code,
            symbol,
            exc.response.text[:200],
        )
        raise PriceProviderError("Failed to fetch price from Nobitex") from exc
    except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
        logger.error(
            "Nobitex fetch/parse failed for symbol=%s (%s): %s",
            symbol,
            type(exc).__name__,
            exc,
        )
        raise PriceProviderError("Failed to fetch price from Nobitex") from exc


async def fetch_price(
    symbol: str,
    currency: Currency,
    client: httpx.AsyncClient,
    settings: Settings | None = None,
    cache: InMemoryPriceCache | None = None,
) -> PriceResponse:
    resolved_settings = settings or get_settings()
    normalized_symbol = symbol.strip().upper()
    if normalized_symbol not in SYMBOL_TO_COINGECKO_ID:
        raise SymbolNotFoundError(f"Symbol '{normalized_symbol}' not found")

    async def _load() -> PriceResponse:
        if currency == "USD":
            price = await _fetch_usd_from_coingecko(normalized_symbol, client, resolved_settings)
            source = "coingecko"
        elif currency == "IRT":
            price = await _fetch_irt_from_nobitex(normalized_symbol, client, resolved_settings)
            source = "nobitex"
        else:
            raise PriceProviderError(f"Unsupported currency '{currency}'")

        return PriceResponse(
            symbol=normalized_symbol,
            currency=currency,
            price=price,
            source=source,
        )

    if cache is not None:
        return await cache.get_or_set(normalized_symbol, currency, _load)

    return await _load()
