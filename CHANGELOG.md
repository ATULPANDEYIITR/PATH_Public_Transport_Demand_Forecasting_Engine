# Changelog

All notable project changes are recorded here.

## [Unreleased]

### Added

- Daily route/stop passenger demand ingestion and validation.
- Weekly-seasonal demand forecasts with a capped trend signal and estimated ranges.
- CSV forecast and holdout-evaluation CLI commands.
- JSON HTTP forecast API and health endpoint.
- Unit and HTTP integration tests, sample input, Python packaging, Ruff linting in CI, and container deployment files.

### Security and reliability

- Added bounded CSV/HTTP payload sizes, strict field validation, safe error responses, and atomic forecast-file output.
- Configured the container to run as a non-root user with a read-only filesystem and dropped Linux capabilities.
