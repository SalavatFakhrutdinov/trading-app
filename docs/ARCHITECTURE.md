# Architecture

## 1. System Overview

This is a production-grade AI trading system with strict layer separation,
deterministic core decision logic, and optional downstream observability and
notification layers.

The runtime is event-driven in shape, but each major layer consumes structured
objects rather than leaking raw exchange payloads across boundaries.

The AI layer is advisory, not authoritative.

## 2. End-to-End Pipeline

Market → Strategy → AI → Risk → Execution → Artifacts

Expanded path:

Market Data
→ `MarketState`
→ Strategy
→ `Signal`
→ AI
→ `AIDecision`
→ Risk
→ `Order`
→ Execution
→ `Position` / `Trade`
→ Artifacts / Monitoring / Telegram

## 3. Roadmap (Phases 1–13)

- Phase 1 — Domain foundation
- Phase 2 — Ingestion
- Phase 3 — Features
- Phase 4 — Strategy
- Phase 5 — AI advisory
- Phase 6 — AI alignment
- Phase 7 — Risk
- Phase 8 — Execution
- Phase 9 — Storage
- Phase 10 — Orchestrator
- Phase 11 — Monitoring
- Phase 12 — Telegram
- Phase 13 — Runtime/Docker

## 4. AI Semantics

Strategy determines direction.

AI actions are advisory only:
- `APPROVE`
- `ADJUST`
- `REJECT`

AI cannot:
- create trades on its own
- flip or redefine trade direction
- bypass risk

Invalid or malformed AI output must degrade safely to `REJECT`.

## 5. Runtime Modes

- `backtest`
  - historical replay semantics
  - deterministic fill assumptions
  - offline simulation
- `paper`
  - live-like simulated execution
  - no real money or venue side effects
- `live`
  - adapter-based live execution boundary
  - still uses the same strategy → AI → risk → execution contract

## 6. Config Structure

Current repository files:

```text
configs/
  config.yaml
  telegram.yaml
```

Recommended deployment overlay layout:

```text
configs/
  default.yaml
  local.yaml
  production.yaml
```

Typical configuration domains:
- API keys and external credentials
- tradable symbols / market filters
- AI config
- risk config
- execution mode
- monitoring / notification toggles

Telegram configuration remains separate from main app config.

## 7. Execution Assumptions (v1)

- no reversal in a single execution event
- `Trade` objects are created only on full close
- simplified fill model
- no realistic partial fill simulation

These are explicit v1 execution assumptions, not hidden behavior.

## 8. Artifacts

Run-scoped artifacts live under:

```text
artifacts/
  <run_id>/
    signals.jsonl
    ai_decisions.jsonl
    risk.jsonl
    execution.jsonl
    trades.jsonl
    snapshots.jsonl
    config.yaml
```

Artifacts are for:
- debugging
- replay support
- evaluation
- training inputs

Artifacts are not the runtime source of truth.

## 9. Invariants

- AI never creates trades
- AI never bypasses risk
- invalid AI → `REJECT`
- `FLAT` → no trade

## 10. Architectural Boundaries

- ingestion → no features
- features → no strategy
- AI → advisory only
- risk → final authority
- execution → no logic ownership
- orchestrator → no decisions
- monitoring → passive
- telegram → downstream only

## Runtime Notes

Scripts are thin entrypoints.
Bootstrap wires dependencies.
Orchestrator owns flow.
Monitoring and Telegram are optional downstream consumers.
Docker packages the app; it does not redefine architecture.

Verification commands:

```bash
docker build -t trading-app .
docker run trading-app python scripts/run_local.py
```
