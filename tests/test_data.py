"""Tests for ingestion and calendar validation."""

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from path_demand_forecasting.data import load_observations, parse_observations, prepare_series
from path_demand_forecasting.errors import DataValidationError


class DataParsingTests(unittest.TestCase):
    def test_timezone_is_normalized_to_utc_service_date(self) -> None:
        parsed = parse_observations([{
            "timestamp": "2026-01-01T23:30:00-02:00",
            "route_id": " R1 ", "stop_id": " S1 ", "boardings": "12",
        }])
        self.assertEqual(parsed[0].service_date, date(2026, 1, 2))
        self.assertEqual(parsed[0].route_id, "R1")
        self.assertEqual(parsed[0].boardings, 12)

    def test_date_only_is_accepted(self) -> None:
        parsed = parse_observations([{"date": "2026-01-01", "route_id": "R", "stop_id": "S", "boardings": 0}])
        self.assertEqual(parsed[0].service_date, date(2026, 1, 1))

    def test_invalid_or_negative_boardings_are_rejected(self) -> None:
        for value in ("", "1.5", -1, True):
            with self.subTest(value=value), self.assertRaises(DataValidationError):
                parse_observations([{"timestamp": "2026-01-01", "route_id": "R", "stop_id": "S", "boardings": value}])

    def test_required_identifiers_are_rejected(self) -> None:
        with self.assertRaisesRegex(DataValidationError, "route_id"):
            parse_observations([{"timestamp": "2026-01-01", "route_id": "", "stop_id": "S", "boardings": 1}])
        with self.assertRaisesRegex(DataValidationError, "stop_id"):
            parse_observations([{"timestamp": "2026-01-01", "route_id": "R", "stop_id": " ", "boardings": 1}])

    def test_duplicate_daily_rows_are_summed(self) -> None:
        items = parse_observations([
            {"timestamp": "2026-01-01", "route_id": "R", "stop_id": "S", "boardings": 3},
            {"timestamp": "2026-01-01T12:00:00Z", "route_id": "R", "stop_id": "S", "boardings": 4},
        ])
        series = prepare_series(items)
        self.assertEqual(series[("R", "S")][0][1], 7.0)

    def test_gaps_require_explicit_zero_filling(self) -> None:
        items = parse_observations([
            {"date": "2026-01-01", "route_id": "R", "stop_id": "S", "boardings": 3},
            {"date": "2026-01-03", "route_id": "R", "stop_id": "S", "boardings": 4},
        ])
        with self.assertRaisesRegex(DataValidationError, "missing service dates"):
            prepare_series(items)
        filled = prepare_series(items, fill_missing_zero=True)
        self.assertEqual(filled[("R", "S")][1][1], 0.0)

    def test_csv_loader_validates_headers_and_rows(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "demand.csv"
            path.write_text("timestamp,route_id,stop_id,boardings\n2026-01-01,R,S,10\n", encoding="utf-8")
            self.assertEqual(load_observations(path)[0].boardings, 10)
            path.write_text("route_id,stop_id,boardings\nR,S,10\n", encoding="utf-8")
            with self.assertRaisesRegex(DataValidationError, "timestamp"):
                load_observations(path)

    def test_json_loader_accepts_array_and_observations_object(self) -> None:
        record = {"timestamp": "2026-01-01", "route_id": "R", "stop_id": "S", "boardings": 10}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "demand.json"
            path.write_text(json.dumps({"observations": [record]}), encoding="utf-8")
            self.assertEqual(load_observations(path)[0].boardings, 10)
            path.write_text(json.dumps([record]), encoding="utf-8")
            self.assertEqual(load_observations(path)[0].service_date, date(2026, 1, 1))

    def test_json_loader_rejects_invalid_shapes_and_non_finite_values(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "demand.json"
            for content in ('{"items": []}', "NaN", "{invalid"):
                path.write_text(content, encoding="utf-8")
                with self.subTest(content=content), self.assertRaises(DataValidationError):
                    load_observations(path)


if __name__ == "__main__":
    unittest.main()
