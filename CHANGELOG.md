# Changelog

All notable project changes are recorded here.

## [Unreleased]

### Added

- Bounded JSON-file ingestion using the existing CSV validation and aggregation rules.
- Directional bias and sMAPE metrics in holdout evaluation.
- POST /v1/evaluate, GET /ready, and GET /v1/info endpoints.
- HTTP response security headers for cache, MIME sniffing, framing, referrer, and content policy.
- Repository assessment, architecture reference, API reference, threat model, operations guide, and prioritized development roadmap.
- Weekly Dependabot update configuration for GitHub Actions and Python packaging.

### Changed

- Docker Compose now publishes its host port on loopback by default.
- CI now runs on pushes to feature branches and includes a Docker build/runtime smoke test.
- README and CLI help now describe CSV and JSON input consistently.

### Security and reliability

- Preserved the standard-library runtime and the existing forecasting architecture.
- Kept API authentication/TLS as explicit gateway requirements instead of implying the unauthenticated service is safe for public exposure.
