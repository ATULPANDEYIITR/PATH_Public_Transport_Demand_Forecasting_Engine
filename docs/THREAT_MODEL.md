# PATH threat model

## Assets

- Availability of the forecast API and command-line service.
- Integrity of passenger-count observations and forecast outputs.
- Confidentiality of any operational demand data supplied by an operator.
- Integrity of the source code, package build, and container image.

## Trust boundaries

- File input crosses the local filesystem boundary.
- HTTP JSON requests cross a network boundary.
- The container runtime and host network define the deployment boundary.
- GitHub Actions and third-party workflow actions form the software supply-chain boundary.

## Main threats and current mitigations

| Threat | Current mitigation | Residual risk |
| --- | --- | --- |
| Oversized input | 100 MiB file limit, 1 MiB API body limit, observation count cap | Parsing and aggregation still consume memory proportional to input |
| Malformed demand data | Shared validation, date normalization, integer count checks, gap rejection | Domain-specific plausibility checks are not configurable yet |
| Unintended host exposure | Compose publishes on loopback by default | Operators can override host publishing or bind the server to a public interface |
| Browser content interpretation | JSON content type, nosniff, frame, referrer, and CSP headers | No browser UI is included |
| Container privilege escalation | Non-root user, read-only root filesystem, no-new-privileges, dropped capabilities | Host kernel/runtime vulnerabilities remain outside application control |
| Secret leakage through request logs | Request body is not logged | Standard HTTP access logs include client address and request line |
| Unauthorized API use | Local-only default exposure and proxy guidance | No built-in authentication or rate limiter |
| Forecast misuse | Documented baseline assumptions and holdout evaluation | Operators must validate suitability before operational decisions |
| Dependency compromise | Standard-library runtime and Dependabot configuration | Build tooling and GitHub Actions remain external supply-chain inputs |

## Deployment requirements

Before shared-network or internet exposure, place PATH behind a maintained gateway that provides TLS, authentication, authorization, rate limiting, request-size enforcement, and access logging. Restrict network access to approved clients and avoid forwarding raw passenger-level or personally identifiable information.

## Reporting

Use GitHub's private vulnerability reporting facility for this repository where available. Do not publish credentials, sensitive datasets, or exploit details in a public issue.

## Out of scope

The current service does not implement user accounts, multi-tenancy, passenger identity, payment processing, live vehicle tracking, or persistent storage. These capabilities require separate security and privacy design before implementation.
