"""Command-line entry point."""

import argparse
import json
import logging
import os
import sys
from pathlib import Path

from . import __version__
from .api import serve
from .data import load_observations
from .errors import ForecastError
from .forecasting import ForecastConfig, backtest, forecast
from .io import write_forecasts


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="path-demand-forecast",
        description="Forecast daily public-transport boardings by route and stop.",
    )
    parser.add_argument("--version", action="version", version=f"PATH {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    forecast_parser = subparsers.add_parser("forecast", help="Generate a forecast CSV.")
    forecast_parser.add_argument("--input", required=True, type=Path, help="Input demand CSV or JSON.")
    forecast_parser.add_argument(
        "--output", type=Path, default=Path("forecasts.csv"), help="Output CSV (default: forecasts.csv)."
    )
    forecast_parser.add_argument("--horizon", type=int, default=7, help="Forecast horizon in days (1-365).")
    forecast_parser.add_argument(
        "--fill-missing-zero",
        action="store_true",
        help="Treat missing calendar dates as zero-demand days.",
    )

    evaluate_parser = subparsers.add_parser("evaluate", help="Backtest the last N days of each series.")
    evaluate_parser.add_argument("--input", required=True, type=Path, help="Input demand CSV or JSON.")
    evaluate_parser.add_argument("--horizon", type=int, default=7, help="Holdout window in days (1-365).")
    evaluate_parser.add_argument(
        "--fill-missing-zero",
        action="store_true",
        help="Treat missing calendar dates as zero-demand days.",
    )

    serve_parser = subparsers.add_parser("serve", help="Start the JSON HTTP API.")
    serve_parser.add_argument(
        "--host", default=os.getenv("PATH_HOST", "127.0.0.1"), help="Bind host (default: 127.0.0.1)."
    )
    serve_parser.add_argument("--port", type=int, default=os.getenv("PATH_PORT", "8080"), help="Bind port (default: 8080).")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    log_level_name = os.getenv("PATH_LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, log_level_name, logging.INFO)
    logging.basicConfig(level=log_level, format="%(asctime)s %(levelname)s %(message)s")
    try:
        if args.command == "forecast":
            observations = load_observations(args.input)
            results = forecast(
                observations,
                ForecastConfig(horizon=args.horizon),
                fill_missing_zero=args.fill_missing_zero,
            )
            write_forecasts(args.output, results)
            print(json.dumps({"forecast_rows": len(results), "output": str(args.output)}))
            return 0
        if args.command == "evaluate":
            observations = load_observations(args.input)
            result = backtest(
                observations,
                args.horizon,
                fill_missing_zero=args.fill_missing_zero,
            )
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "serve":
            serve(args.host, args.port)
            return 0
    except (ForecastError, OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0
