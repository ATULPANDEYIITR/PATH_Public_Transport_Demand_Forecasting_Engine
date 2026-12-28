# HTTP API reference

The API uses JSON over HTTP and is implemented with Python's standard library.

## Base URL and network exposure

For local use, start the server on loopback:

    python main.py serve --host 127.0.0.1 --port 8080

The API does not provide authentication or TLS. Do not expose it directly to an untrusted network. Use a trusted reverse proxy or API gateway for TLS, authentication, authorization, rate limiting, request logging, and network controls.

## GET /health

Liveness endpoint.

Example response:

    {"status":"ok","service":"PATH","version":"0.1.0"}

## GET /ready

Readiness endpoint. PATH has no external runtime dependencies or connected database, so readiness currently confirms that the process can serve requests.

Example response:

    {"status":"ready","service":"PATH"}

## GET /v1/info

Returns service version, model version, input limits, and supported endpoints.

The result is intended for client discovery. It does not expose secrets or operational environment variables.

## POST /v1/forecast

Request fields:

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| observations | array of objects | Yes | Daily route/stop demand records |
| horizon | integer | No | Forecast days, default 7, range 1–365 |
| fill_missing_zero | boolean | No | Explicitly fill gaps with zero boardings |

Each observation contains timestamp or date, route_id, stop_id, and boardings. Timestamp values must be ISO 8601. See README for the CSV/JSON input contract.

Example request:

    {
      "horizon": 7,
      "observations": [
        {"timestamp": "2026-01-01", "route_id": "R10", "stop_id": "STOP-001", "boardings": 112}
      ]
    }

A valid request needs at least seven consecutive observations for each route/stop series.

Example response fields:

- model_version: identifier for the forecasting algorithm.
- forecast_count: number of forecast rows returned.
- forecasts: forecast date, route, stop, point estimate, heuristic lower/upper values, and model version.

## POST /v1/evaluate

Uses the final horizon days in each route/stop series as a chronological holdout. All earlier dates are used for training. The endpoint requires enough observations to leave at least seven training days.

Request fields are the same as POST /v1/forecast.

Evaluation output includes:
- observations: number of holdout observations.
- mae: mean absolute error.
- rmse: root mean squared error.
- wape_pct: weighted absolute percentage error; null when total actual demand is zero.
- bias: mean signed error (prediction minus actual); positive values indicate over-forecasting.
- smape_pct: symmetric mean absolute percentage error. Zero/zero pairs contribute zero; the metric ranges from 0 to 200 percent.
- by_series: the same metrics grouped by route and stop.

Aggregate metrics are pooled over all holdout observations, not an unweighted average of route-level percentages.

## HTTP behavior

| Status | Meaning |
| --- | --- |
| 200 | Request processed |
| 400 | Invalid JSON or request fields, data validation failure, or insufficient history |
| 404 | Unknown endpoint |
| 413 | Request body exceeds 1 MiB |
| 415 | Content-Type is not application/json |
| 500 | Unexpected internal processing failure |

Responses include Cache-Control: no-store, X-Content-Type-Options: nosniff, X-Frame-Options: DENY, Referrer-Policy: no-referrer, and a restrictive Content-Security-Policy.

## Limits and operational notes

- JSON request size: 1 MiB.
- Maximum observations per request: 500,000 (the request-byte limit is usually the tighter bound).
- Forecast horizon: 1–365 days.
- The service does not store requests or results.
- Request payloads are not written to logs.
