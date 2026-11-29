import importlib
import http.client
import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path
from urllib.parse import urlencode

from src import shortener


class ShortenerHTTPTests(unittest.TestCase):
    def setUp(self):
        self.server_process = None
        self._start_server()

    def tearDown(self):
        self._stop_server()

    def _start_server(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]

        repository_root = Path(__file__).resolve().parents[1]
        self.server_process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "src.server",
                "--port",
                str(self.port),
            ],
            cwd=repository_root,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if self.server_process.poll() is not None:
                self.fail("HTTP server exited before accepting connections")
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=0.1):
                    return
            except OSError:
                time.sleep(0.05)

        self._stop_server()
        self.fail("HTTP server did not start on the requested port")

    def _stop_server(self):
        if self.server_process is None or self.server_process.poll() is not None:
            return
        self.server_process.terminate()
        try:
            self.server_process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.server_process.kill()
            self.server_process.wait(timeout=3)

    def _request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        try:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            return response.status, response.headers, response.read()
        finally:
            connection.close()

    def test_home_and_table_pages_render_mobile_and_hash_information(self):
        home_status, _, home_body = self._request("GET", "/")
        self.assertEqual(home_status, 200)
        self.assertIn(b"<form", home_body.lower())
        self.assertIn(b'name="viewport"', home_body.lower())
        self.assertIn(b'name="strategy"', home_body.lower())

        first_url = "https://example.com/collision-a"
        second_url = "https://example.com/collision-i"
        for url in (first_url, second_url):
            status, _, _ = self._request(
                "POST",
                "/shorten",
                body=url,
                headers={"Content-Type": "text/plain"},
            )
            self.assertEqual(status, 200)

        table_status, _, table_body = self._request("GET", "/table")
        self.assertEqual(table_status, 200)
        self.assertIn(first_url.encode(), table_body)
        self.assertIn(second_url.encode(), table_body)
        self.assertIn(b"/0", table_body)
        self.assertIn(b"/1", table_body)
        self.assertIn(b"ord(", table_body)
        self.assertTrue(
            any(marker in table_body for marker in (b"\xe2\x86\x92", b"->", b"-&gt;")),
            "colliding entries should be shown as a linked chain",
        )

    def test_plain_text_post_returns_result_and_redirects(self):
        url = "https://example.com/plain"
        status, _, body = self._request(
            "POST",
            "/shorten",
            body=url,
            headers={"Content-Type": "text/plain"},
        )

        self.assertEqual(status, 200)
        self.assertIn(url.encode(), body)
        self.assertIn(b"/0", body)

        redirect_status, headers, _ = self._request("GET", "/0")
        self.assertEqual(redirect_status, 302)
        self.assertEqual(headers["Location"], url)

    def test_form_post_is_accepted_and_invalid_url_returns_400(self):
        url = "https://example.com/form"
        form_body = urlencode({"url": url})
        form_status, _, result_body = self._request(
            "POST",
            "/shorten",
            body=form_body,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

        self.assertEqual(form_status, 200)
        self.assertIn(url.encode(), result_body)

        invalid_status, _, _ = self._request(
            "POST",
            "/shorten",
            body="ftp://example.com/file",
            headers={"Content-Type": "text/plain"},
        )
        self.assertEqual(invalid_status, 400)

        malformed_status, _, _ = self._request(
            "POST",
            "/shorten",
            body="not-json",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(malformed_status, 400)

    def test_linear_probing_can_be_selected_and_inspected(self):
        urls = (
            "https://example.com/collision-a",
            "https://example.com/collision-i",
        )
        for index, url in enumerate(urls):
            form_body = urlencode({"url": url, "strategy": "linear_probing"})
            status, _, result_body = self._request(
                "POST",
                "/shorten",
                body=form_body,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            self.assertEqual(status, 200)
            self.assertIn(
                f"/{index}?strategy=linear_probing".encode(),
                result_body,
            )

        redirect_status, headers, _ = self._request(
            "GET",
            "/0?strategy=linear_probing",
        )
        self.assertEqual(redirect_status, 302)
        self.assertEqual(headers["Location"], urls[0])

        table_status, _, table_body = self._request(
            "GET",
            "/table?strategy=linear_probing",
        )
        self.assertEqual(table_status, 200)
        for url in urls:
            self.assertIn(url.encode(), table_body)
        self.assertIn(b"Probe path", table_body)
        self.assertIn(" → ".encode(), table_body)
        self.assertIn(b"ord(", table_body)

    def test_invalid_and_unknown_codes_return_404(self):
        for code in ("not_valid", "ZZZZZZZZZZ"):
            with self.subTest(code=code):
                status, _, _ = self._request("GET", f"/{code}")
                self.assertEqual(status, 404)

    def test_restarting_server_discards_in_memory_urls(self):
        status, _, _ = self._request(
            "POST",
            "/shorten",
            body="https://example.com/temporary",
            headers={"Content-Type": "text/plain"},
        )
        self.assertEqual(status, 200)

        status, headers, _ = self._request("GET", "/0")
        self.assertEqual(status, 302)
        self.assertEqual(headers["Location"], "https://example.com/temporary")

        self._stop_server()
        self._start_server()

        status, _, _ = self._request("GET", "/0")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
