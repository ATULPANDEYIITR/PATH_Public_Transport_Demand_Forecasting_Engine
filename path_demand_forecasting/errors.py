"""Domain exceptions used by the forecasting engine."""

class ForecastError(Exception):
    """Base class for expected application errors."""


class DataValidationError(ForecastError, ValueError):
    """Raised when input demand data is missing or invalid."""


class InsufficientHistoryError(ForecastError, ValueError):
    """Raised when a route/stop series has too little history to forecast."""
