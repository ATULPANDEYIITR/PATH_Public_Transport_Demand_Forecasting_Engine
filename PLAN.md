# PATH implementation plan

## Definition of done

- [x] Define and validate a documented daily demand input contract.
- [x] Forecast boardings independently for each route and stop.
- [x] Provide a reproducible baseline model with bounded trend and an estimated range.
- [x] Expose forecast and evaluation commands with deterministic CSV/JSON output.
- [x] Expose a health endpoint and a bounded JSON forecast API.
- [x] Add unit and HTTP integration tests for core, error, and edge paths.
- [x] Add Python packaging, configuration examples, CI, and container deployment files.
- [x] Document installation, usage, model assumptions, API, operations, and limitations.
- [x] Add Ruff linting, package build/install, compilation, tests, and CLI checks to CI.
- [x] Pass the GitHub Actions matrix on Python 3.11, 3.12, and 3.13.
- [ ] Verify the full README-only setup from a fresh clone in a Git-capable execution environment. The current execution container cannot resolve github.com.
- [ ] Build and run the container on a Docker-capable host.
- [ ] Create and push backup and release tags. Tag creation is not exposed by the available GitHub connector; the original state is preserved on backup-before-agent.
- [ ] Deploy to a live environment when a deployment platform, domain, and credentials are configured.

## Prioritized milestones

1. **Data and model foundation:** strict ingestion, daily series checks, explicit zero-fill choice, route/stop weekly-seasonal forecast, and holdout metrics.
2. **Interfaces:** CLI for forecast/backtest and a dependency-free JSON HTTP API.
3. **Quality and operations:** tests, input limits, safe CSV output, Ruff lint, CI, non-root container, and health checks.
4. **Documentation and release readiness:** usage guide, sample input, configuration, change log, and progress record.
5. **External verification and deployment:** GitHub-hosted CI passed; full README-only clean-clone and Docker checks require an execution environment with Git/network and Docker access. Tag creation depends on repository ref-write support. Live deployment requires existing hosting configuration and credentials.

## Decisions

- Use Python 3.11+ and the standard library only so the core can be installed without runtime third-party packages.
- Treat input rows for the same route, stop, and service date as additive counts.
- Interpret naive timestamps as UTC and normalize timezone-aware timestamps to UTC before deriving service dates.
- Reject missing calendar dates by default. Zero filling is available only through an explicit option because an absent record does not necessarily mean zero passenger demand.
- Use a transparent weekly-seasonal profile with a capped trend signal. The range is a heuristic estimate, not a calibrated statistical prediction interval.
- Bind the HTTP API to loopback by default. Public exposure requires a trusted TLS/authentication proxy.
- Use Ruff as a CI-only static lint tool; it is not a runtime dependency.
