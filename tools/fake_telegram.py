#!/usr/bin/env python3
"""Minimal loopback Telegram Bot API stub for benchmark startup."""

from __future__ import annotations

import argparse
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return

    def _send(self, result: object) -> None:
        payload = json.dumps({"ok": True, "result": result}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:
        self._handle()

    def do_POST(self) -> None:
        self._handle()

    def _handle(self) -> None:
        method = self.path.rsplit("/", 1)[-1].split("?", 1)[0].lower()
        if method == "getme":
            self._send({
                "id": 123456,
                "is_bot": True,
                "first_name": "Benchmark",
                "username": "benchmark_bot",
                "can_join_groups": False,
                "can_read_all_group_messages": False,
                "supports_inline_queries": False,
                "can_connect_to_business": False,
                "has_main_web_app": False,
            })
        elif method == "getwebhookinfo":
            self._send({"url": "", "has_custom_certificate": False, "pending_update_count": 0})
        elif method == "getupdates":
            time.sleep(0.5)
            self._send([])
        elif method == "sendmessage":
            self._send({"message_id": 1, "date": 0, "chat": {"id": 1, "type": "private"}, "text": "ok"})
        else:
            self._send(True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8099)
    parser.add_argument("--parent-pid", type=int)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    if args.parent_pid is not None:
        def stop_with_parent() -> None:
            while os.getppid() == args.parent_pid:
                time.sleep(0.01)
            server.shutdown()
        threading.Thread(target=stop_with_parent, daemon=True).start()
    server.serve_forever(poll_interval=0.01)


if __name__ == "__main__":
    main()
