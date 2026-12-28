from typing import Literal

from pydantic import BaseModel, Field, field_validator

Currency = Literal["USD", "IRT"]


class PriceResponse(BaseModel):
    symbol: str
    currency: Currency
    price: float = Field(gt=0)
    source: str
    cached: bool = False


class ConvertRequest(BaseModel):
    symbol: str = Field(min_length=2, max_length=10)
    amount: float = Field(gt=0)
    currency: Currency = "USD"

    @field_validator("symbol", mode="before")
    @classmethod
    def normalize_symbol(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip().upper()
        return value


class ConvertResponse(BaseModel):
    symbol: str
    amount: float
    unit_price: float
    total_value: float
    currency: Currency
