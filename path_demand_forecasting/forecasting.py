"""Deterministic weekly-seasonal baseline forecasting and holdout evaluation."""

import math
import statistics
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import timedelta

from .data import prepare_series
from .errors import DataValidationError, InsufficientHistoryError
from .models import DemandObservation, ForecastResult

MODEL_VERSION = "weekly-seasonal-trend-v1"


@dataclass(frozen=True, slots=True)
class ForecastConfig:
    """Validated controls for forecast generation."""

    horizon: int = 7
    history_days: int = 56
    minimum_history_days: int = 7
    maximum_weekly_growth: float = 0.10
    interval_multiplier: float = 1.96

    def __post_init__(self) -> None:
        for name in ("horizon", "history_days", "minimum_history_days"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{name} must be an integer.")
        if not 1 <= self.horizon <= 365:
            raise ValueError("horizon must be between 1 and 365 days.")
        if self.minimum_history_days < 7 or self.history_days < self.minimum_history_days:
            raise ValueError("history_days must be at least minimum_history_days, which must be at least 7.")
        if (
            isinstance(self.maximum_weekly_growth, bool)
            or not isinstance(self.maximum_weekly_growth, (int, float))
            or not math.isfinite(self.maximum_weekly_growth)
            or not 0 <= self.maximum_weekly_growth <= 0.50
        ):
            raise ValueError("maximum_weekly_growth must be between 0 and 0.50.")
        if (
            isinstance(self.interval_multiplier, bool)
            or not isinstance(self.interval_multiplier, (int, float))
            or not math.isfinite(self.interval_multiplier)
            or self.interval_multiplier < 0
        ):
            raise ValueError("interval_multiplier must be finite and non-negative.")


def _round(value: float) -> int:
    return max(0, int(math.floor(value + 0.5)))


def _forecast_one(key: tuple[str, str], series, config: ForecastConfig) -> list[ForecastResult]:
    if len(series) < config.minimum_history_days:
        raise InsufficientHistoryError(
            f"Route {key[0]!r}, stop {key[1]!r} has {len(series)} daily observations; "
            f"at least {config.minimum_history_days} are required."
        )
    history = series[-config.history_days:]
    values = [value for _, value in history]
    overall = statistics.fmean(values)
    buckets = {weekday: [] for weekday in range(7)}
    for day, value in history:
        buckets[day.weekday()].append(value)
    profile = {day: statistics.fmean(items) if items else overall for day, items in buckets.items()}

    growth = 0.0
    if len(history) >= 56:
        older, recent = statistics.fmean(values[-56:-28]), statistics.fmean(values[-28:])
        if older == 0 and recent > 0:
            growth = config.maximum_weekly_growth
        elif recent == 0 and older > 0:
            growth = -config.maximum_weekly_growth
        elif older > 0:
            growth = (recent / older) ** 0.25 - 1.0
        growth = max(-config.maximum_weekly_growth, min(config.maximum_weekly_growth, growth))

    residuals = [value - profile[day.weekday()] for day, value in history]
    nonzero = [value for value in residuals if abs(value) > 1e-9]
    scale = statistics.pstdev(residuals) if len(nonzero) >= 2 else max(math.sqrt(overall), overall * 0.10)
    results = []
    last_day = series[-1][0]
    for offset in range(1, config.horizon + 1):
        target = last_day + timedelta(days=offset)
        periods = 1 + (offset - 1) // 7
        expected = max(0.0, profile[target.weekday()] * (1 + growth) ** periods)
        spread = config.interval_multiplier * scale
        point = _round(expected)
        results.append(
            ForecastResult(
                forecast_date=target,
                route_id=key[0],
                stop_id=key[1],
                predicted_boardings=point,
                lower_bound=_round(max(0.0, expected - spread)),
                upper_bound=max(point, _round(expected + spread)),
                model_version=MODEL_VERSION,
            )
        )
    return results


def forecast(
    observations: Iterable[DemandObservation],
    config: ForecastConfig | None = None,
    *,
    fill_missing_zero: bool = False,
) -> list[ForecastResult]:
    """Forecast each route/stop series; missing dates require explicit zero filling."""
    active = config or ForecastConfig()
    series_map = prepare_series(observations, fill_missing_zero=fill_missing_zero)
    output = [item for key, series in series_map.items() for item in _forecast_one(key, series, active)]
    return sorted(output, key=lambda item: (item.forecast_date, item.route_id, item.stop_id))


def _metrics(actual: list[float], predicted: list[float]) -> dict[str, float | int | None]:
    """Calculate pooled error metrics with explicit zero-denominator behavior."""
    if not actual or len(actual) != len(predicted):
        raise DataValidationError("Metrics require equal, non-empty actual and predicted values.")
    errors = [predicted_value - actual_value for actual_value, predicted_value in zip(actual, predicted)]
    absolute = [abs(value) for value in errors]
    total = sum(actual)
    smape_terms = [
        2 * error / (abs(actual_value) + abs(predicted_value))
        if abs(actual_value) + abs(predicted_value)
        else 0.0
        for actual_value, predicted_value, error in zip(actual, predicted, absolute)
    ]
    return {
        "observations": len(actual),
        "mae": round(statistics.fmean(absolute), 4),
        "rmse": round(math.sqrt(statistics.fmean(value * value for value in errors)), 4),
        "wape_pct": round(sum(absolute) / total * 100, 4) if total else None,
        "bias": round(statistics.fmean(errors), 4),
        "smape_pct": round(statistics.fmean(smape_terms) * 100, 4),
    }


def backtest(
    observations: Iterable[DemandObservation],
    horizon: int = 7,
    *,
    fill_missing_zero: bool = False,
) -> dict[str, object]:
    """Evaluate the last N days for each series using only preceding observations."""
    config = ForecastConfig(horizon=horizon)
    series_map = prepare_series(observations, fill_missing_zero=fill_missing_zero)
    actual_all: list[float] = []
    predicted_all: list[float] = []
    by_series = []
    for key, series in series_map.items():
        if len(series) <= horizon:
            raise InsufficientHistoryError(
                f"Route {key[0]!r}, stop {key[1]!r} needs more than {horizon} observations "
                "to create a holdout window."
            )
        train, holdout = series[:-horizon], series[-horizon:]
        prediction = _forecast_one(key, train, config)
        actual = [value for _, value in holdout]
        predicted = [float(item.predicted_boardings) for item in prediction]
        by_series.append({"route_id": key[0], "stop_id": key[1], **_metrics(actual, predicted)})
        actual_all.extend(actual)
        predicted_all.extend(predicted)
    return {
        "horizon": horizon,
        "series_count": len(by_series),
        **_metrics(actual_all, predicted_all),
        "by_series": by_series,
    }
