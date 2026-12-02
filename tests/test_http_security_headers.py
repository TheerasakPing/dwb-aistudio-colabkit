"""Regression tests for browser-facing security headers."""
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.request import urlopen

import app


class HTTPSecurityHeaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp.name)
        (self.workspace / "projects").mkdir()
        (self.workspace / "examples").mkdir()
        self.server = app.create_server(self.workspace, 0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def assert_security_headers(self, headers):
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(headers.get("Referrer-Policy"), "no-referrer")
        self.assertEqual(
            headers.get("Permissions-Policy"),
            "camera=(), microphone=(), geolocation=()",
        )
        self.assertEqual(headers.get("Cross-Origin-Resource-Policy"), "same-origin")
        self.assertEqual(headers.get("Cross-Origin-Opener-Policy"), "same-origin")

    def test_diagnostics_response_has_security_headers_and_restrictive_csp(self):
        with urlopen(self.base + "/api/diagnostics") as response:
            self.assertEqual(response.status, 200)
            self.assert_security_headers(response.headers)
            csp = response.headers.get("Content-Security-Policy", "")
            for directive in (
                "default-src 'self'",
                "base-uri 'self'",
                "form-action 'self'",
                "connect-src 'self'",
                "script-src 'self'",
                "frame-ancestors 'none'",
                "object-src 'none'",
            ):
                self.assertIn(directive, csp)

    def test_static_html_response_has_security_headers(self):
        with urlopen(self.base + "/") as response:
            self.assertEqual(response.status, 200)
            self.assert_security_headers(response.headers)
            self.assertIn("text/html", response.headers.get("Content-Type", ""))


if __name__ == "__main__":
    unittest.main()
