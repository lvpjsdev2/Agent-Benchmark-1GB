#!/usr/bin/env python3
"""Expose an OpenAI-compatible seam for an OpenCrust gateway."""

from __future__ import annotations

import argparse
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def _post_json(url: str, body: dict, timeout: float) -> tuple[int, dict]:
    request = Request(
        url,
        method="POST",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=timeout) as response:
        return response.status, json.loads(response.read())


def make_handler(upstream: str, timeout: float) -> type[BaseHTTPRequestHandler]:
    upstream = upstream.rstrip("/")

    class Handler(BaseHTTPRequestHandler):
        server_version = "OpenCrustBenchAdapter/1"

        def log_message(self, format: str, *args: object) -> None:
            return

        def _json(self, status: int, body: dict) -> None:
            payload = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self) -> None:
            if self.path == "/health":
                try:
                    with urlopen(f"{upstream}/health", timeout=1.0) as response:
                        healthy = response.status == 200
                    self._json(200 if healthy else 503, {"ok": healthy})
                except (HTTPError, URLError, TimeoutError):
                    self._json(503, {"ok": False})
            else:
                self._json(404, {"error": "not found"})

        def do_POST(self) -> None:
            if self.path != "/v1/chat/completions":
                self._json(404, {"error": "not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                request_body = json.loads(self.rfile.read(length) or b"{}")
                messages = request_body.get("messages") or []
                prompt = next(
                    (
                        str(item.get("content", ""))
                        for item in reversed(messages)
                        if item.get("role") == "user"
                    ),
                    "",
                )
                status, session = _post_json(
                    f"{upstream}/api/sessions", {}, timeout
                )
                if status not in (200, 201) or not session.get("session_id"):
                    raise RuntimeError("OpenCrust did not create a session")
                status, answer = _post_json(
                    f"{upstream}/api/sessions/{session['session_id']}/messages",
                    {"content": prompt},
                    timeout,
                )
                if status != 200:
                    raise RuntimeError(f"OpenCrust message status {status}")
                content = str(answer.get("content", ""))
                self._json(
                    200,
                    {
                        "id": f"opencrust-{session['session_id']}",
                        "object": "chat.completion",
                        "model": request_body.get("model", "bench-model"),
                        "choices": [
                            {
                                "index": 0,
                                "message": {"role": "assistant", "content": content},
                                "finish_reason": "stop",
                            }
                        ],
                    },
                )
            except (ValueError, KeyError, RuntimeError, HTTPError, URLError) as exc:
                self._json(502, {"error": type(exc).__name__})

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=13889)
    parser.add_argument("--upstream", default="http://127.0.0.1:13888")
    parser.add_argument("--timeout", type=float, default=130.0)
    parser.add_argument("--parent-pid", type=int)
    args = parser.parse_args()
    server = ThreadingHTTPServer(
        (args.host, args.port), make_handler(args.upstream, args.timeout)
    )
    if args.parent_pid is not None:
        def stop_with_parent() -> None:
            while os.getppid() == args.parent_pid:
                time.sleep(0.01)
            server.shutdown()

        threading.Thread(target=stop_with_parent, daemon=True).start()
    server.serve_forever(poll_interval=0.01)


if __name__ == "__main__":
    main()
