# Run Guide

## Quick Start

This repository contains a production-oriented AI crypto trading system with a
layered pipeline:

- strategy determines direction
- AI is advisory only
- risk is the final gate before execution
- execution is downstream only
- Telegram is notification-only

Current runtime modes:

- `local`: generic runtime entrypoint, uses the mode from `configs/config.yaml`
- `paper`: simulated execution, safer default for local runtime
- `backtest`: offline execution semantics
- `live`: live execution boundary, but requires a broker client to be wired in

The runtime is now long-running. When started successfully, the process is
expected to stay alive until interrupted with `Ctrl+C`, `SIGTERM`, or
`docker stop`.

## Prerequisites

Required:

- Python `>=3.11` from [pyproject.toml](/Users/sfakhrutdinov/vscode_repos/trading-app/pyproject.toml)
- `pip`

Recommended:

- `python -m venv .venv`
- Docker Desktop / Docker Engine
- Docker Compose v2 (`docker compose`)

## Repository Layout Used At Runtime

Current runtime files:

```text
configs/
  config.yaml
  telegram.yaml

scripts/
  run_local.py
  run_paper.py
  run_backtest.py
  run_live.py
```

Important note:

- The repository currently uses `configs/config.yaml` and `configs/telegram.yaml`.
- The broader architecture docs mention `default.yaml`, `local.yaml`, and
  `production.yaml` as a recommended future overlay pattern, but those files do
  not exist in the current implementation.

## Local Installation

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e .[dev]
```

Verify installation:

```bash
python -m pytest -q tests/smoke/test_scripts.py
```

## Configuration

### Main App Config

Mandatory file:

- [configs/config.yaml](/Users/sfakhrutdinov/vscode_repos/trading-app/configs/config.yaml)

This file controls:

- market settings
- strategy settings
- risk settings
- AI settings
- execution mode
- monitoring
- logging
- Bybit-related URLs and limits

Current default execution mode in the repository:

```yaml
execution:
  mode: paper
```

### Telegram Config

Separate file:

- [configs/telegram.yaml](/Users/sfakhrutdinov/vscode_repos/trading-app/configs/telegram.yaml)

Current expected structure:

```yaml
telegram:
  enabled: true
  bot_token: ""
  chat_id: ""
  notifications:
    signal_detected: true
    ai_decision: true
    trade_opened: true
    trade_closed: true
    health_summary: false
  include_chart: true
```

Important behavior:

- Telegram config is loaded separately from app config.
- The app can run without Telegram.
- If `enabled: true` but `bot_token` or `chat_id` is empty, the bootstrap layer
  disables the notification handler cleanly.
- Telegram is optional and does not block runtime startup.

### Environment Variable Overrides

The repository supports config overrides through environment variables.

Main app config:

- prefix: `APP__`
- example:

```bash
export APP__EXECUTION__MODE=backtest
export APP__LOGGING__LEVEL=DEBUG
```

Telegram config:

- prefix: `TELEGRAM__`
- because Telegram config is nested under `telegram:`, variables map directly to
  that nested object
- examples:

```bash
export TELEGRAM__BOT_TOKEN=123456:abc
export TELEGRAM__CHAT_ID=987654321
export TELEGRAM__INCLUDE_CHART=true
```

## Telegram Setup

Telegram notifications are optional.

### 1. Create a bot with BotFather

In Telegram:

1. open `@BotFather`
2. run `/newbot`
3. follow the prompts
4. copy the bot token

### 2. Get your `chat_id`

Common approach:

1. start a chat with your bot
2. send any message to the bot
3. call the Telegram Bot API with your token:

```bash
curl "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates"
```

4. find the numeric `chat.id` in the response

### 3. Put credentials into the repo config

Edit [configs/telegram.yaml](/Users/sfakhrutdinov/vscode_repos/trading-app/configs/telegram.yaml):

```yaml
telegram:
  enabled: true
  bot_token: "123456:abc-your-real-token"
  chat_id: "987654321"
  notifications:
    signal_detected: true
    ai_decision: true
    trade_opened: true
    trade_closed: true
    health_summary: false
  include_chart: true
```

You can also use environment variables instead of editing the file:

```bash
export TELEGRAM__BOT_TOKEN="123456:abc-your-real-token"
export TELEGRAM__CHAT_ID="987654321"
```

### 4. What happens if Telegram is missing?

- The app still runs.
- No Telegram notifications are sent.
- Trading/runtime behavior is unchanged.

## Local Run Commands

All commands below are run from the repository root with the virtualenv active.

### Generic local entrypoint

Uses the execution mode from `configs/config.yaml` unless you override it via
environment variable.

```bash
python scripts/run_local.py
```

With explicit config paths:

```bash
python scripts/run_local.py \
  --config configs/config.yaml \
  --telegram-config configs/telegram.yaml \
  --artifacts-dir artifacts \
  --run-id local-dev
```

### Paper mode

Safest runtime default for local service usage.

```bash
python scripts/run_paper.py
```

### Backtest mode

Uses backtest execution semantics.

```bash
python scripts/run_backtest.py
```

### Live mode

```bash
python scripts/run_live.py
```

Critical note about live mode:

- `run_live.py` only switches execution mode to `live`.
- The current bootstrap does **not** inject a broker client.
- As implemented today, live execution will reject orders with:
  `broker_client_not_configured`.
- Treat `run_live.py` as a runtime packaging path, not as a fully wired
  production exchange execution deployment.

## Long-Running / 24-7 Service Mode

### Local

Run any of the scripts above. The process should:

- log `runtime built`
- log `service starting`
- log `service running`
- remain alive until interrupted

Stop safely with:

```bash
Ctrl+C
```

Expected shutdown behavior:

- shutdown request is logged
- service transitions through stopping
- lifecycle-managed components stop cleanly
- process exits

### Docker

The container command is long-running by default:

```dockerfile
CMD ["python", "scripts/run_local.py"]
```

So a healthy container should stay alive until stopped.

Stop it with:

```bash
docker stop <container_name_or_id>
```

The runtime handles `SIGTERM`, so `docker stop` is expected to perform graceful
shutdown rather than abrupt exit.

## Docker

### Build

From the repository root:

```bash
docker build -t trading-app .
```

The active Dockerfile for root builds is:

- [Dockerfile](/Users/sfakhrutdinov/vscode_repos/trading-app/Dockerfile)

There is also:

- [docker/Dockerfile](/Users/sfakhrutdinov/vscode_repos/trading-app/docker/Dockerfile)

At the moment they contain the same content. The root `Dockerfile` is the one
used by the documented root build and by Compose.

### Run in Docker

Minimal:

```bash
docker run --rm -it trading-app
```

With mounted configs and artifacts:

```bash
docker run --rm -it \
  -v "$(pwd)/configs:/app/configs:ro" \
  -v "$(pwd)/artifacts:/app/artifacts" \
  trading-app
```

With environment override:

```bash
docker run --rm -it \
  -e APP__EXECUTION__MODE=paper \
  -v "$(pwd)/configs:/app/configs:ro" \
  -v "$(pwd)/artifacts:/app/artifacts" \
  trading-app
```

### Docker Compose

Current compose file:

- [docker/docker-compose.yml](/Users/sfakhrutdinov/vscode_repos/trading-app/docker/docker-compose.yml)

Run it from the repository root:

```bash
docker compose -f docker/docker-compose.yml up --build
```

Stop it:

```bash
docker compose -f docker/docker-compose.yml down
```

Current compose behavior:

- builds from repo root with `Dockerfile`
- mounts `configs/` read-only into `/app/configs`
- mounts `artifacts/` into `/app/artifacts`
- sets `APP__EXECUTION__MODE=paper`

## Verification / Smoke Checks

Use this checklist after startup:

1. The process does not exit immediately.
2. Logs show:
   - `runtime built`
   - `service starting`
   - `service running`
3. `artifacts/<run_id>/` is created when `--run-id` is provided.
4. The artifacts directory is writable.
5. `Ctrl+C` locally or `docker stop` in Docker produces a clean shutdown.
6. If Telegram is configured, a notification-capable runtime is built.
7. If Telegram credentials are missing, the app still runs.

Recommended smoke test already in the repo:

```bash
python -m pytest -q tests/smoke/test_scripts.py
```

## Troubleshooting

### Configuration file not found

Typical error:

- `Configuration file not found: ...`

Fix:

- run commands from repository root
- or pass explicit `--config` / `--telegram-config` paths

### Invalid YAML

Typical error:

- `Invalid YAML in ...`
- `Invalid configuration in ...`

Fix:

- validate indentation and keys in `configs/config.yaml` or
  `configs/telegram.yaml`

### Telegram does not send anything

Possible causes:

- `bot_token` is empty
- `chat_id` is empty
- `telegram.enabled` is false
- notification toggle for that event type is false

Important:

- the app will still run even if Telegram is effectively disabled

### Container exits immediately

Current expected behavior is long-running. If it exits immediately:

- inspect logs for `fatal runtime failure`
- check config file mount paths
- verify the container can read `/app/configs/config.yaml`

### Import or module errors

Use editable install locally:

```bash
pip install -e .[dev]
```

Run from repository root so `scripts/` and `app/` imports resolve as expected.

### Docker / Compose path confusion

Use these commands from the repository root:

```bash
docker build -t trading-app .
docker compose -f docker/docker-compose.yml up --build
```

Do not assume `docker/` is the build context; Compose already points the build
context at the repo root.

### Artifacts permission issues

If artifacts cannot be written:

- ensure `artifacts/` exists locally, or let Docker create it
- ensure the mounted directory is writable by the container runtime

## Safety Notes

- `paper` and `backtest` are safer defaults.
- `live` mode should not be used as if it were fully production-wired until a
  real broker client is integrated into bootstrap/runtime composition.
- Telegram is notification-only. It does not control execution, approvals, or
  risk behavior.
- Current runtime packaging is long-running, but the default runtime service is
  still a supervised idle service unless additional market-facing services are
  registered into the runtime. That means the process stays up correctly, but
  the current repo does not yet expose a fully wired 24/7 market ingestion loop
  through these entrypoints alone.
