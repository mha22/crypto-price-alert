class SymbolNotFoundError(Exception):
    """Raised when the requested crypto symbol is not supported."""


class PriceProviderTimeoutError(Exception):
    """Raised when an upstream price provider times out."""


class PriceProviderError(Exception):
    """Raised when an upstream price provider fails or returns invalid data."""
