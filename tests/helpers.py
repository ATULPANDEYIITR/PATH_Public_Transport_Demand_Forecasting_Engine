"""Reusable synthetic demand fixtures for tests."""

from datetime import date, timedelta

from path_demand_forecasting.models import DemandObservation


def make_series(days: int = 28, route_id: str = "R1", stop_id: str = "S1") -> list[DemandObservation]:
    start = date(2026, 1, 1)
    return [
        DemandObservation(start + timedelta(days=offset), route_id, stop_id, 100 + (offset % 7) * 10)
        for offset in range(days)
    ]
