#!/usr/bin/env python3
"""Write isolated RustFox config, start adapter, and exec RustFox."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


def main() -> None:
    home = Path(os.environ["RUSTFOX_HOME"])
    home.mkdir(parents=True, exist_ok=True)
    base_url = os.environ["BENCH_LLM_BASE_URL"].rstrip("/")
    api_key = os.environ.get("BENCH_LLM_API_KEY", "bench-key")
    config = f'''default_provider = "bench"

[openrouter]
api_key = "{api_key}"
model = "auto"
base_url = "{base_url}"
max_tokens = 64
system_prompt = "You are a concise benchmark assistant."

[telegram]
bot_token = "123456:benchmark-placeholder-token"
allowed_user_ids = [1]
api_base_url = "http://127.0.0.1:8099"

[[provider]]
name = "bench"
type = "openai_compatible"
base_url = "{base_url}"
api_key = "{api_key}"
model = "auto"
max_tokens = 64

[sandbox]
mode = "trusted"
allowed_directory = "{home / 'workspace'}"

[general]
timezone = "UTC"

[agent]
max_iterations = 2
empty_response_retry_limit = 0
parse_retry_limit = 0
llm_request_timeout_secs = 120

[portal]
enabled = true
port = 8090
bind = "127.0.0.1"
user_name = "bench"
token = "bench-portal-token"
'''
    (home / "workspace").mkdir(parents=True, exist_ok=True)
    config_path = home / "config.toml"
    config_path.write_text(config)
    config_path.chmod(0o600)
    os.environ["RUSTFOX_CONFIG_PATH"] = str(config_path)
    adapter = Path(__file__).with_name("rustfox_adapter.py")
    helper_python = os.environ.get("BENCH_ADAPTER_PYTHON", "/home/ubuntu/bench/.venv/bin/python")
    subprocess.Popen([helper_python, str(Path(__file__).with_name("fake_telegram.py")), "--parent-pid", str(os.getpid())], env=os.environ)
    subprocess.Popen([helper_python, str(adapter), "--parent-pid", str(os.getpid())], env=os.environ)
    binary = "/home/ubuntu/bench-candidates/rustfox/bin/rustfox"
    os.execvpe(binary, [binary, "run"], os.environ)


if __name__ == "__main__":
    main()
