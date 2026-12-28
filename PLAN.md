# PATH implementation plan

## Current baseline

PATH is a Python 3.11+ route/stop demand forecasting engine with a standard-library CLI, JSON HTTP API, CSV export, chronological holdout evaluation, unit/integration tests, and Docker deployment. The service is in-memory and intentionally has no frontend, database, or account system.

## Definition of done

- [x] Define and validate the daily demand input contract.
- [x] Support bounded CSV and JSON-file ingestion.
- [x] Forecast boardings independently for each route and stop.
- [x] Provide a reproducible weekly-seasonal baseline with bounded trend and heuristic range.
- [x] Expose forecast and evaluation commands.
- [x] Report MAE, RMSE, WAPE, directional bias, and sMAPE for holdout evaluations.
- [x] Expose liveness, readiness, service metadata, forecast, and evaluation HTTP endpoints.
- [x] Add unit and HTTP integration tests for core, error, and edge paths.
- [x] Add Python packaging, Ruff linting, CI, and container deployment files.
- [x] Bind the published Compose host port to loopback by default.
- [x] Add a Docker build and runtime smoke test to CI.
- [x] Document setup, usage, model assumptions, API, security, operations, architecture, and limitations.
- [ ] Verify all updated GitHub Actions jobs on the development pull request.
- [ ] Perform an independent Docker Compose test on a Docker-capable operator host.
- [ ] Complete clean-clone installation from a local Git-capable environment.
- [ ] Add a release and tag policy after the repository owner confirms versioning expectations.
- [ ] Deploy only after a platform, domain, gateway, and credentials are configured.

## Development priorities

1. Data contract and validation.
2. Forecasting and evaluation quality.
3. HTTP interface and error handling.
4. Container and CI reliability.
5. Documentation, threat model, and operational guidance.
6. Rolling-origin validation, seasonal-naive benchmark, and prediction interval calibration.
7. Transport calendar, disruption, timetable, capacity, event, and weather features with source provenance.
8. Persistence, authentication, dashboards, and asynchronous jobs only when a shared deployment requires them.

## Decisions

- Use Python 3.11+ and the standard library for runtime functionality.
- Treat rows with the same route, stop, and service date as additive counts.
- Interpret naive timestamps as UTC and normalize offset-aware timestamps to UTC before deriving service dates.
- Reject missing calendar dates by default. Zero filling requires an explicit option.
- Keep forecast ranges labeled as heuristic until calibrated on operator data.
- Keep the API loopback-bound by default. Public exposure requires a trusted TLS/authentication gateway.
- Do not introduce a database, frontend, or user-account system without a concrete use case.
