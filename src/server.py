"""HTTP interface for the in-memory URL shortener."""

import argparse
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qsl, urlsplit

from src import shortener


DEFAULT_PORT = 8000
MAX_REQUEST_BYTES = 8192
STYLES = """
<style>
body { font-family: system-ui, sans-serif; line-height: 1.5; margin: 0 auto;
       max-width: 960px; padding: 1rem; }
input[type=url] { box-sizing: border-box; max-width: 100%; padding: .65rem;
                  width: 36rem; }
button { cursor: pointer; padding: .65rem 1rem; }
a { overflow-wrap: anywhere; }
table { border-collapse: collapse; display: block; max-width: 100%;
        overflow-x: auto; }
th, td { border: 1px solid #bbb; padding: .5rem; text-align: left;
         vertical-align: top; }
.chain-node { display: inline-block; max-width: 100%; vertical-align: top; }
.arrow { padding: 0 .5rem; }
.trace { margin: .4rem 0; overflow-wrap: anywhere; }
</style>
"""


def _page(title, content):
    safe_title = html.escape(title)
    return (
        "<!doctype html><html lang=\"en\"><head>"
        '<meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{safe_title}</title>{STYLES}</head>"
        f"<body><header><nav><a href=\"/\">Shorten another URL</a> · "
        '<a href="/table">Hash table</a></nav></header>'
        f"<main><h1>{safe_title}</h1>{content}</main></body></html>"
    )


def _hash_trace(url, bucket_count):
    current_hash = 0
    steps = []
    for character in url:
        previous_hash = current_hash
        character_code = ord(character)
        current_hash = (
            current_hash * 31 + character_code
        ) % bucket_count
        expression = (
            f"({previous_hash} * 31 + ord({character!r})) "
            f"% {bucket_count} = {current_hash}"
        )
        steps.append(f"<li>{html.escape(expression)}</li>")
    return (
        "<details><summary>Horner hash calculation</summary>"
        f"<ol>{''.join(steps)}</ol></details>"
    )


class ShortenerHandler(BaseHTTPRequestHandler):
    """Render the shortening form, results, and hash-table view."""

    def _send_html(self, status, content):
        body = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status, message):
        content = f"<p>{html.escape(message)}</p>"
        self._send_html(status, _page("Request error", content))

    def _home(self):
        content = (
            '<form action="/shorten" method="post">'
            '<label for="url">URL to shorten</label><br>'
            '<input id="url" name="url" type="url" required '
            'placeholder="https://example.com/page">'
            '<button type="submit">Shorten</button></form>'
        )
        self._send_html(200, _page("URL shortener", content))

    def _table(self):
        table = shortener._url_to_code
        rows = []
        for bucket_number, entries in enumerate(table.iter_buckets()):
            nodes = []
            for url, code in entries:
                safe_url = html.escape(url)
                safe_code = html.escape(code, quote=True)
                node = (
                    '<span class="chain-node">'
                    f"<strong>URL:</strong> <a href=\"{safe_url}\">{safe_url}</a>"
                    "<br><strong>Short code:</strong> "
                    f"<a href=\"/{safe_code}\">{safe_code}</a>"
                    "<br><strong>Short link:</strong> "
                    f"<a href=\"/{safe_code}\">/{safe_code}</a>"
                    f"{_hash_trace(url, table.bucket_count)}"
                    "</span>"
                )
                nodes.append(node)
            chain = (
                '<span class="arrow" aria-label="next node">→</span>'.join(nodes)
                if nodes
                else "<em>empty</em>"
            )
            rows.append(
                f"<tr><th scope=\"row\">{bucket_number}</th>"
                f"<td>{chain}</td></tr>"
            )

        content = (
            "<p>Each chain is shown in linked-list order; arrows connect nodes.</p>"
            "<table><thead><tr><th>Bucket</th><th>Chain</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>"
        )
        self._send_html(200, _page("Hash table", content))

    def _read_url(self):
        content_length = self.headers.get("Content-Length")
        if content_length is None:
            raise ValueError("Content-Length is required")
        try:
            length = int(content_length)
        except ValueError as error:
            raise ValueError("Invalid Content-Length") from error
        if length <= 0 or length > MAX_REQUEST_BYTES:
            raise ValueError("Invalid request body size")

        body = self.rfile.read(length)
        if len(body) != length:
            raise ValueError("Incomplete request body")
        content_type = self.headers.get_content_type()
        if content_type == "text/plain":
            return body.decode("utf-8")
        if content_type == "application/x-www-form-urlencoded":
            fields = parse_qsl(
                body.decode("utf-8"),
                keep_blank_values=True,
                strict_parsing=True,
            )
            if len(fields) != 1 or fields[0][0] != "url":
                raise ValueError("Form must contain exactly one URL field")
            return fields[0][1]
        raise ValueError("Use a plain-text URL or an HTML form")

    def _shorten(self):
        try:
            url = self._read_url()
            code = shortener.shorten(url)
        except (UnicodeDecodeError, ValueError):
            self._error(400, "Invalid URL or request body")
            return

        safe_url = html.escape(url)
        safe_code = html.escape(code, quote=True)
        content = (
            f"<p><strong>Original URL:</strong> {safe_url}</p>"
            "<p><strong>Short link:</strong> "
            f"<a href=\"/{safe_code}\">/{safe_code}</a></p>"
        )
        self._send_html(200, _page("URL shortened", content))

    def _redirect(self, code):
        try:
            url = shortener.expand(code)
        except KeyError:
            self._error(404, "Short code not found")
            return
        self.send_response(302)
        self.send_header("Location", url)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            self._home()
        elif path == "/table":
            self._table()
        elif path.startswith("/") and path != "/":
            self._redirect(path[1:])
        else:
            self._error(404, "Page not found")

    def do_POST(self):
        if urlsplit(self.path).path != "/shorten":
            self._error(404, "Page not found")
            return
        self._shorten()


def main():
    parser = argparse.ArgumentParser(description="Run the URL shortener server")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    arguments = parser.parse_args()

    server = HTTPServer(("0.0.0.0", arguments.port), ShortenerHandler)
    print(f"Serving on port {arguments.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
