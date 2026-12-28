# Security Policy

## Supported deployment model

The current PATH service is a local-first, single-process application. The HTTP API does not implement authentication, authorization, rate limiting, or TLS. Keep direct access on loopback or use a trusted gateway that provides those controls before any shared-network deployment.

The input contract is for aggregated passenger boarding counts. Do not submit passenger-identifiable information, credentials, or secrets.

## Reporting a vulnerability

Use GitHub's private vulnerability reporting facility for this repository where available. If private reporting is unavailable, contact the repository maintainer through the GitHub profile and request a private reporting channel.

Do not publish credentials, personal data, sensitive datasets, or exploit details in a public issue.

## Security review scope

Reports are especially useful for input parsing, HTTP request handling, container configuration, dependency/build tooling, and CI workflow permissions. Please include the affected commit, reproduction steps, expected impact, and a safe proof of concept that does not expose real operational data.

## Operational controls

- Keep host port publishing bound to loopback unless a trusted gateway is configured.
- Keep secrets out of source control and forecast datasets.
- Use maintained Python and Docker versions.
- Review Dependabot and GitHub Actions updates before merging.
- Treat forecast outputs as operational decision support, not guaranteed passenger counts.
