"""Core immutable data structures."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class DemandObservation:
    """An additive daily passenger-boarding observation for one route and stop."""
    service_date: date
    route_id: str
    stop_id: str
    boardings: int


@dataclass(frozen=True, slots=True)
class ForecastResult:
    """A daily forecast and an estimated uncertainty range."""
    forecast_date: date
    route_id: str
    stop_id: str
    predicted_boardings: int
    lower_bound: int
    upper_bound: int
    model_version: str

    def as_dict(self) -> dict[str, str | int]:
        """Return a JSON-serializable representation."""
        return {
            "forecast_date": self.forecast_date.isoformat(),
            "route_id": self.route_id,
            "stop_id": self.stop_id,
            "predicted_boardings": self.predicted_boardings,
            "lower_bound": self.lower_bound,
            "upper_bound": self.upper_bound,
            "model_version": self.model_version,
        }
