# PATH architecture

## System boundary

PATH is a single-process Python application with three entry surfaces:

1. CLI for batch forecast generation and holdout evaluation.
2. HTTP API for in-memory forecast and evaluation requests.
3. Python package functions for integration and testing.

The forecasting engine has no runtime third-party dependencies and does not persist request data.

## Data flow

    CSV / JSON file or JSON HTTP request
                  |
                  v
        Parsing and validation
                  |
                  v
       UTC date normalization
                  |
                  v
      Route-stop-day aggregation
                  |
                  v
         Calendar gap policy
                  |
                  v
       Weekly seasonal baseline
                  |
          +-------+--------+
          |                |
          v                v
     Forecast result    Holdout evaluation
          |                |
          v                v
     Atomic CSV/API      JSON metrics

## Module responsibilities

- data.py: CSV/JSON input parsing, field validation, UTC normalization, duplicate aggregation, and missing-date policy.
- models.py: immutable demand observation and forecast result structures.
- forecasting.py: configuration validation, weekly seasonal forecasts, capped trend, heuristic ranges, and chronological holdout metrics.
- io.py: atomic CSV output.
- cli.py: forecast, evaluate, and serve commands.
- api.py: bounded JSON HTTP endpoints and safe response serialization.
- errors.py: expected domain exceptions.

## Contracts and invariants

- A demand observation represents an additive daily boarding count for one route and stop.
- Service dates are UTC calendar dates. Naive timestamps are interpreted as UTC.
- Boardings are non-negative whole numbers.
- Duplicate route/stop/day rows are summed.
- Calendar gaps are rejected by default. Zero filling requires an explicit caller choice.
- Every route/stop series is evaluated independently.
- A forecast horizon is limited to 1–365 days.
- Minimum training history is at least seven daily observations.
- Forecast range values are heuristic estimates, not calibrated confidence intervals.
- Holdout evaluation uses only the observations before the holdout window to generate predictions.

## Extension points

The next model-quality extensions should preserve the current input and output contract by adding optional, versioned feature inputs. Calendar, timetable, disruption, event, and weather data should enter through explicit adapters with source provenance and timezone rules. Model comparison should use rolling-origin evaluation to prevent future information from leaking into training.

Persistence and authentication should remain outside the forecasting domain module. If introduced, they should be isolated behind service-layer interfaces rather than placed in data.py or forecasting.py.
