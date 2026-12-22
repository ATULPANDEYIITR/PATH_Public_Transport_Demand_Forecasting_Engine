"""Tests for forecast logic, configuration, and evaluation."""

import unittest
from datetime import timedelta

from path_demand_forecasting.errors import InsufficientHistoryError
from path_demand_forecasting.forecasting import ForecastConfig, backtest, forecast
from tests.helpers import make_series


class ForecastTests(unittest.TestCase):
    def test_weekday_pattern_is_preserved(self) -> None:
        results = forecast(make_series(28), ForecastConfig(horizon=7))
        self.assertEqual(len(results), 7)
        expected = [100 + ((28 + offset - 1) % 7) * 10 for offset in range(1, 8)]
        self.assertEqual([item.predicted_boardings for item in results], expected)
        self.assertEqual(results[0].forecast_date, make_series(28)[-1].service_date + timedelta(days=1))

    def test_lower_upper_bounds_are_ordered_and_non_negative(self) -> None:
        results = forecast(make_series(28), ForecastConfig(horizon=14))
        for item in results:
            self.assertGreaterEqual(item.lower_bound, 0)
            self.assertLessEqual(item.lower_bound, item.predicted_boardings)
            self.assertGreaterEqual(item.upper_bound, item.predicted_boardings)

    def test_series_are_forecast_independently(self) -> None:
        observations = make_series(14, "R1", "S1") + make_series(14, "R2", "S9")
        results = forecast(observations, ForecastConfig(horizon=2))
        self.assertEqual(len(results), 4)
        self.assertEqual({item.route_id for item in results}, {"R1", "R2"})

    def test_insufficient_history_is_rejected(self) -> None:
        with self.assertRaises(InsufficientHistoryError):
            forecast(make_series(6))

    def test_horizon_and_growth_configuration_are_validated(self) -> None:
        for value in (0, 366):
            with self.subTest(horizon=value), self.assertRaises(ValueError):
                ForecastConfig(horizon=value)
        with self.assertRaises(ValueError):
            ForecastConfig(maximum_weekly_growth=0.75)
        with self.assertRaises(ValueError):
            ForecastConfig(horizon=1.5)
        with self.assertRaises(ValueError):
            ForecastConfig(interval_multiplier=float("nan"))

    def test_backtest_returns_metrics(self) -> None:
        result = backtest(make_series(42), horizon=7)
        self.assertEqual(result["horizon"], 7)
        self.assertEqual(result["series_count"], 1)
        self.assertEqual(result["observations"], 7)
        self.assertIn("mae", result)
        self.assertIn("rmse", result)
        self.assertIn("wape_pct", result)


if __name__ == "__main__":
    unittest.main()
