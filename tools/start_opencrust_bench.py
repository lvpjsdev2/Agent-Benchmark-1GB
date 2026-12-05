#!/usr/bin/env python3
"""Write isolated OpenCrust benchmark config and exec the candidate."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


def provider_root(value: str) -> str:
    root = value.rstrip("/")
    if root.endswith("/v1"):
        root = root[:-3]
    return root


def main() -> None:
    home = Path(os.environ["HOME"])
    base_url = provider_root(os.environ["BENCH_LLM_BASE_URL"])
    config_dir = home / ".opencrust"
    config_dir.mkdir(parents=True, exist_ok=True)
    config = {
        "gateway": {"host": "127.0.0.1", "port": 13888},
        "llm": {
            "bench": {
                "provider": "openai",
                "model": "auto",
                "base_url": base_url,
            }
        },
        "agent": {
            "default_provider": "openai",
            "max_tokens": 64,
            "max_context_tokens": 8192,
        },
        "memory": {"enabled": False},
        "guardrails": {
            "allowed_tools": [],
            "session_tool_call_budget": 0,
            "token_budget_session": 100000,
        },
    }
    config_path = config_dir / "config.yml"
    config_path.write_text(json.dumps(config))
    binary = "/home/ubuntu/bench-candidates/opencrust/bin/opencrust"
    adapter = str(Path(__file__).with_name("opencrust_adapter.py"))
    subprocess.Popen(
        [
            sys.executable,
            adapter,
            "--upstream",
            "http://127.0.0.1:13888",
            "--port",
            "13889",
            "--parent-pid",
            str(os.getpid()),
        ],
        env=os.environ,
    )
    os.execvpe(
        binary,
        [binary, "start", "--host", "127.0.0.1", "--port", "13888"],
        os.environ,
    )


if __name__ == "__main__":
    main()
