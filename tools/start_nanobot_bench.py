#!/usr/bin/env python3
"""Write isolated nanobot config and exec its OpenAI-compatible agent API."""

from __future__ import annotations

import json
import os
from pathlib import Path


def main() -> None:
    home = Path(os.environ["NANOBOT_HOME"])
    workspace = home / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    config_path = home / "config.json"
    config = {
        "providers": {
            "bench": {
                "apiKey": os.environ.get("BENCH_LLM_API_KEY", "bench-key"),
                "apiBase": os.environ["BENCH_LLM_BASE_URL"].rstrip("/"),
                "api": {"supportedApis": ["chat_completions"], "preferredApi": "chat_completions"},
            }
        },
        "modelPresets": {
            "bench": {
                "provider": "bench",
                "model": "auto",
                "maxTokens": 64,
                "contextWindowTokens": 131072,
            }
        },
        "agents": {"defaults": {"modelPreset": "bench"}},
        "tools": {"restrictToWorkspace": True},
        "api": {"host": "127.0.0.1", "port": 8900},
    }
    config_path.write_text(json.dumps(config))
    config_path.chmod(0o600)
    binary = "/home/ubuntu/bench-candidates/nanobot/venv/bin/nanobot"
    os.execvpe(
        binary,
        [binary, "--home", str(home), "serve", "--host", "127.0.0.1", "--port", "8900", "--config", str(config_path), "--workspace", str(workspace), "--verbose"],
        os.environ,
    )


if __name__ == "__main__":
    main()
