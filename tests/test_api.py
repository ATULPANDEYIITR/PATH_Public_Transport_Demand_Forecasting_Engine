"""HTTP API integration tests using an ephemeral local server."""

import json
import threading
import unittest
from datetime import date, timedelta
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from path_demand_forecasting.api import ForecastRequestHandler


class ApiIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), ForecastRequestHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def _post_json(self, path: str, payload: dict) -> dict:
        body = json.dumps(payload).encode()
        request = Request(
            f"{self.base_url}{path}",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=2) as response:
            return json.loads(response.read())

    def _observations(self, days: int) -> list[dict]:
        start = date(2026, 1, 1)
        return [
            {
                "timestamp": (start + timedelta(days=index)).isoformat(),
                "route_id": "R1",
                "stop_id": "S1",
                "boardings": 80 + index % 7,
            }
            for index in range(days)
        ]

    def test_health_endpoint(self) -> None:
        with urlopen(f"{self.base_url}/health", timeout=2) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(json.loads(response.read())["status"], "ok")
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")

    def test_readiness_and_service_metadata_endpoints(self) -> None:
        with urlopen(f"{self.base_url}/ready", timeout=2) as response:
            self.assertEqual(json.loads(response.read())["status"], "ready")
        with urlopen(f"{self.base_url}/v1/info", timeout=2) as response:
            info = json.loads(response.read())
        self.assertIn("model_version", info)
        self.assertIn({"method": "POST", "path": "/v1/evaluate"}, info["endpoints"])

    def test_forecast_endpoint(self) -> None:
        result = self._post_json(
            "/v1/forecast",
            {"observations": self._observations(14), "horizon": 2},
        )
        self.assertEqual(result["forecast_count"], 2)
        self.assertEqual(len(result["forecasts"]), 2)

    def test_evaluation_endpoint_returns_diagnostics(self) -> None:
        result = self._post_json(
            "/v1/evaluate",
            {"observations": self._observations(21), "horizon": 7},
        )["evaluation"]
        self.assertEqual(result["horizon"], 7)
        self.assertEqual(result["series_count"], 1)
        self.assertIn("bias", result)
        self.assertIn("smape_pct", result)

    def test_unsupported_media_type_is_rejected(self) -> None:
        request = Request(
            f"{self.base_url}/v1/forecast",
            data=b"{}",
            headers={"Content-Type": "text/plain"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as context:
            urlopen(request, timeout=2)
        self.assertEqual(context.exception.code, 415)

    def test_non_utf8_json_is_rejected(self) -> None:
        request = Request(
            f"{self.base_url}/v1/forecast",
            data=b"\xff",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as context:
            urlopen(request, timeout=2)
        self.assertEqual(context.exception.code, 400)

    def test_invalid_request_is_rejected(self) -> None:
        request = Request(
            f"{self.base_url}/v1/forecast",
            data=b"{bad json",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as context:
            urlopen(request, timeout=2)
        self.assertEqual(context.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
