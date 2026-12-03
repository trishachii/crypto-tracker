# PRD — Real-Time Crypto Price Tracker

**Version:** 1.0  **Status:** Approved for build  **Build tool:** Google Antigravity

## 1. Overview

A streaming pipeline that tracks live cryptocurrency prices and alerts on sharp drops or spikes.

- A **Producer** polls the Binance public API every few seconds and publishes price updates to a Kafka topic named `crypto-prices`.
- A **Consumer** subscribes to `crypto-prices`, keeps a sliding window of recent prices per coin, and raises an alert when the price falls (or rises) by more than 5% inside that window.

This is a learning/portfolio project. Alerts are informational only and are not financial advice.

## 2. Goals

1. Demonstrate a clean, working Kafka producer → topic → consumer pipeline.
2. Detect a >5% drop within a short window reliably and without alert spam.
3. Be runnable on a laptop with one command for infrastructure and one command per service.
4. Be testable without waiting for a real market crash (simulation mode).

## 3. Non-Goals

- No trading, order placement, or portfolio logic.
- No web UI or dashboard (logs and mock email only).
- No multi-broker Kafka cluster, auth, or cloud deployment.
- No persistence of price history beyond Kafka's own retention.
- No real email sending (mock only).

## 4. Decisions (fixed for v1)

| Topic | Decision |
|---|---|
| Language | Python 3.11+ |
| Data source | Binance public REST API (no API key needed) |
| Coins | BTC, ETH, SOL, quoted in USDT (`BTCUSDT`, `ETHUSDT`, `SOLUSDT`) |
| Poll interval | 5 seconds (configurable) |
| Kafka topic | `crypto-prices`, 3 partitions, keyed by symbol |
| Alert window | 5 minutes (configurable) |
| Alert thresholds | Drop ≥ 5% and spike ≥ 5% (both configurable) |
| Alert delivery | Warning log line **and** mock email (printed + appended to `alerts.log`) |

## 5. Functional Requirements

### Producer

- **FR-P1** Fetch prices for all configured symbols in one request every `POLL_INTERVAL_SECONDS`.
- **FR-P2** Publish one message per symbol per poll to `crypto-prices`, keyed by symbol, using the schema in `architecture.md`.
- **FR-P3** Stamp each message with the UTC fetch time (the Binance price endpoint does not return a timestamp).
- **FR-P4** On HTTP errors or timeouts, log and retry with exponential backoff; never crash the process. Respect `Retry-After` on HTTP 429/418.
- **FR-P5** Flush pending messages and exit cleanly on SIGINT/SIGTERM.
- **FR-P6** Provide a **simulation mode** (`SIMULATE=true`) that publishes synthetic prices, including a scripted ~6% crash and a ~6% spike, so alerts can be demonstrated on demand.

### Consumer

- **FR-C1** Subscribe to `crypto-prices` as consumer group `crypto-alert-detector`.
- **FR-C2** Maintain a per-symbol sliding window of `(timestamp, price)` covering the last `WINDOW_SECONDS`, based on message timestamps.
- **FR-C3** On each message, compute drop % from the window high and spike % from the window low. If drop ≥ `DROP_THRESHOLD_PCT`, raise a DROP alert. If spike ≥ `SPIKE_THRESHOLD_PCT`, raise a SPIKE alert.
- **FR-C4** Apply a per-symbol, per-direction cooldown (`ALERT_COOLDOWN_SECONDS`) so one move produces one alert, not dozens.
- **FR-C5** Each alert logs a WARNING and produces a mock email containing: symbol, direction, percent change, window high/low, current price, and time.
- **FR-C6** Skip and log malformed messages without crashing; commit offsets only after a message is processed (at-least-once).
- **FR-C7** Shut down cleanly on SIGINT/SIGTERM.

### Infrastructure and tooling

- **FR-I1** `docker-compose.yml` starts a single Kafka broker (KRaft mode, no ZooKeeper) and Kafka UI.
- **FR-I2** A script creates the `crypto-prices` topic idempotently.
- **FR-I3** All settings come from environment variables via `.env` (with `.env.example` committed). No secrets or hardcoded config in code.

## 6. Non-Functional Requirements

- **Reliability:** Producer survives API outages and Kafka hiccups. Consumer survives bad messages.
- **Latency:** An alert fires within one poll interval of the threshold being crossed.
- **Observability:** Structured, leveled logs with symbol, price, and window stats on every alert.
- **Testability:** Detection logic is a pure, unit-tested module with no Kafka dependency.
- **Maintainability:** Small modules, type hints, docstrings on public functions, README with run instructions.

## 7. Success Criteria (Definition of Done)

1. `docker compose up -d` brings up Kafka and the topic exists.
2. Running the producer shows prices for BTC, ETH, SOL appearing in the `crypto-prices` topic (visible in Kafka UI).
3. Running the consumer in simulation mode produces exactly one DROP alert and one SPIKE alert per scripted event, with no duplicates inside the cooldown.
4. Unit tests for the detector pass, covering: no alert under threshold, alert at threshold, window eviction, cooldown, out-of-order messages, and per-symbol isolation.
5. Killing the producer's network (or API) does not crash it, and it recovers when the network returns.
6. README lets a new developer run everything in under 10 minutes.

## 8. Milestones

1. **M1** Scaffold, Docker Compose, topic creation
2. **M2** Config and message schema
3. **M3** Producer (live Binance)
4. **M4** Detector (pure logic + tests)
5. **M5** Consumer and alerts
6. **M6** Simulation mode and end-to-end verification
7. **M7** Hardening, README, final review

## 9. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Binance API blocked or rate-limited in some regions | Configurable `BINANCE_BASE_URL` (default `https://api.binance.com`, alternative `https://data-api.binance.vision`); backoff and `Retry-After` handling |
| Real crashes are rare, so alerts are hard to demo | Simulation mode (FR-P6) |
| Alert spam during volatile periods | Cooldown (FR-C4) |
| Consumer restart loses window state | Accepted for v1 (window warms up again); optional stretch: replay last `WINDOW_SECONDS` of the topic on startup |
| Out-of-order or duplicate messages | Detector ignores messages older than the newest seen for that symbol |

## 10. Stretch Goals (only after Definition of Done)

- Publish alerts to a second topic, `crypto-alerts`.
- Replay window on consumer startup.
- Swap the mock email for a local SMTP server (e.g. MailHog).
- Add more coins via config only, with no code changes.
