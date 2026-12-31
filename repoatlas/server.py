"""Loopback-only dashboard server."""

from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
import json
from pathlib import Path
from urllib.parse import urlsplit

from .analysis import analyze


ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/style.css": ("style.css", "text/css")}


class DashboardHandler(BaseHTTPRequestHandler):
    repository: Path
    limit: int

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path == "/api/report":
            body = json.dumps(analyze(self.repository, self.limit), ensure_ascii=False).encode("utf-8")
            content_type = "application/json"
        elif path in ASSETS:
            filename, content_type = ASSETS[path]
            body = files("repoatlas").joinpath("static", filename).read_bytes()
        else:
            self.send_error(404, "Not found")
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def serve(repository: Path, port: int, limit: int) -> None:
    handler = type("BoundDashboardHandler", (DashboardHandler,), {"repository": repository, "limit": limit})
    with ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        print(f"RepoAtlas: http://127.0.0.1:{server.server_port}", flush=True)
        print("Press Ctrl+C to stop.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
