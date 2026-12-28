"""CLI and output integration tests."""

import csv
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from path_demand_forecasting.cli import main


class CliTests(unittest.TestCase):
    def test_forecast_command_writes_csv(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "demand.csv"
            output = Path(folder) / "out" / "forecast.csv"
            start = date(2026, 1, 1)
            with source.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(["timestamp", "route_id", "stop_id", "boardings"])
                for index in range(14):
                    writer.writerow([(start + timedelta(days=index)).isoformat(), "R1", "S1", 100 + index % 7])
            self.assertEqual(main(["forecast", "--input", str(source), "--output", str(output), "--horizon", "3"]), 0)
            with output.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]["route_id"], "R1")

    def test_json_input_forecast_command_writes_csv(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "demand.json"
            output = Path(folder) / "forecast.csv"
            start = date(2026, 1, 1)
            records = [
                {
                    "timestamp": (start + timedelta(days=index)).isoformat(),
                    "route_id": "R1",
                    "stop_id": "S1",
                    "boardings": 100 + index % 7,
                }
                for index in range(14)
            ]
            source.write_text(json.dumps({"observations": records}), encoding="utf-8")
            self.assertEqual(
                main(["forecast", "--input", str(source), "--output", str(output), "--horizon", "2"]),
                0,
            )
            with output.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 2)

    def test_missing_input_returns_error_code(self) -> None:
        self.assertEqual(main(["forecast", "--input", "not-found.csv"]), 2)

    def test_invalid_port_environment_value_is_reported_by_argument_parser(self) -> None:
        with patch.dict("os.environ", {"PATH_PORT": "not-a-port"}), self.assertRaises(SystemExit) as context:
            main(["serve"])
        self.assertEqual(context.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
