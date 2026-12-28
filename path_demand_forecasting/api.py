"""Small standard-library HTTP API for health checks and forecast requests."""

import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from . import __version__
from .data import MAX_OBSERVATIONS, parse_observations
from .errors import ForecastError
from .forecasting import MODEL_VERSION, ForecastConfig, backtest, forecast

LOGGER = logging.getLogger(__name__)
MAX_REQUEST_BYTES = 1_048_576


class ForecastHTTPServer(ThreadingHTTPServer):
    """Threaded server with daemon request threads and address reuse."""

    daemon_threads = True
    allow_reuse_address = True


class ForecastRequestHandler(BaseHTTPRequestHandler):
    """HTTP handler with bounded JSON input and no external dependencies."""

    server_version = "PATHForecast"
    sys_version = ""

    def log_message(self, format_string: str, *args: Any) -> None:
        LOGGER.info("%s - %s", self.client_address[0], format_string % args)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send_json(200, {"status": "ok", "service": "PATH", "version": __version__})
            return
        if self.path == "/ready":
            self._send_json(200, {"status": "ready", "service": "PATH"})
            return
        if self.path == "/v1/info":
            self._send_json(
                200,
                {
                    "service": "PATH",
                    "version": __version__,
                    "model_version": MODEL_VERSION,
                    "limits": {
                        "max_request_bytes": MAX_REQUEST_BYTES,
                        "max_observations": MAX_OBSERVATIONS,
                        "max_forecast_horizon_days": 365,
                    },
                    "endpoints": [
                        {"method": "GET", "path": "/health"},
                        {"method": "GET", "path": "/ready"},
                        {"method": "GET", "path": "/v1/info"},
                        {"method": "POST", "path": "/v1/forecast"},
                        {"method": "POST", "path": "/v1/evaluate"},
                    ],
                },
            )
            return
        self._send_json(404, {"error": "not_found", "message": "Endpoint not found."})

    def do_POST(self) -> None:
        if self.path not in {"/v1/forecast", "/v1/evaluate"}:
            self._send_json(404, {"error": "not_found", "message": "Endpoint not found."})
            return
        content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            self._send_json(415, {"error": "unsupported_media_type", "message": "Content-Type must be application/json."})
            return
        raw_length = self.headers.get("Content-Length")
        try:
            content_length = int(raw_length) if raw_length is not None else -1
        except ValueError:
            content_length = -1
        if content_length < 0:
            self._send_json(400, {"error": "invalid_content_length", "message": "A valid Content-Length header is required."})
            return
        if content_length > MAX_REQUEST_BYTES:
            self._send_json(413, {"error": "payload_too_large", "message": "Request body exceeds the 1 MiB limit."})
            return

        try:
            request_body = self.rfile.read(content_length).decode("utf-8")
            payload = json.loads(request_body)
            if not isinstance(payload, dict):
                raise ForecastError("Request body must be a JSON object.")
            records = payload.get("observations")
            if not isinstance(records, list):
                raise ForecastError("observations must be a JSON array.")
            horizon = payload.get("horizon", 7)
            if isinstance(horizon, bool) or not isinstance(horizon, int):
                raise ForecastError("horizon must be an integer.")
            fill_missing_zero = payload.get("fill_missing_zero", False)
            if not isinstance(fill_missing_zero, bool):
                raise ForecastError("fill_missing_zero must be a boolean.")
            observations = parse_observations(records)
            if self.path == "/v1/evaluate":
                self._send_json(
                    200,
                    {"evaluation": backtest(observations, horizon, fill_missing_zero=fill_missing_zero)},
                )
                return
            results = forecast(
                observations,
                ForecastConfig(horizon=horizon),
                fill_missing_zero=fill_missing_zero,
            )
            self._send_json(
                200,
                {
                    "model_version": results[0].model_version if results else None,
                    "forecast_count": len(results),
                    "forecasts": [item.as_dict() for item in results],
                },
            )
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_json(400, {"error": "invalid_json", "message": "Request body must contain valid UTF-8 JSON."})
        except (ForecastError, ValueError) as exc:
            self._send_json(400, {"error": "invalid_request", "message": str(exc)})
        except RecursionError:
            self._send_json(400, {"error": "invalid_json", "message": "JSON nesting exceeds the supported parser depth."})
        except (BrokenPipeError, ConnectionResetError):
            LOGGER.debug("Client disconnected before response completion.")
        except Exception:
            LOGGER.exception("Unexpected error while processing request.")
            self._send_json(500, {"error": "internal_error", "message": "The request could not be completed."})


def serve(host: str = "127.0.0.1", port: int = 8080) -> None:
    """Start the API server. Use a trusted reverse proxy for public deployments."""
    if not 1 <= port <= 65535:
        raise ValueError("port must be between 1 and 65535.")
    server = ForecastHTTPServer((host, port), ForecastRequestHandler)
    LOGGER.info("PATH API listening on http://%s:%s", host, port)
    try:
        server.serve_forever(poll_interval=0.5)
    finally:
        server.server_close()
