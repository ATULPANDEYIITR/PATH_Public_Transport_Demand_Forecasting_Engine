# Operations guide

## Deployment profile

PATH is a single-process, in-memory service. It is suitable for local analysis and controlled internal use behind a trusted gateway. It is not a multi-tenant service and does not provide built-in authentication, TLS, rate limiting, or durable request storage.

## Local container deployment

1. Install Docker Engine and the Compose plugin.
2. Review .env.example and create a local .env only when a configuration override is needed.
3. Start the application:

       docker compose up --build -d

4. Check readiness:

       curl http://127.0.0.1:8080/ready

5. Inspect service logs:

       docker compose logs --follow path-api

6. Stop the service:

       docker compose down

Compose publishes the host-side port on 127.0.0.1 by default. The process inside the container listens on port 8080. Do not change the host bind address to a public interface without placing a trusted security gateway in front of the service.

## Direct process deployment

Create a Python 3.11+ virtual environment, install the package, and bind to loopback:

    python -m pip install .
    python main.py serve --host 127.0.0.1 --port 8080

Set PATH_LOG_LEVEL to DEBUG, INFO, WARNING, or ERROR as appropriate. PATH_HOST and PATH_PORT are read by the serve command when explicit CLI options are not supplied.

## Health signals

- GET /health is a liveness check. It reports that the HTTP process is serving.
- GET /ready is a readiness check. Because the application has no database or external service dependency, it currently reports ready when the process handles the request.
- GET /v1/info reports service/model versions and input limits.
- Docker health checks call GET /health inside the container.

These endpoints do not test the quality or freshness of an input dataset.

## Resource and input limits

- CSV/JSON files: 100 MiB maximum.
- File/API observations: 500,000 maximum.
- HTTP JSON request body: 1 MiB maximum.
- Forecast horizon: 1–365 days.
- Memory use grows with input observations, route/stop cardinality, and forecast horizon.

For larger workloads, benchmark actual operator datasets before raising limits. Streaming ingestion and asynchronous jobs are roadmap items, not current capabilities.

## Logs and data handling

The service logs HTTP request metadata through Python logging. It does not log submitted observation bodies. Requests and forecasts are held in memory only and are not persisted. The application does not support passenger identity data; supply aggregated boarding counts only.

Operators remain responsible for protecting input files, host logs, backups, and any gateway logs.

## Security controls

The container uses a non-root account, read-only root filesystem, dropped Linux capabilities, no-new-privileges, and a health check. Compose publishes only on loopback by default.

Before shared-network deployment, a gateway must provide TLS, authentication, authorization, rate limiting, network restrictions, and suitable access logging. Keep secrets outside source control and do not put credentials in forecast input files.

## Upgrade and rollback

1. Review the change log and release notes.
2. Pull the intended branch or release.
3. Rebuild the container:

       docker compose build --pull
       docker compose up -d

4. Check /health and /ready, then exercise /v1/info and an approved forecast smoke test.
5. Roll back by checking out the previously deployed commit and rebuilding the image.

The current application has no database migrations or persistent application state, so rollback does not require a database downgrade. This changes if persistence is added in a later milestone.

## Incident triage

- Unhealthy container: inspect docker compose ps and docker compose logs path-api.
- HTTP 400: verify JSON shape, date format, route/stop identifiers, daily continuity, and history length.
- HTTP 413: reduce request size or split the input into supported batches.
- HTTP 415: set Content-Type to application/json.
- Unexpected 500: preserve the request timestamp and server logs; never include sensitive passenger details in a public issue.
- Poor forecast quality: run a chronological holdout evaluation and compare results to a seasonal-naive benchmark before changing operational plans.
