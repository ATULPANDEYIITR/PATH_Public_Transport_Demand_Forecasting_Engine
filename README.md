# PATH: Public Transport Demand Forecasting Engine

PATH forecasts daily passenger boardings independently for each public-transport route and stop. It provides a reproducible command-line workflow, a small JSON HTTP API, and a dependency-free forecasting baseline that can run locally or in a container.

## Capabilities

- Reads daily demand observations from UTF-8 CSV or JSON.
- Validates service dates, route and stop identifiers, and non-negative integer boardings.
- Aggregates additive rows for the same route, stop, and date.
- Forecasts a configurable horizon using weekday seasonality and a bounded recent trend.
- Exports point forecasts and an estimated lower/upper range.
- Evaluates forecasts against a time-ordered holdout window using MAE, RMSE, and WAPE.
- Offers `/health` and `POST /v1/forecast` endpoints.
- Runs on Python 3.11+ with no runtime third-party dependencies.

## Requirements

- Python 3.11 or newer.
- Docker Engine with the Compose plugin is optional for container deployment.

## Install

From the repository root:

```bash
python -m venv .venv
```

Activate the environment, then install the package:

```bash
# Linux/macOS
. .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install .
```

For development, use `python -m pip install -e .`. Runtime functionality uses only the Python standard library. `requirements.txt` is retained for tooling that expects that filename; project metadata in `pyproject.toml` is authoritative.

## Input data contract

CSV files must contain these columns:

| Column | Required | Meaning |
| --- | --- | --- |
| `timestamp` or `date` | Yes | ISO 8601 service date or timestamp |
| `route_id` | Yes | Non-empty route identifier |
| `stop_id` | Yes | Non-empty stop identifier |
| `boardings` | Yes | Non-negative whole-number passenger count |

Each row is an additive demand count. Multiple rows for the same route, stop, and UTC service date are summed. Timezone-aware values are converted to UTC before their service date is determined. Timestamps without an offset are treated as UTC.

Each route/stop series must contain consecutive calendar dates. Missing dates are rejected by default because a missing record is not necessarily a zero-demand day. Use `--fill-missing-zero` only when the data owner confirms that absent dates represent no service or zero boardings.

A sample file is available at `data/sample_demand.csv`.

## Usage

### Generate a forecast

```bash
python main.py forecast --input data/sample_demand.csv --output outputs/forecast.csv --horizon 7
```

The equivalent installed command is:

```bash
path-demand-forecast forecast --input data/sample_demand.csv --output outputs/forecast.csv --horizon 7
```

Run as a module:

```bash
python -m path_demand_forecasting forecast --input data/sample_demand.csv --horizon 14
```

To intentionally treat missing calendar dates as zero:

```bash
python main.py forecast --input demand.csv --output forecasts.csv --fill-missing-zero
```

### Evaluate against a holdout window

```bash
python main.py evaluate --input data/sample_demand.csv --horizon 7
```

The final `N` dates of each route/stop series are held out. The model is fitted on earlier dates and the result reports mean absolute error (MAE), root mean squared error (RMSE), and weighted absolute percentage error (WAPE). Evaluation requires at least seven training observations plus the holdout period.

### Run lint and tests

Install the optional CI lint tool, then run lint, compile, and tests:

```bash
python -m pip install "ruff>=0.11,<1"
python -m ruff check path_demand_forecasting tests main.py
python -m compileall -q path_demand_forecasting tests main.py
python -m unittest discover -s tests -p "test_*.py" -v
```

The application and test suite use Python's standard library. Ruff is a development/CI tool only and is not a runtime dependency. The test suite uses Python's built-in `unittest` and does not need pytest.

## Forecast model and limitations

The current baseline calculates a historical mean for each weekday using up to the latest 56 days. If at least 56 days are available, it estimates the weekly level change by comparing the latest 28 days with the preceding 28 days. The weekly growth signal is capped at plus or minus 10% by default. Forecasts are non-negative and rounded to whole boardings.

The lower and upper values use historical weekday residual variation. For a short history with too little residual variation, the engine uses a conservative fallback scale. These bounds are heuristic estimates, not calibrated confidence or prediction intervals.

This is a transparent baseline, not a production-trained machine-learning model. It does not currently ingest public holidays, school calendars, weather, service disruptions, special events, fares, capacity, or timetable changes. It does not claim causal effects or automatic model selection. Validate forecasts against local operational data before using them for scheduling, resource allocation, or public commitments.

## HTTP API

Start the server on loopback:

```bash
python main.py serve --host 127.0.0.1 --port 8080
```

Health check:

```bash
curl http://127.0.0.1:8080/health
```

Forecast request:

```bash
curl -X POST http://127.0.0.1:8080/v1/forecast \
  -H "Content-Type: application/json" \
  -d '{
    "horizon": 7,
    "observations": [
      {"timestamp": "2026-01-01", "route_id": "R10", "stop_id": "STOP-001", "boardings": 112},
      {"timestamp": "2026-01-02", "route_id": "R10", "stop_id": "STOP-001", "boardings": 128}
    ]
  }'
```

The example request above is illustrative; a valid forecast needs at least seven consecutive daily observations per route/stop series. The request body is limited to 1 MiB. Unsupported media types return HTTP 415, malformed or invalid input returns HTTP 400, oversized bodies return HTTP 413, and unknown paths return HTTP 404.

## Configuration

`.env.example` documents the supported environment variables. The Python CLI does not automatically load a `.env` file; export the variables in your shell before starting it. Docker Compose automatically reads a local `.env` file. The CLI reads these variables for the `serve` command:

| Variable | Default | Purpose |
| --- | --- | --- |
| `PATH_HOST` | `127.0.0.1` | API bind address |
| `PATH_PORT` | `8080` | API port |
| `PATH_LOG_LEVEL` | `INFO` | Python logging level |

The HTTP server has no built-in authentication or TLS. Keep the default loopback binding for local use. Before exposing it to a network, put it behind a trusted reverse proxy that provides TLS, authentication, request limits, and appropriate network controls. Do not put sensitive passenger-level data in this API; the input schema is intended for aggregated counts. The service has no persistent database or user store: requests are processed in memory and are not retained by the application.

## Architecture

```text
CSV / JSON
    |
    v
Input validation and UTC normalization
    |
    v
Route-stop daily aggregation and calendar checks
    |
    v
Weekly seasonal profile + capped trend
    |
    +----> Forecast CSV (CLI)
    +----> JSON response (HTTP API)
    +----> Holdout metrics (evaluation CLI)
```

- `path_demand_forecasting/data.py`: parsing, validation, aggregation, missing-date policy.
- `path_demand_forecasting/forecasting.py`: baseline model and backtesting metrics.
- `path_demand_forecasting/io.py`: atomic CSV output.
- `path_demand_forecasting/cli.py`: command-line interface.
- `path_demand_forecasting/api.py`: standard-library HTTP API.
- `tests/`: unit, CLI, and HTTP integration tests.

## Container deployment

Build and start the API:

```bash
docker compose up --build -d
```

Check health:

```bash
curl http://127.0.0.1:8080/health
```

Stop the service:

```bash
docker compose down
```

The container runs as a non-root user, uses a read-only root filesystem, drops Linux capabilities, and includes a health check. Configure an external TLS/authentication proxy before network exposure. The Compose service maps host port `PATH_PORT` (default `8080`) to container port `8080`.

## Troubleshooting

- **Missing service dates:** inspect route/stop date coverage. Use `--fill-missing-zero` only when missing dates really mean zero demand.
- **Insufficient history:** supply at least seven consecutive observations for each route/stop series.
- **Invalid boardings:** values must be whole, non-negative counts; fractional or negative values are rejected.
- **CSV encoding:** save as UTF-8. UTF-8 with a byte-order mark is also accepted.
- **Port already in use:** choose a different `--port` or `PATH_PORT` value.
- **Container unhealthy:** inspect `docker compose logs path-api` and confirm the health endpoint responds on the configured port.

## Project status

The current implementation is a baseline forecasting engine. See [PLAN.md](PLAN.md), [PROGRESS.md](PROGRESS.md), and [CHANGELOG.md](CHANGELOG.md) for implementation status and change history. The CI workflow runs Ruff lint, package build/install, compile, unit/integration tests, and CLI checks on Python 3.11, 3.12, and 3.13.
