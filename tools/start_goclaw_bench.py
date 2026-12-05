#!/usr/bin/env python3
"""Write isolated GoClaw benchmark config, start its adapter, and exec GoClaw."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path


def main() -> None:
    home = Path(os.environ["HOME"])
    root = os.environ["BENCH_LLM_BASE_URL"].rstrip("/")
    config_dir = home / ".goclaw"
    workspace = config_dir / "workspace-default"
    workspace.mkdir(parents=True, exist_ok=True)
    config_path = config_dir / "goclaw.json5"
    config_path.write_text(
        json.dumps(
            {
                "gateway": {"host": "127.0.0.1", "port": 18789},
                "providers": {"bench": {"kind": "openai-compatible", "base_url": root, "api_key": os.environ.get("BENCH_LLM_API_KEY", "bench-key")}},
                "agents": {"list": [{"id": "default", "name": "Assistant", "workspace": str(workspace), "model": "bench/auto", "sandbox": "none", "maxTurns": 2, "tools": {"allow": []}}]},
                "bindings": [{"agentId": "default", "match": {"channel": "cli"}}],
                "channels": {"cli": {"enabled": True, "interactive": False}},
                "heartbeat": {"enabled": False},
                "memory": {"enabled": False},
                "cortex": {"enabled": False},
                "security": {"execApprovals": {"level": "deny", "allowlist": []}, "dmPolicy": {"unknownSenders": "ignore"}, "groupPolicy": {"requireMention": True}},
            }
        )
    )
    config_path.chmod(0o600)
    adapter = Path(__file__).with_name("goclaw_adapter.py")
    adapter_python = "/home/ubuntu/bench-candidates/nanobot/venv/bin/python"
    subprocess.Popen([adapter_python, str(adapter), "--parent-pid", str(os.getpid())], env=os.environ)
    binary = "/home/ubuntu/bench-candidates/goclaw/bin/goclaw"
    os.execvpe(binary, [binary, "start", "--config", str(config_path)], os.environ)


if __name__ == "__main__":
    main()
