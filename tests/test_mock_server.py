from __future__ import annotations

import json
from urllib.request import Request, urlopen

from bench.mock.server import start_mock_server


def test_mock_server_honours_streaming_chat_request() -> None:
    server, port = start_mock_server(port=0, latency_ms=0)
    try:
        request = Request(
            f"http://127.0.0.1:{port}/v1/chat/completions",
            method="POST",
            data=json.dumps({"model": "mock", "messages": [], "stream": True}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=2) as response:
            body = response.read().decode()
        assert response.headers["Content-Type"] == "text/event-stream"
        assert '"content": "mock response"' in body
        assert '"finish_reason": "stop"' in body
        assert body.endswith("data: [DONE]\n\n")
    finally:
        server.stop()