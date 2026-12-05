# Second-wave candidate inventory

Research date: 2026-11-01. Target host: Ubuntu 24.04 x86-64, 954 MiB RAM, about 507 MiB MemAvailable at pre-flight, 4 GiB swap. Local model inference and browser automation are excluded.

## Important harness finding

The current Scenario B and Scenario C implementations send requests directly from the harness to the configured mock/real LLM endpoint while the candidate merely runs alongside them. They do not exercise the candidate's request path. Therefore existing B/C success counts cannot be treated as candidate functional results. Second-wave functional runs must be held until requests are routed through each candidate's API/CLI seam. Scenario A remains valid for startup/idle measurement.

Primary evidence: `src/bench/runner.py`, `_run_single_repeat_scenario_b()` request loop and `_run_single_repeat_scenario_c()` request loop.

## Candidates

### OpenCrust v0.2.9 — first priority

- Source/tag: <https://github.com/opencrust-org/opencrust/releases/tag/v0.2.9>, commit `aaabae1c18e95a6306247f6dd7e58f087be0ec79`.
- Official native artifact: `opencrust-linux-x86_64` plus a separately published `.sha256` file.
- Release size: 27,906,352 bytes according to the GitHub release API.
- Start: `opencrust start --host 127.0.0.1 --port 13888`.
- Health: `GET /health` returns `ok`.
- Functional ingress: create a session with `POST /api/sessions`, then send `{"content":"..."}` to `POST /api/sessions/{id}/messages`.
- External OpenAI-compatible provider: `llm.<name>.provider: openai`, `base_url`, model and API key; implementation posts to `{base_url}/v1/chat/completions`.
- Sources: [`README.md` at v0.2.9](https://github.com/opencrust-org/opencrust/blob/v0.2.9/README.md), [`router.rs`](https://github.com/opencrust-org/opencrust/blob/v0.2.9/crates/opencrust-gateway/src/router.rs), [`api.rs`](https://github.com/opencrust-org/opencrust/blob/v0.2.9/crates/opencrust-gateway/src/api.rs), [`openai.rs`](https://github.com/opencrust-org/opencrust/blob/v0.2.9/crates/opencrust-agents/src/openai.rs).

### GoClaw v0.1.7

- Source/tag: <https://github.com/sausheong/goclaw/releases/tag/v0.1.7>, commit `a98f9684fd627d31f11b29d5cb1ebe1e6547ec80`.
- Official native artifact: `goclaw-v0.1.7-linux-amd64.zip`; no checksum asset was found in the release metadata.
- Health: `GET /health`.
- Functional ingress: WebSocket JSON-RPC at `/ws`, method `chat.send`, params `agentId`, `text`, optional `sessionKey`.
- External provider supports `openai-compatible` with a configurable `base_url`.
- Sources: [`websocket.go`](https://github.com/sausheong/goclaw/blob/v0.1.7/internal/gateway/websocket.go), [`server.go`](https://github.com/sausheong/goclaw/blob/v0.1.7/internal/gateway/server.go), release page above.

### RustFox v1.0.7

- Source/tag: <https://github.com/chinkan/RustFox/releases/tag/v1.0.7>, commit `45203c47d465aa521e95b098217d0aad2d4b4b7a`.
- Official Linux x86-64 tarball and `.deb` are published.
- Functional ingress: portal `POST /api/chat` with `{"text":"..."}`, response is SSE ending in a `done` event. The portal uses the same agent loop as Telegram.
- Health/readiness must be confirmed against the tagged release before descriptor creation.
- Sources: [`portal/chat.rs`](https://github.com/chinkan/RustFox/blob/v1.0.7/src/portal/chat.rs), release page above.

### aidaemon v0.12.9

- Source/tag: <https://github.com/davo20019/aidaemon/releases/tag/v0.12.9>, commit `65ddda038bbe1779e7aa1b86aa855cff2d6fef45`.
- Official `aidaemon-linux-x86_64.tar.gz` and checksum are published.
- The project has native Telegram/Slack/Discord channels and a headless daemon, but no stable loopback chat API was established from the tagged source in this pass. It requires a CLI/channel adapter before fair B–D execution.
- Source: release page and repository CLI/channel implementation.

### nanobot v0.4.0

- Source/tag: <https://github.com/HKUDS/nanobot/releases/tag/v0.4.0>, commit `8f7a7d17590de7ab187650381894dba2b9e060ab`.
- Official manylinux 2.17 x86-64 wheel and Linux x64 TUI archive are published with SHA256 sidecars.
- Headless gateway: `python -m nanobot gateway --foreground --config <path>`; `GET /health` reports readiness.
- OpenAI-compatible ingress exists as a separate HTTP service, but exact minimal invocation/config must be validated against the tag before benchmarking.
- Sources: release page, [`scripts/verify_installed_release.py`](https://github.com/HKUDS/nanobot/blob/v0.4.0/scripts/verify_installed_release.py), repository OpenAI API documentation.

## Execution decision

1. Begin with valid Scenario A for OpenCrust using its checksum-verified native release.
2. Repair the harness so B–D use an explicit candidate request adapter rather than calling the LLM endpoint directly.
3. Add candidates one at a time only after exact-response smoke tests prove that the request traverses the candidate.
4. Keep unsupported or unproven seams recorded as unavailable rather than substituting direct LLM calls.
