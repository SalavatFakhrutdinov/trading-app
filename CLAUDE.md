# PROJECT: AI CRYPTO TRADING SYSTEM

## Overview

This repository contains a production-grade, modular crypto trading system with
strict layer boundaries and deterministic core decision flow.

Canonical pipeline:

Market Data
→ MarketState
→ Strategy → Signal
→ AI → AIDecision
→ Risk
→ Execution
→ Position / Trade
→ Artifacts

## Core Invariants

- strategy determines direction
- AI is advisory only
- AI actions are only:
  - APPROVE
  - ADJUST
  - REJECT
- AI cannot create trades
- AI cannot flip direction
- invalid AI output must resolve to REJECT
- FLAT signal means no trade
- AI cannot bypass risk
- risk is the final authority before execution

## AI Contract

Canonical AI payload:

```json
{
  "action": "APPROVE | ADJUST | REJECT",
  "confidence": 0.0-1.0,
  "adjusted_entry": "float | null",
  "adjusted_sl": "float | null",
  "adjusted_tp": "float | null",
  "reasoning": "string",
  "setup_score": "float | null",
  "reject_reason": "string | null"
}
```

Parser rules:
- strict schema validation
- accepted canonical actions:
  - APPROVE
  - ADJUST
  - REJECT
- legacy compatibility only:
  - BUY → APPROVE when aligned with strategy direction
  - SELL → APPROVE when aligned with strategy direction
  - HOLD → REJECT
- any malformed/invalid output must downgrade safely to REJECT

## Runtime Modes

- backtest: deterministic historical replay execution assumptions
- paper: live-like simulated execution without real money
- live: adapter-based live execution boundary

## Execution v1 Assumptions

- no reversal in a single execution event
- closed Trade objects are created only on full close
- simplified fill model
- no realistic partial fill simulation

## Architectural Boundaries

- ingestion: collects and normalizes raw data only
- features: computes reusable analytics only
- strategy: deterministic setup logic only
- AI: advisory evaluation only
- risk: final approval gate
- execution: state transitions and fills only
- storage/artifacts: passive persistence and logging only
- orchestrator: flow coordination only
- monitoring: passive observability only
- telegram: downstream notifications only

## Artifacts

Artifacts are run-scoped outputs for debugging, replay support, and evaluation.
They are not the runtime source of truth.

## Documentation

The authoritative architecture overview lives in `docs/ARCHITECTURE.md`.
- timeouts required
- failures must not crash system
- safe fallback mandatory

---

## 18. Logging

- log errors only
- minimal logs in production
- rotation required

---

## 19. Config

All connections must be configurable:

configs/
- default.yaml
- local.yaml
- production.yaml

### Includes
- API keys
- symbols
- AI config
- risk config

---

## 20. Invariants

- AI never creates trades
- AI never changes direction
- AI never bypasses risk
- invalid AI → REJECT
- FLAT → no trade

---

## 21. Code Standards

- Python
- async where needed
- type-safe
- modular
- no hidden dependencies
- no hardcoding

---

## 22. Future Extensions

- multi-agent AI
- ensemble strategies
- reinforcement learning (RL)
- adaptive prompts
