"""HTTP API integration tests using an ephemeral local server."""

from datetime import date, timedelta
from http.server import ThreadingHTTPServer
import json
import threading
import unittest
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

    def test_health_endpoint(self) -> None:
        with urlopen(f"{self.base_url}/health", timeout=2) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(json.loads(response.read())["status"], "ok")

    def test_forecast_endpoint(self) -> None:
        start = date(2026, 1, 1)
        observations = [
            {"timestamp": (start + timedelta(days=index)).isoformat(), "route_id": "R1", "stop_id": "S1", "boardings": 80 + index % 7}
            for index in range(14)
        ]
        body = json.dumps({"observations": observations, "horizon": 2}).encode()
        request = Request(
            f"{self.base_url}/v1/forecast", data=body,
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with urlopen(request, timeout=2) as response:
            result = json.loads(response.read())
        self.assertEqual(result["forecast_count"], 2)
        self.assertEqual(len(result["forecasts"]), 2)

    def test_unsupported_media_type_is_rejected(self) -> None:
        request = Request(
            f"{self.base_url}/v1/forecast", data=b"{}",
            headers={"Content-Type": "text/plain"}, method="POST",
        )
        with self.assertRaises(HTTPError) as context:
            urlopen(request, timeout=2)
        self.assertEqual(context.exception.code, 415)

    def test_non_utf8_json_is_rejected(self) -> None:
        request = Request(
            f"{self.base_url}/v1/forecast", data=b"\xff",
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with self.assertRaises(HTTPError) as context:
            urlopen(request, timeout=2)
        self.assertEqual(context.exception.code, 400)

    def test_invalid_request_is_rejected(self) -> None:
        request = Request(
            f"{self.base_url}/v1/forecast", data=b"{bad json",
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with self.assertRaises(HTTPError) as context:
            urlopen(request, timeout=2)
        self.assertEqual(context.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
