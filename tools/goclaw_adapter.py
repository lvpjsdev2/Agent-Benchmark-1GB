#!/usr/bin/env python3
"""Expose an OpenAI-compatible HTTP seam for GoClaw's JSON-RPC WebSocket."""

from __future__ import annotations

import argparse
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def _chat(ws_url: str, prompt: str, timeout: float) -> str:
    from websockets.sync.client import connect

    text: list[str] = []
    with connect(ws_url, open_timeout=timeout, close_timeout=2) as websocket:
        websocket.send(
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "method": "chat.send",
                    "params": {"agentId": "default", "text": prompt},
                    "id": 1,
                }
            )
        )
        while True:
            message = json.loads(websocket.recv(timeout=timeout))
            if message.get("error"):
                raise RuntimeError(str(message["error"].get("message", "GoClaw error")))
            result = message.get("result") or {}
            event_type = result.get("type")
            if event_type == "text_delta":
                text.append(str(result.get("text", "")))
            elif event_type == "done":
                return "".join(text)
            elif event_type in {"error", "aborted"}:
                raise RuntimeError(str(result.get("message", event_type)))


def make_handler(upstream: str, timeout: float) -> type[BaseHTTPRequestHandler]:
    http_root = upstream.replace("ws://", "http://").replace("wss://", "https://").rsplit("/ws", 1)[0]

    class Handler(BaseHTTPRequestHandler):
        server_version = "GoClawBenchAdapter/1"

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
                with urlopen(f"{http_root}/health", timeout=1.0) as response:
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
                content = _chat(upstream, prompt, timeout)
                self._json(
                    200,
                    {
                        "id": "goclaw-bench",
                        "object": "chat.completion",
                        "model": request_body.get("model", "bench-model"),
                        "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
                    },
                )
            except Exception as exc:
                self._json(502, {"error": type(exc).__name__})

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18790)
    parser.add_argument("--upstream", default="ws://127.0.0.1:18789/ws")
    parser.add_argument("--timeout", type=float, default=130.0)
    parser.add_argument("--parent-pid", type=int)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), make_handler(args.upstream, args.timeout))
    if args.parent_pid is not None:
        def stop_with_parent() -> None:
            while os.getppid() == args.parent_pid:
                time.sleep(0.01)
            server.shutdown()
        threading.Thread(target=stop_with_parent, daemon=True).start()
    server.serve_forever(poll_interval=0.01)


if __name__ == "__main__":
    main()
