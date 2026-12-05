#!/usr/bin/env python3
"""Expose an OpenAI-compatible seam for RustFox portal SSE chat."""

from __future__ import annotations

import argparse
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def _chat(upstream: str, token: str, prompt: str, timeout: float) -> str:
    request = Request(
        f"{upstream}/api/chat",
        method="POST",
        data=json.dumps({"text": prompt}).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
    )
    with urlopen(request, timeout=timeout) as response:
        event = ""
        data: list[str] = []
        for raw in response:
            line = raw.decode().rstrip("\r\n")
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:"):
                data.append(line[5:].strip())
            elif not line:
                if event == "done" and data:
                    return str(json.loads("\n".join(data)).get("content", ""))
                if event == "error":
                    raise RuntimeError("RustFox chat error")
                event, data = "", []
    raise RuntimeError("RustFox stream ended without done")


def make_handler(upstream: str, token: str, timeout: float) -> type[BaseHTTPRequestHandler]:
    upstream = upstream.rstrip("/")

    class Handler(BaseHTTPRequestHandler):
        server_version = "RustFoxBenchAdapter/1"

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
            if self.path != "/health":
                self._json(404, {"error": "not found"})
                return
            try:
                with urlopen(f"{upstream}/api/health", timeout=1.0) as response:
                    healthy = response.status == 200
                self._json(200 if healthy else 503, {"ok": healthy})
            except (HTTPError, URLError, TimeoutError):
                self._json(503, {"ok": False})

        def do_POST(self) -> None:
            if self.path != "/v1/chat/completions":
                self._json(404, {"error": "not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                request_body = json.loads(self.rfile.read(length) or b"{}")
                messages = request_body.get("messages") or []
                prompt = next((str(item.get("content", "")) for item in reversed(messages) if item.get("role") == "user"), "")
                content = _chat(upstream, token, prompt, timeout)
                self._json(200, {"id": "rustfox-bench", "object": "chat.completion", "model": request_body.get("model", "bench-model"), "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}]})
            except Exception as exc:
                self._json(502, {"error": type(exc).__name__})

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8091)
    parser.add_argument("--upstream", default="http://127.0.0.1:8090")
    parser.add_argument("--token", default="bench-portal-token")
    parser.add_argument("--timeout", type=float, default=130.0)
    parser.add_argument("--parent-pid", type=int)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), make_handler(args.upstream, args.token, args.timeout))
    if args.parent_pid is not None:
        def stop_with_parent() -> None:
            while os.getppid() == args.parent_pid:
                time.sleep(0.01)
            server.shutdown()
        threading.Thread(target=stop_with_parent, daemon=True).start()
    server.serve_forever(poll_interval=0.01)


if __name__ == "__main__":
    main()
