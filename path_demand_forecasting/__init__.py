"""Public transport demand forecasting engine."""

__version__ = "0.1.0"

from .forecasting import ForecastConfig, ForecastResult, forecast

__all__ = ["ForecastConfig", "ForecastResult", "forecast", "__version__"]
