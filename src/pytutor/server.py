"""
Lightweight Zero-Dependency HTTP Server & REST API for PyTutor Code Evaluator.

Endpoints:
  - GET  /              -> Interactive dark-mode Coding Playground UI (`web/index.html`)
  - GET  /api/health    -> Service health & version check
  - GET  /api/problems  -> Public problem bank specifications & demo presets
  - POST /api/evaluate  -> Evaluates `{"problem_id": str, "code": str}` and returns full report

Run locally:
  python -m pytutor.server --port 8000
"""

from __future__ import annotations

import argparse
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from . import __version__, evaluate_submission, list_problems

MAX_PAYLOAD_BYTES = 64 * 1024  # 64 KB cap on submitted code payloads
WEB_INDEX_PATH = Path(__file__).resolve().parent / "web" / "index.html"

# Curated playground presets so instructors/recruiters can one-click test each analyzer capability
PLAYGROUND_PRESETS: dict[str, dict[str, str]] = {
    "two_sum": {
        "optimal": (
            "def two_sum(nums: list[int], target: int) -> list[int]:\n"
            "    seen: dict[int, int] = {}\n"
            "    for idx, value in enumerate(nums):\n"
            "        complement = target - value\n"
            "        if complement in seen:\n"
            "            return [seen[complement], idx]\n"
            "        seen[value] = idx\n"
            "    return []\n"
        ),
        "suboptimal": (
            "def two_sum(nums: list[int], target: int) -> list[int]:\n"
            "    # Correct answers, but nested O(n^2) loops!\n"
            "    for i in range(len(nums)):\n"
            "        for j in range(i + 1, len(nums)):\n"
            "            if nums[i] + nums[j] == target:\n"
            "                return [i, j]\n"
            "    return []\n"
        ),
        "infinite_loop": (
            "def two_sum(nums: list[int], target: int) -> list[int]:\n"
            "    i = 0\n"
            "    while i < len(nums):\n"
            "        # Forgot to increment i -> TimeLimitExceeded!\n"
            "        if nums[i] == target:\n"
            "            return [i, i]\n"
            "    return []\n"
        ),
        "security_violation": (
            "import os\n\n"
            "def two_sum(nums: list[int], target: int) -> list[int]:\n"
            "    os.listdir('.')\n"
            "    return [0, 1]\n"
        ),
    }
}


class PyTutorRequestHandler(BaseHTTPRequestHandler):
    """REST API + Single-Page Playground HTTP handler."""

    server_version = f"PyTutorHTTP/{__version__}"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # Keep console logs clean during unit tests unless explicitly enabled
        if getattr(self.server, "verbose_logs", True):
            super().log_message(format, *args)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, status: int, html: str) -> None:
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        route = parsed.path

        if route in {"/", "/index.html"}:
            if WEB_INDEX_PATH.is_file():
                self._send_html(HTTPStatus.OK, WEB_INDEX_PATH.read_text(encoding="utf-8"))
            else:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Playground UI asset not found."})
            return

        if route == "/api/health":
            self._send_json(HTTPStatus.OK, {"status": "ok", "version": __version__})
            return

        if route == "/api/problems":
            self._send_json(
                HTTPStatus.OK,
                {
                    "problems": list_problems(),
                    "presets": PLAYGROUND_PRESETS,
                },
            )
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint '{route}'."})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/api/evaluate":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint '{parsed.path}'."})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid Content-Length header."})
            return

        if content_length <= 0 or content_length > MAX_PAYLOAD_BYTES:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": f"Request payload must be between 1 and {MAX_PAYLOAD_BYTES} bytes."},
            )
            return

        raw_body = self.rfile.read(content_length)
        try:
            data = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Malformed JSON request body."})
            return

        if not isinstance(data, dict):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "JSON body must be an object."})
            return

        problem_id = data.get("problem_id")
        code = data.get("code")
        timeout_sec = data.get("timeout_seconds", 1.2)

        if not isinstance(problem_id, str) or not problem_id.strip():
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Field 'problem_id' (non-empty string) is required."})
            return

        if not isinstance(code, str):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Field 'code' (string) is required."})
            return

        try:
            bounded_timeout = max(0.2, min(float(timeout_sec), 3.0))
        except (TypeError, ValueError):
            bounded_timeout = 1.2

        try:
            report = evaluate_submission(
                problem_id=problem_id,
                code=code,
                timeout_seconds=bounded_timeout,
            )
        except KeyError as exc:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
            return

        self._send_json(HTTPStatus.OK, report.to_dict())


def create_server(host: str = "127.0.0.1", port: int = 8000, verbose_logs: bool = True) -> ThreadingHTTPServer:
    """Instantiate a `ThreadingHTTPServer` bound to `(host, port)`."""
    httpd = ThreadingHTTPServer((host, port), PyTutorRequestHandler)
    httpd.verbose_logs = verbose_logs  # type: ignore[attr-defined]
    return httpd


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pytutor-server",
        description="Start the PyTutor Interactive Coding Playground & REST API server.",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000)")
    args = parser.parse_args(argv)

    server = create_server(host=args.host, port=args.port, verbose_logs=True)
    actual_host, actual_port = server.server_address[:2]
    print(f"PyTutor Grading Studio running at http://{actual_host}:{actual_port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down PyTutor server.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
