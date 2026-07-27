class MarketLensError(Exception):
    """Base class for stable domain failures."""


class InstrumentNotFoundError(MarketLensError):
    pass


class ProviderUnavailableError(MarketLensError):
    pass


class ProviderRateLimitError(MarketLensError):
    pass


class ProviderEntitlementError(MarketLensError):
    pass


class InsufficientDataError(MarketLensError):
    pass


class InvalidIntervalError(MarketLensError):
    pass


class StaleDataError(MarketLensError):
    pass
