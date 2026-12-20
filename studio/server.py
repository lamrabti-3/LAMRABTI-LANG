#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LAN-accessible web server for the LAM-E 2D drafting studio."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    from .geometry import DrawingError, compile_drawing
except ImportError:  # direct execution from the studio directory
    from geometry import DrawingError, compile_drawing

ROOT = Path(__file__).resolve().parent
HOST = "0.0.0.0"
PORT = 8765


class Handler(BaseHTTPRequestHandler):
    server_version = "LAM-E-Studio/0.8.1"

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            page = (ROOT / "index.html").read_bytes()
            self._send(200, page, "text/html; charset=utf-8")
            return
        # Serve only explicitly allowed built-in examples; no arbitrary paths.
        if self.path == "/examples/house-4-floors.lam":
            example = ROOT.parent / "examples" / "house-4-floors.lam"
            if example.is_file():
                self._send(200, example.read_bytes(), "text/plain; charset=utf-8")
                return
        self._send(404, b"Not found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:
        if self.path != "/compile":
            self._send(404, b'{"error":"Not found"}', "application/json; charset=utf-8")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > 512_000:
            self._send(413, '{"error":"حجم الطلب غير صالح."}'.encode("utf-8"), "application/json; charset=utf-8")
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            source = payload.get("source", "")
            if not isinstance(source, str):
                raise DrawingError("محتوى الرسم يجب أن يكون نصاً.")
            result = compile_drawing(source)
            body = json.dumps(result, ensure_ascii=False).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
        except DrawingError as exc:
            body = json.dumps({"error": exc.message, "line": exc.line}, ensure_ascii=False).encode("utf-8")
            self._send(400, body, "application/json; charset=utf-8")
        except (UnicodeDecodeError, json.JSONDecodeError):
            body = json.dumps({"error": "تعذر قراءة النص المرسل."}, ensure_ascii=False).encode("utf-8")
            self._send(400, body, "application/json; charset=utf-8")

    def log_message(self, fmt: str, *args: object) -> None:
        # Keep Termux console output quiet; startup prints the local URL.
        return


def serve() -> None:
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"LAM-E Studio listening on all network interfaces at port {PORT}", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    serve()
