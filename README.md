# PATH: Public Transport Demand Forecasting Engine

PATH forecasts daily passenger boardings independently for each public-transport route and stop. It provides a reproducible command-line workflow, a dependency-free JSON HTTP API, CSV/JSON file ingestion, chronological evaluation, and a hardened local container deployment.

## Capabilities

- Ingests UTF-8 CSV files and JSON files, or accepts JSON observations over HTTP.
- Validates service dates, route and stop identifiers, and non-negative integer boardings.
- Normalizes timezone-aware timestamps to UTC and aggregates additive rows for the same route, stop, and date.
- Rejects missing calendar dates by default; zero filling requires an explicit option.
- Forecasts a configurable horizon using weekday seasonality and a bounded recent trend.
- Exports point forecasts and heuristic lower/upper estimates.
- Evaluates chronological holdouts using MAE, RMSE, WAPE, forecast bias, and sMAPE.
- Exposes liveness, readiness, service metadata, forecast, and evaluation endpoints.
- Runs on Python 3.11+ with no runtime third-party dependencies.

## Requirements and installation

- Python 3.11 or newer.
- Docker Engine and the Compose plugin are optional for container deployment.

Create and activate a virtual environment, then install the package:

    python -m venv .venv

    # Linux/macOS
    . .venv/bin/activate

    # Windows PowerShell
    .venv\Scripts\Activate.ps1

    python -m pip install --upgrade pip
    python -m pip install .

For development, install in editable mode with:

    python -m pip install -e .

The runtime uses only the Python standard library. Ruff is a development/CI lint tool and is not a runtime dependency.

## Input data contract

CSV files must contain these columns:

| Column | Required | Meaning |
| --- | --- | --- |
| timestamp or date | Yes | ISO 8601 service date or timestamp |
| route_id | Yes | Non-empty route identifier |
| stop_id | Yes | Non-empty stop identifier |
| boardings | Yes | Non-negative whole-number passenger count |

JSON input accepts either a top-level array or an object containing an observations array. Each observation uses the same fields as a CSV row:

    {
      "observations": [
        {"timestamp": "2026-01-01", "route_id": "R10", "stop_id": "STOP-001", "boardings": 112},
        {"timestamp": "2026-01-02", "route_id": "R10", "stop_id": "STOP-001", "boardings": 128}
      ]
    }

Use the .json file extension for JSON files. JSON and CSV use the same validation and aggregation logic.

Each row is an additive demand count. Multiple rows for the same route, stop, and UTC service date are summed. Timezone-aware values are converted to UTC before their service date is determined. Timestamps without an offset are treated as UTC.

Each route/stop series must contain consecutive calendar dates. Missing dates are rejected by default because a missing record is not necessarily a zero-demand day. Use --fill-missing-zero only when the data owner confirms that absent dates represent no service or zero boardings.

Input files are limited to 100 MiB and 500,000 observations. A sample CSV is available at data/sample_demand.csv.

## Usage

### Generate a forecast

    python main.py forecast --input data/sample_demand.csv --output outputs/forecast.csv --horizon 7

The input may also be JSON:

    python main.py forecast --input data/demand.json --output outputs/forecast.csv --horizon 7

The equivalent installed command is:

    path-demand-forecast forecast --input data/sample_demand.csv --output outputs/forecast.csv --horizon 7

Run as a module:

    python -m path_demand_forecasting forecast --input data/sample_demand.csv --horizon 14

To intentionally treat missing calendar dates as zero:

    python main.py forecast --input demand.csv --output forecasts.csv --fill-missing-zero

### Evaluate against a holdout window

    python main.py evaluate --input data/sample_demand.csv --horizon 7

The final N dates of each route/stop series are held out. The model is fitted on earlier dates and reports:

- MAE: average absolute forecast error.
- RMSE: square root of average squared error; larger misses receive more weight.
- WAPE: total absolute error divided by total actual demand. It is null when actual demand sums to zero.
- Bias: mean prediction minus actual value. Positive values indicate over-forecasting; negative values indicate under-forecasting.
- sMAPE: symmetric percentage error, from 0 to 200 percent, with zero/zero pairs contributing zero.

The combined metrics are pooled across all held-out observations. Per-route/stop metrics are also returned. Evaluation requires at least seven training observations plus the holdout period.

### Run lint and tests

Install the optional CI lint tool, then run lint, compile, and tests:

    python -m pip install "ruff>=0.11,<1"
    python -m ruff check path_demand_forecasting tests main.py
    python -m compileall -q path_demand_forecasting tests main.py
    python -m unittest discover -s tests -p "test_*.py" -v

The test suite uses Python's built-in unittest and does not need pytest.

## Forecast model and limitations

The current baseline calculates a historical mean for each weekday using up to the latest 56 days. If at least 56 days are available, it estimates the weekly level change by comparing the latest 28 days with the preceding 28 days. The weekly growth signal is capped at plus or minus 10% by default. Forecasts are non-negative and rounded to whole boardings.

The lower and upper values use historical weekday residual variation. For a short history with too little residual variation, the engine uses a conservative fallback scale. These bounds are heuristic estimates, not calibrated confidence or prediction intervals.

This is a transparent baseline, not a production-trained machine-learning model. It does not currently ingest public holidays, school calendars, weather, service disruptions, special events, fares, capacity, or timetable changes. It does not claim causal effects or automatic model selection. Validate forecasts against local operational data before using them for scheduling, resource allocation, or public commitments.

## HTTP API

Start the server on loopback:

    python main.py serve --host 127.0.0.1 --port 8080

Supported endpoints:

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /health | Process liveness |
| GET | /ready | Process readiness |
| GET | /v1/info | Service/model version, limits, and endpoint discovery |
| POST | /v1/forecast | Generate forecasts |
| POST | /v1/evaluate | Evaluate the final holdout window |

Health check:

    curl http://127.0.0.1:8080/health

Forecast request:

    curl -X POST http://127.0.0.1:8080/v1/forecast \
      -H "Content-Type: application/json" \
      -d '{"horizon":7,"observations":[{"timestamp":"2026-01-01","route_id":"R10","stop_id":"STOP-001","boardings":112},{"timestamp":"2026-01-02","route_id":"R10","stop_id":"STOP-001","boardings":128}]}'

A valid forecast needs at least seven consecutive daily observations per route/stop series. Request bodies are limited to 1 MiB. Unsupported media types return HTTP 415, malformed or invalid input returns HTTP 400, oversized bodies return HTTP 413, and unknown paths return HTTP 404. See docs/API.md for the full contract.

## Configuration and security

.env.example documents the supported environment variables. The Python CLI does not automatically load a .env file; export variables in your shell before starting it. Docker Compose automatically reads a local .env file.

| Variable | Default | Purpose |
| --- | --- | --- |
| PATH_HOST | 127.0.0.1 | API bind address for direct CLI startup |
| PATH_PORT | 8080 | API port |
| PATH_LOG_LEVEL | INFO | Python logging level |

The HTTP server has no built-in authentication, authorization, rate limiting, or TLS. Keep the default CLI binding on loopback. Compose also publishes the host port on 127.0.0.1 by default. Before shared-network exposure, put the API behind a trusted gateway that provides TLS, authentication, authorization, rate limits, and network controls. Do not put passenger-identifiable data in this service; the schema is intended for aggregated counts. The service has no persistent database or user store: requests are processed in memory and are not retained by the application.

Security reporting guidance is in SECURITY.md. The design and residual risks are documented in docs/THREAT_MODEL.md.

## Architecture

    CSV / JSON / HTTP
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
       +---+-------------------+
       |                       |
       v                       v
    Forecast output       Holdout diagnostics
    CSV / JSON            MAE / RMSE / WAPE / bias / sMAPE

- path_demand_forecasting/data.py: parsing, validation, aggregation, and missing-date policy.
- path_demand_forecasting/forecasting.py: baseline model and backtesting metrics.
- path_demand_forecasting/io.py: atomic CSV output.
- path_demand_forecasting/cli.py: command-line interface.
- path_demand_forecasting/api.py: standard-library HTTP API.
- tests/: unit, CLI, and HTTP integration tests.

See docs/ARCHITECTURE.md for component boundaries and extension guidance.

## Container deployment

Build and start the API:

    docker compose up --build -d

The published port is bound to host loopback by default. Check health:

    curl http://127.0.0.1:8080/health

Inspect logs and stop the service:

    docker compose logs --follow path-api
    docker compose down

The container runs as a non-root user, uses a read-only root filesystem, drops Linux capabilities, enables no-new-privileges, and includes a health check. The CI workflow builds the image and exercises its health/readiness/metadata endpoints. Configure an external TLS/authentication proxy before shared-network exposure. The Compose service maps host port PATH_PORT (default 8080) to container port 8080.

Operational guidance is in docs/OPERATIONS.md.

## Project status

PATH is a baseline route/stop forecasting engine with CLI, HTTP, CSV/JSON ingestion, evaluation, tests, and container support. See PLAN.md, PROGRESS.md, CHANGELOG.md, docs/ASSESSMENT.md, and docs/ROADMAP.md for current engineering status and next milestones.
