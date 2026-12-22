"""Safe file output helpers."""

import csv
import os
import tempfile
from collections.abc import Iterable
from pathlib import Path

from .models import ForecastResult

FORECAST_COLUMNS = [
    "forecast_date", "route_id", "stop_id", "predicted_boardings",
    "lower_bound", "upper_bound", "model_version",
]


def write_forecasts(path: str | Path, forecasts: Iterable[ForecastResult]) -> None:
    """Write output atomically so interrupted runs do not leave partial CSV files."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", newline="", dir=destination.parent,
            prefix=f".{destination.name}.", suffix=".tmp", delete=False,
        ) as handle:
            temporary_name = handle.name
            writer = csv.DictWriter(handle, fieldnames=FORECAST_COLUMNS)
            writer.writeheader()
            for item in forecasts:
                writer.writerow(item.as_dict())
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, destination)
    except OSError:
        if temporary_name:
            try:
                os.unlink(temporary_name)
            except OSError:
                pass
        raise
