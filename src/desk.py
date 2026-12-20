"""Serve the bundled desk on loopback. Never expose the repository as a file server."""

import json
import mimetypes
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

WEB = Path(__file__).resolve().parent / "web"


def create_server(dispatch, port):
    token = secrets.token_urlsafe(32)
    assets = {
        "/" + path.relative_to(WEB).as_posix(): path
        for path in WEB.rglob("*")
        if path.is_file() and path.suffix in {".js", ".css", ".woff2", ".svg"}
    }

    class Desk(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def setup(self):
            super().setup()
            self.connection.settimeout(15)

        def reply(self, status, value, mime="application/json"):
            if isinstance(value, dict):
                value = json.dumps(value, allow_nan=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(value)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; object-src 'none'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
            )
            self.end_headers()
            self.wfile.write(value)

        def valid_host(self):
            return self.headers.get("Host") == "127.0.0.1:" + str(
                self.server.server_port
            )

        def do_GET(self):
            if not self.valid_host():
                return self.reply(
                    403, {"error": "Open the loopback address printed at launch."}
                )
            if self.path in ["/", "/index.html"]:
                html = (WEB / "index.html").read_text(encoding="utf8")
                return self.reply(
                    200,
                    html.replace("__SESSION__", token).encode(),
                    "text/html; charset=utf-8",
                )
            if self.path in assets:
                path = assets[self.path]
                return self.reply(
                    200,
                    path.read_bytes(),
                    mimetypes.guess_type(path)[0] or "application/octet-stream",
                )
            self.reply(404, {"error": "Unknown resource."})

        def do_POST(self):
            if (
                not self.valid_host()
                or self.path != "/api"
                or self.headers.get_content_type() != "application/json"
                or not secrets.compare_digest(
                    self.headers.get("X-Desk-Token", "").encode(), token.encode()
                )
            ):
                return self.reply(403, {"error": "Session expired. Reload the desk."})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 128 * 1024:
                    raise ValueError()
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ValueError()
                response = dispatch(payload)
            except (
                TypeError,
                ValueError,
                KeyError,
                IndexError,
                OverflowError,
                RecursionError,
            ):
                return self.reply(
                    400, {"error": "Invalid input. Check your entries and try again."}
                )
            except OSError:
                return self.reply(
                    409,
                    {
                        "error": "Check the folder, permissions or changed files and review again."
                    },
                )
            except Exception:
                return self.reply(
                    500, {"error": "The operation failed. Check your local setup."}
                )
            self.reply(400 if "error" in response else 200, response)

    return ThreadingHTTPServer(("127.0.0.1", port), Desk)


def serve(dispatch, default_port):
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=default_port)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with create_server(dispatch, args.port) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Open {url} in your browser. Press Ctrl+C here to stop.", flush=True)
        if not args.no_browser:
            threading.Timer(0.4, webbrowser.open, args=(url,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
