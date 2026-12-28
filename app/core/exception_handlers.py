from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    PriceProviderError,
    PriceProviderTimeoutError,
    SymbolNotFoundError,
)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(SymbolNotFoundError)
    async def symbol_not_found_handler(
        request: Request,
        exc: SymbolNotFoundError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    @app.exception_handler(PriceProviderTimeoutError)
    async def price_provider_timeout_handler(
        request: Request,
        exc: PriceProviderTimeoutError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            content={"detail": str(exc)},
        )

    @app.exception_handler(PriceProviderError)
    async def price_provider_error_handler(
        request: Request,
        exc: PriceProviderError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content={"detail": str(exc)},
        )
