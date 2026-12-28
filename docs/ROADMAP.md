# PATH engineering roadmap

This roadmap is derived from the repository assessment. Completed items in the current development branch are marked [x]. Remaining work is prioritized by operational value and dependency.

## P0 — Current platform hardening

- [x] Support bounded JSON-file ingestion using the same validation contract as CSV.
- [x] Add directional forecast bias to evaluation output.
- [x] Add symmetric mean absolute percentage error (sMAPE) with zero-denominator handling.
- [x] Expose holdout evaluation through POST /v1/evaluate.
- [x] Expose readiness and service/model metadata endpoints.
- [x] Add HTTP security response headers.
- [x] Bind published Docker Compose ports to loopback by default.
- [x] Run a Docker image build and HTTP smoke test in CI.
- [x] Run CI on feature-branch pushes as well as pull requests to main.
- [x] Add weekly Dependabot updates for GitHub Actions and Python packaging.

## P1 — Forecast quality and transport-specific intelligence

1. Add regional public-holiday calendars as optional, explicitly configured regressors.
2. Add school-term and school-holiday calendars with jurisdiction and source provenance.
3. Add planned-service-change and timetable version inputs.
4. Add unplanned disruption feeds for closures, diversions, incidents, and major delays.
5. Add scheduled-event features with location, start/end time, and source metadata.
6. Add weather observations and forecast inputs with timestamp and spatial matching rules.
7. Add fares, service frequency, vehicle capacity, and scheduled supply as optional explanatory features.
8. Add route-level and network-level hierarchical reconciliation across stop forecasts.
9. Add route/stop reference metadata and stable identifier mapping.
10. Add rolling-origin cross-validation across multiple chronological folds.
11. Add benchmark comparisons against seasonal-naive and moving-average baselines.
12. Add prediction-interval calibration and empirical coverage diagnostics.
13. Add a model registry containing model version, configuration, training window, and evaluation results.
14. Add demand drift monitoring by route, stop, weekday, and season.
15. Add anomaly flags for missing, duplicated, sudden-zero, and implausible demand observations.
16. Add scenario comparisons for planned schedule and capacity changes.

## P1 — API, data, and application engineering

17. Publish a formal OpenAPI contract generated from the API implementation.
18. Add optional API-key or OAuth2 authentication before any shared-network deployment.
19. Add per-client rate limits and concurrency limits at the API boundary or trusted gateway.
20. Add asynchronous forecast jobs for very large datasets, with durable job status only when needed.
21. Add a storage interface and optional PostgreSQL adapter if audit or historical retention becomes a requirement.
22. Add versioned input schemas and explicit schema migration policy for stored datasets.
23. Add validated bulk export and machine-readable evaluation reports.
24. Add a read-only operational dashboard when named users need a browser workflow.

## P2 — Reliability, scale, and governance

25. Add property-based tests for date normalization, input validation, aggregation, and interval invariants.
26. Add load and soak tests for the HTTP server and large route/stop portfolios.
27. Add performance benchmarks and an agreed latency/memory budget.
28. Add streaming CSV parsing to reduce peak memory for large files.
29. Add structured JSON logs, correlation IDs, and optional OpenTelemetry tracing.
30. Add Prometheus-compatible process and request metrics without exposing demand payloads.
31. Add reproducible build metadata and software bill of materials generation.
32. Pin third-party GitHub Actions to immutable commit SHAs after adopting an update policy.
33. Add static security analysis and container vulnerability scanning.
34. Add signed release artifacts and a documented versioning/release policy.
35. Add backup and recovery procedures if persistent storage is introduced.
36. Add role-based access, audit events, and tenant isolation only when multi-user operation is introduced.

## Delivery order

The current branch implements the P0 platform-hardening set first. The next recommended feature milestone is rolling-origin model evaluation plus a seasonal-naive benchmark. After that, add calendar and disruption features with explicit source provenance. Authentication, persistence, a dashboard, and asynchronous execution should follow only when a real shared deployment and user workflow justify them.
