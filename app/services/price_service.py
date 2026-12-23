from app.schemas.price import Currency

MOCK_PRICES: dict[str, dict[Currency, float]] = {
    "BTC": {"USD": 95000.0, "IRT": 7600000000.0},
    "ETH": {"USD": 3400.0, "IRT": 272000000.0},
    "SOL": {"USD": 190.0, "IRT": 15200000.0},
    "USDT": {"USD": 1.0, "IRT": 80000.0},
}


async def get_mock_price(symbol: str, currency: Currency) -> float | None:
    normalized_symbol = symbol.strip().upper()
    asset_prices = MOCK_PRICES.get(normalized_symbol)
    if asset_prices is None:
        return None
    return asset_prices.get(currency)
