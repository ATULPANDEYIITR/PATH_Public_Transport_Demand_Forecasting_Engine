# Repository assessment

Assessment date: 28 December 2026  
Repository: ATULPANDEYIITR/PATH_Public_Transport_Demand_Forecasting_Engine  
Inspected baseline: main at 813ab565d948bd2c05e3a78c3bec8713dda3efd5

## Executive summary

PATH is a compact Python 3.11+ public-transport demand forecasting application. Its implementation is a transparent, dependency-free baseline rather than a trained machine-learning platform. The existing design is intentionally small: a Python package, command-line interface, threaded JSON API, CSV output, tests, packaging metadata, a Docker image, and GitHub Actions.

The initial repository snapshot contained 9 Python package modules, a top-level compatibility entry point, 5 test files, one sample CSV, a single CI workflow, and Docker/Compose configuration. It did not contain a frontend, database, migrations, authentication provider, or external integration. Those absences are not automatically defects for the current in-memory service.

## Existing capabilities

- Parse and validate demand observations with route, stop, date, and non-negative boarding counts.
- Normalize timezone-aware service timestamps to UTC dates.
- Aggregate duplicate route/stop/day rows and reject calendar gaps unless zero filling is explicitly requested.
- Forecast independent route/stop series using weekday averages and a capped recent trend.
- Produce heuristic lower and upper forecast bounds.
- Evaluate a chronological holdout using MAE, RMSE, and WAPE.
- Expose GET /health and POST /v1/forecast.
- Generate forecast CSV files atomically through the CLI.
- Run as a non-root container with a read-only root filesystem, dropped capabilities, and a health check.
- Run Ruff, package installation, compilation, unit tests, HTTP integration tests, and CLI checks in a Python 3.11/3.12/3.13 CI matrix.

## Structure inspected

- path_demand_forecasting/: API, CLI, validation, forecasting, models, errors, and output helpers.
- tests/: data, model, CLI, and HTTP integration coverage.
- data/: synthetic sample demand observations.
- .github/workflows/: Python quality workflow.
- Dockerfile, compose.yaml, .dockerignore, .env.example, pyproject.toml, and requirements.txt.
- README.md, PLAN.md, PROGRESS.md, and CHANGELOG.md.

## Findings and priorities

| Area | Finding | Priority |
| --- | --- | --- |
| Data ingestion | README describes file-based JSON input, but the original loader handled CSV only. | P0 |
| Evaluation | Backtest reported MAE/RMSE/WAPE but did not expose directional bias or sMAPE. | P0 |
| API | No evaluation endpoint, readiness signal, or machine-readable service metadata. | P0 |
| Container network | Compose published the API on all host interfaces by default, despite local-first guidance. | P0 |
| CI | Existing CI tested Python but did not build and start the Docker image. Push runs were restricted to main. | P0 |
| Security | API intentionally has no authentication or TLS; public exposure requires a trusted proxy. | P1 |
| Monitoring | No Prometheus metrics, tracing, or persistent audit trail. | P2 |
| Model quality | No holiday, event, disruption, timetable, or capacity covariates. | P1 |
| Model quality | Forecast bounds are heuristic and not statistically calibrated. | P1 |
| Testing | No dedicated stress, load, property-based, or long-horizon backtest suite. | P2 |
| Persistence | No database or durable job history; requests run in memory. | P2, only when retention is required |
| Frontend | No browser dashboard. The current product is CLI + HTTP API. | P2, only when user workflows require it |
| Governance | No SECURITY.md or automated dependency-update configuration. | P1 |
| Licensing | No LICENSE file was present. Do not add a license without an owner decision. | Owner decision |

## Security and operational observations

- The HTTP API does not implement authentication, authorization, rate limiting, or TLS. Keep it local or place it behind a trusted reverse proxy with those controls.
- Request bodies are limited to 1 MiB. File input is bounded to 100 MiB and 500,000 observations.
- Passenger counts are aggregated observations. The application does not implement passenger identity or persist request payloads.
- Docker uses a non-root account, read-only root filesystem, no-new-privileges, and dropped Linux capabilities.
- The default branch was not protected in the branch metadata inspected. The connected account had admin and push access.
- No database migrations or dependency-heavy runtime components were present.
- CI run #5, associated with commit 813ab565d948bd2c05e3a78c3bec8713dda3efd5, completed successfully across Python 3.11, 3.12, and 3.13 on 22 December 2026. The earlier run #3 failed, then the later lint cleanup and run #5 succeeded.

## Scope decisions

The current change set preserves the Python standard-library runtime and the existing CLI/API architecture. It does not introduce a database, user-account system, frontend framework, or unneeded third-party runtime dependency. Those additions should be driven by a concrete deployment or product requirement.
