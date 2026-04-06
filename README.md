# AI Crypto Trading System — Roadmap
## Runtime Service

Current runtime entrypoints are thin wrappers around the shared bootstrap layer.
They build the dependency graph, start lifecycle-managed components, enter a
long-lived serving phase, and stop gracefully on `SIGINT` / `SIGTERM`.

Local run:

```bash
python scripts/run_local.py
python scripts/run_paper.py
python scripts/run_backtest.py
python scripts/run_live.py
```

Docker run:

```bash
docker build -t trading-app .
docker run --rm trading-app python scripts/run_local.py
```

The orchestrator still owns pipeline flow. Scripts and Docker only package and
start the service process.

## Phase 1 — Core & Domain Foundation

Базовая инфраструктура системы.

Реализовано:
- конфигурационная система (configs/)
- базовые утилиты (retry, logging, events)
- canonical domain models:
  - MarketState
  - Signal
  - AIDecision
  - Order
  - Position
  - Trade
  - Portfolio
- единые контракты между модулями

Цель:
- создать строгий фундамент системы
- зафиксировать единый язык (domain layer)

---

## Phase 2 — Ingestion Layer

Слой получения и нормализации данных.

Реализовано:
- WebSocket клиенты:
  - Bybit orderbook
  - Bybit trades
  - Bybit liquidations
- TradingView webhook ingestion
- screener (фильтрация активов)
- нормализация данных → MarketState

Цель:
- обеспечить realtime поток рыночных данных
- отделить raw data от логики

---

## Phase 3 — Feature Engineering Layer

Слой вычисления признаков.

Реализовано:
- индикаторы:
  - SMA
  - ATR
- volatility metrics
- accumulation detection
- orderflow:
  - delta
  - orderbook imbalance
  - tape reader
- интеграция всех features

Цель:
- построить reusable feature pipeline
- полностью отделить feature logic от ingestion

---

## Phase 4 — Strategy Engine

Детерминированный слой стратегий.

Реализовано:
- strong levels (D1 приоритет)
- trend detection (BTC anchor)
- scenario detection:
  - breakout
  - rebound
  - false breakout
  - accumulation
- entry validation
- RR validation (≥ 1:3)
- StrategyRouter (orchestration)

Цель:
- формализовать price action + smart money подход
- полностью детерминированная логика сигналов

---

## Phase 5 — AI Advisory Layer

LLM-агент (advisory, не управляющий).

Реализовано:
- AI agent (Sonnet / Opus-ready)
- context builder
- prompt builder
- model client
- parser (strict schema)
- ranking / filtering
- memory:
  - recent trades
  - recent decisions

Ключевая семантика:
- strategy → определяет направление
- AI → оценивает (APPROVE / ADJUST / REJECT)

Цель:
- добавить адаптивность без потери контроля

---

## Phase 6 — Risk System

Слой управления рисками (gatekeeper).

Реализовано:
- capital allocator:
  - position_notional = equity * 2%
  - max_loss = 10% от позиции
- position sizing
- leverage guard (≤ x10)
- breakeven logic (RR ≥ 2)
- trailing stop
- RiskManager (final validation layer)

Цель:
- обеспечить жесткий контроль риска
- исключить эмоциональные/ошибочные сделки

---

## Phase 7 — (Merged into Phase 6)

Фактически risk был реализован как отдельный полноценный слой в предыдущей фазе.

---

## Phase 8 — Execution Layer

Слой исполнения сделок.

Реализовано:
- execution engine abstraction
- execution modes:
  - backtest
  - paper
  - live (adapter-based)
- trade manager (lifecycle)
- position tracker
- execution result contract

Зафиксировано:
- execution НЕ пересчитывает risk
- execution НЕ принимает решения

Цель:
- отделить исполнение от логики
- подготовить систему к реальной торговле

---

## Phase 8.1 — Execution Refinement

Архитектурная стабилизация execution слоя.

Сделано:
- уточнен execution contract (ExecutionRequest vs Order)
- разделены backtest vs paper semantics
- зафиксированы ограничения:
  - нет reversal в одном fill
  - trade создается при полном закрытии
- документирован simplified fill model

Цель:
- убрать архитектурные неясности до storage/orchestrator

---

## Phase 9 — Storage + Artifacts (Next)

Планируется:
- persistence layer
- repositories
- artifacts structure:
  - trades
  - AI decisions
  - signals
  - snapshots
- run-based storage (artifacts/{run_id}/...)
- config snapshotting

Цель:
- обеспечить воспроизводимость
- подготовить данные для обучения

---

## Phase 10 — Orchestrator

Планируется:
- связывание всех слоев:
  - ingestion → features → strategy → AI → risk → execution
- event-driven orchestration
- lifecycle управления системой

Цель:
- превратить набор модулей в систему

---

## Phase 11 — Monitoring

Планируется:
- logging
- health checks
- metrics
- alerting

Цель:
- наблюдаемость системы
- production readiness

---

## Phase 12 — Telegram Notifications

Планируется:
- Telegram bot
- отправка:
  - сценария сделки
  - вход / SL / TP
  - reasoning
  - (опционально) скриншоты

Цель:
- человек в контуре принятия решений

---

## Phase 13 — Scripts + Docker

Планируется:
- CLI scripts
- Docker setup
- deployment configs
- environment isolation

Цель:
- production deployment
- reproducibility среды

---

## Итог

Система развивается по строгой архитектуре:
Ключевой принцип:
- каждый слой изолирован
- каждый слой имеет четкую ответственность
- никакой слой не нарушает границы другого
