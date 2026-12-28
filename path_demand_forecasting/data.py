"""Validated input parsing and daily route/stop series preparation."""

import csv
import json
from collections import defaultdict
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from .errors import DataValidationError
from .models import DemandObservation

MAX_CSV_BYTES = 100 * 1024 * 1024
MAX_OBSERVATIONS = 500_000
REQUIRED_COLUMNS = {"route_id", "stop_id", "boardings"}


def _service_date(value: Any, row: int):
    raw = "" if value is None else str(value).strip()
    if not raw:
        raise DataValidationError(f"Row {row}: timestamp is required.")
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise DataValidationError(f"Row {row}: timestamp must be ISO 8601.") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC).date()


def _boardings(value: Any, row: int) -> int:
    if isinstance(value, bool):
        raise DataValidationError(f"Row {row}: boardings must be a non-negative integer.")
    try:
        if isinstance(value, float) and value.is_integer():
            result = int(value)
        else:
            raw = str(value).strip()
            if not raw or "." in raw:
                raise ValueError
            result = int(raw)
    except (TypeError, ValueError) as exc:
        raise DataValidationError(f"Row {row}: boardings must be a non-negative integer.") from exc
    if result < 0:
        raise DataValidationError(f"Row {row}: boardings cannot be negative.")
    return result


def parse_observations(records: Iterable[Mapping[str, Any]]) -> list[DemandObservation]:
    """Validate records and normalize service dates to UTC."""
    result = []
    try:
        iterator = iter(records)
    except TypeError as exc:
        raise DataValidationError("observations must be a list of objects.") from exc
    for row, item in enumerate(iterator, 1):
        if row > MAX_OBSERVATIONS:
            raise DataValidationError(f"Input exceeds the {MAX_OBSERVATIONS:,} row limit.")
        if not isinstance(item, Mapping):
            raise DataValidationError(f"Row {row}: each observation must be an object.")
        route = "" if item.get("route_id") is None else str(item["route_id"]).strip()
        stop = "" if item.get("stop_id") is None else str(item["stop_id"]).strip()
        if not route:
            raise DataValidationError(f"Row {row}: route_id is required.")
        if not stop:
            raise DataValidationError(f"Row {row}: stop_id is required.")
        day = _service_date(item.get("timestamp", item.get("date")), row)
        result.append(DemandObservation(day, route, stop, _boardings(item.get("boardings"), row)))
    if not result:
        raise DataValidationError("Input contains no demand observations.")
    return result


def _reject_json_constant(token: str) -> None:
    """Reject JavaScript-style NaN and Infinity values that are not valid JSON."""
    raise DataValidationError(f"JSON input contains unsupported numeric constant {token}.")


def load_observations(path: str | Path) -> list[DemandObservation]:
    """Load bounded UTF-8 CSV or JSON demand observations.

    JSON accepts either a top-level array of observations or an object containing
    an observations array. Both formats use the same validation rules.
    """
    source = Path(path)
    try:
        if source.stat().st_size > MAX_CSV_BYTES:
            raise DataValidationError("Input file exceeds the 100 MB limit.")
    except OSError as exc:
        raise DataValidationError(f"Cannot access input file {source}: {exc}") from exc

    if source.suffix.lower() == ".json":
        try:
            with source.open("r", encoding="utf-8-sig") as stream:
                payload = json.load(stream, parse_constant=_reject_json_constant)
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise DataValidationError(f"Cannot read valid UTF-8 JSON input file {source}: {exc}") from exc
        records = payload.get("observations") if isinstance(payload, Mapping) else payload
        if not isinstance(records, list):
            raise DataValidationError("JSON input must be an observation array or an object with an observations array.")
        return parse_observations(records)

    try:
        with source.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            headers = set(reader.fieldnames or [])
            if not ({"timestamp", "date"} & headers):
                raise DataValidationError("CSV must include a 'timestamp' or 'date' column.")
            missing = REQUIRED_COLUMNS - headers
            if missing:
                raise DataValidationError("CSV is missing required column(s): " + ", ".join(sorted(missing)))
            rows = []
            for index, item in enumerate(reader, 1):
                if index > MAX_OBSERVATIONS:
                    raise DataValidationError(f"Input exceeds the {MAX_OBSERVATIONS:,} row limit.")
                rows.append(item)
    except OSError as exc:
        raise DataValidationError(f"Cannot read input file {source}: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise DataValidationError(f"Input file {source} must be UTF-8 encoded.") from exc
    except csv.Error as exc:
        raise DataValidationError(f"Invalid CSV data: {exc}") from exc
    return parse_observations(rows)


def prepare_series(observations: Iterable[DemandObservation], *, fill_missing_zero: bool = False):
    """Sum duplicate daily rows and reject calendar gaps unless explicitly filled."""
    totals = defaultdict(lambda: defaultdict(int))
    for item in observations:
        totals[(item.route_id, item.stop_id)][item.service_date] += item.boardings
    prepared = {}
    for key, daily in sorted(totals.items()):
        days = sorted(daily)
        if fill_missing_zero:
            current, last = days[0], days[-1]
            values = []
            while current <= last:
                values.append((current, float(daily.get(current, 0))))
                current += timedelta(days=1)
            prepared[key] = values
        else:
            for previous, current in zip(days, days[1:]):
                if (current - previous).days != 1:
                    raise DataValidationError(
                        f"Route {key[0]!r}, stop {key[1]!r} has missing service dates "
                        f"between {previous.isoformat()} and {current.isoformat()}; "
                        "provide a complete daily series or enable zero filling explicitly."
                    )
            prepared[key] = [(day, float(daily[day])) for day in days]
    if not prepared:
        raise DataValidationError("Input contains no demand observations.")
    return prepared
