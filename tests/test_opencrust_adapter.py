from __future__ import annotations

import json
import importlib.util
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen


def _load_tool(name: str):
    path = Path(__file__).parents[1] / "tools" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


make_handler = _load_tool("opencrust_adapter").make_handler
provider_root = _load_tool("start_opencrust_bench").provider_root


class FakeOpenCrust(BaseHTTPRequestHandler):
    messages: list[str] = []

    def log_message(self, format: str, *args: object) -> None:
        return

    def _send(self, status: int, body: dict) -> None:
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length) or b"{}")
        if self.path == "/api/sessions":
            self._send(201, {"session_id": "session-1"})
        elif self.path == "/api/sessions/session-1/messages":
            type(self).messages.append(body["content"])
            self._send(200, {"session_id": "session-1", "content": "OK"})
        else:
            self._send(404, {"error": "not found"})

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send(200, {"ok": True})
        else:
            self._send(404, {"error": "not found"})


def _serve(server: ThreadingHTTPServer) -> threading.Thread:
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return thread


def test_opencrust_adapter_translates_chat_completion() -> None:
    FakeOpenCrust.messages = []
    upstream = ThreadingHTTPServer(("127.0.0.1", 0), FakeOpenCrust)
    _serve(upstream)
    adapter = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_handler(f"http://127.0.0.1:{upstream.server_port}", 2.0),
    )
    _serve(adapter)
    try:
        request = Request(
            f"http://127.0.0.1:{adapter.server_port}/v1/chat/completions",
            method="POST",
            data=json.dumps(
                {
                    "model": "bench-model",
                    "messages": [{"role": "user", "content": "Reply OK"}],
                }
            ).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=3) as response:
            body = json.loads(response.read())
        assert response.status == 200
        assert body["choices"][0]["message"]["content"] == "OK"
        assert FakeOpenCrust.messages == ["Reply OK"]
    finally:
        adapter.shutdown()
        upstream.shutdown()


def test_provider_root_removes_openai_version_suffix() -> None:
    assert provider_root("http://127.0.0.1:9000/v1") == "http://127.0.0.1:9000"
    assert provider_root("https://example.test/api/") == "https://example.test/api"


def test_adapter_health_requires_upstream_health() -> None:
    upstream = ThreadingHTTPServer(("127.0.0.1", 0), FakeOpenCrust)
    _serve(upstream)
    adapter = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_handler(f"http://127.0.0.1:{upstream.server_port}", 2.0),
    )
    _serve(adapter)
    try:
        with urlopen(f"http://127.0.0.1:{adapter.server_port}/health") as response:
            body = json.loads(response.read())
        assert response.status == 200
        assert body == {"ok": True}
    finally:
        adapter.shutdown()
        upstream.shutdown()
