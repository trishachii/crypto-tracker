# Architecture — Real-Time Crypto Price Tracker

Companion to `prd.md`. If the two ever conflict, update both and record the change in `memory.md`.

## 1. System Overview

```mermaid
flowchart LR
    B[Binance REST API] -->|HTTP poll every 5s| P[Producer]
    S[Simulator] -.->|SIMULATE=true| P
    P -->|key=symbol, JSON| K[(Kafka topic: crypto-prices<br/>3 partitions)]
    K --> C[Consumer: crypto-alert-detector]
    C --> D[Detector<br/>sliding window per symbol]
    D -->|threshold crossed| A[Alert dispatcher]
    A --> L[WARNING log]
    A --> E[Mock email<br/>console + alerts.log]
```

## 2. Tech Stack

| Concern | Choice |
|---|---|
| Language | Python 3.11+ |
| Kafka client | `confluent-kafka` |
| HTTP client | `requests` |
| Config | `python-dotenv` + a typed settings dataclass |
| Tests | `pytest` |
| Broker | Apache Kafka (official `apache/kafka` image) in KRaft mode, single node |
| Kafka UI | `provectuslabs/kafka-ui` |
| Orchestration | Docker Compose (infrastructure only; services run locally with `python -m`) |

## 3. Repository Layout

```
crypto-tracker/
├── docker-compose.yml
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
├── memory.md                      # agent working memory (see prompts.md)
├── docs/
│   ├── prd.md
│   ├── architecture.md
│   └── prompts.md
├── scripts/
│   └── create_topic.sh            # idempotent topic creation
├── src/crypto_tracker/
│   ├── __init__.py
│   ├── config.py                  # Settings loaded from env
│   ├── schema.py                  # PriceEvent dataclass, to_json / from_json + validation
│   ├── logging_setup.py
│   ├── producer/
│   │   ├── __init__.py
│   │   ├── __main__.py            # entrypoint: python -m crypto_tracker.producer
│   │   ├── binance_client.py      # fetch_prices(symbols) with timeout and backoff
│   │   ├── simulator.py           # synthetic price generator
│   │   └── publisher.py           # Kafka producer wrapper
│   └── consumer/
│       ├── __init__.py
│       ├── __main__.py            # entrypoint: python -m crypto_tracker.consumer
│       ├── detector.py            # pure logic, no Kafka imports
│       └── alerts.py              # Alert dataclass, log + mock email dispatcher
└── tests/
    ├── test_schema.py
    ├── test_detector.py
    ├── test_binance_client.py     # uses mocked HTTP responses
    └── test_simulator.py
```

## 4. Kafka Design

- **Topic:** `crypto-prices`
- **Partitions:** 3 (one per coin at v1 scale; keying handles distribution regardless)
- **Replication factor:** 1 (single local broker)
- **Message key:** the symbol string, e.g. `BTCUSDT`. This guarantees all updates for one coin land on the same partition, so they stay ordered.
- **Message value:** UTF-8 JSON (schema below)
- **Retention:** broker default is fine for v1
- **Listeners:** `localhost:9092` advertised so host-run Python scripts can connect

### Producer settings

`acks=all`, `enable.idempotence=true`, `linger.ms=50`, delivery callback logging failures, `poll(0)` after each produce, `flush()` on shutdown.

### Consumer settings

`group.id=crypto-alert-detector`, `enable.auto.commit=false`, `auto.offset.reset=latest`. Commit the offset after each message is fully processed (at-least-once delivery).

## 5. Message Schema (v1)

```json
{
  "schema_version": 1,
  "symbol": "BTCUSDT",
  "price": 67250.12,
  "currency": "USDT",
  "timestamp": "2026-10-04T12:30:05.123Z",
  "source": "binance"
}
```

| Field | Type | Notes |
|---|---|---|
| `schema_version` | int | Always `1` for now |
| `symbol` | string | Binance symbol, also the Kafka key |
| `price` | number | Parsed from Binance's string into a float |
| `currency` | string | Quote currency, `USDT` |
| `timestamp` | string | ISO 8601 UTC, stamped by the producer at fetch time |
| `source` | string | `binance` or `simulator` |

Validation (in `schema.py`): all fields present, `price > 0`, timestamp parseable. Invalid messages raise `ValueError`; the consumer catches, logs, and skips.

## 6. Component Design

### 6.1 Producer

**Binance call**

```
GET {BINANCE_BASE_URL}/api/v3/ticker/price?symbols=["BTCUSDT","ETHUSDT","SOLUSDT"]
→ [{"symbol":"BTCUSDT","price":"67250.12000000"}, ...]
```

**Loop**

1. Record `now = utcnow()`.
2. `fetch_prices(symbols)` (or simulator tick) with a 5-second HTTP timeout.
3. Build one `PriceEvent` per symbol using `now` as the timestamp.
4. Produce each event, then `poll(0)`.
5. Sleep until the next tick. Use a monotonic clock so the interval does not drift.

**Error handling**

- Timeout or connection error: log, back off 1s → 2s → 4s … capped at 60s, reset after a success.
- HTTP 429/418: wait for `Retry-After` seconds if present, otherwise use the backoff.
- Kafka delivery failure: logged in the delivery callback; the loop keeps running.
- SIGINT/SIGTERM: stop the loop, `flush(10)`, exit 0.

**Simulation mode**

A random walk with small noise per symbol (±0.1% per tick) plus a scripted scenario: after N ticks, one symbol drops ~6% over a few ticks, later another rises ~6%. Scenario timing is configurable so a demo finishes in about a minute. Messages use `source="simulator"`.

### 6.2 Detector (pure logic)

```python
class Detector:
    def __init__(self, window_seconds, drop_pct, spike_pct, cooldown_seconds): ...
    def process(self, event: PriceEvent) -> list[Alert]: ...
```

**State per symbol:** a `deque` of `(timestamp, price)`, `last_timestamp`, and `last_alert_at = {DROP: None, SPIKE: None}`.

**Algorithm for each event**

1. If `event.timestamp <= last_timestamp` for that symbol, ignore it (out-of-order or duplicate).
2. Append the sample, then evict samples older than `event.timestamp - window_seconds`.
3. `high = max(prices)`, `low = min(prices)`.
4. `drop_pct = (high - current) / high * 100`
5. `spike_pct = (current - low) / low * 100`
6. If `drop_pct >= drop_threshold` and the DROP cooldown has expired, emit a DROP alert and record `last_alert_at`.
7. If `spike_pct >= spike_threshold` and the SPIKE cooldown has expired, emit a SPIKE alert.

All time comparisons use message timestamps, not wall-clock time. This keeps the detector deterministic and easy to test.

**Complexity:** O(window size) per event, which is trivial at 5-second ticks (about 60 samples per 5 minutes).

### 6.3 Alerts

```python
@dataclass(frozen=True)
class Alert:
    symbol: str
    direction: Literal["DROP", "SPIKE"]
    change_pct: float
    window_high: float
    window_low: float
    current_price: float
    timestamp: datetime
    window_seconds: int
```

The dispatcher does two things per alert:

1. `logger.warning(...)` with all fields.
2. Builds a mock email (To, Subject, Body), prints it to the console, and appends it to `alerts.log`.

Example subject: `[ALERT] BTCUSDT DROP -5.8% in 5 min`.

The dispatcher sits behind a small interface (`send(alert)`), so a real SMTP sender can replace it later without touching the consumer.

### 6.4 Consumer loop

1. Subscribe to `crypto-prices`.
2. `poll(1.0)`. Handle `None`, partition-EOF, and errors.
3. Decode and validate with `PriceEvent.from_json`. On `ValueError`, log, commit, and skip.
4. `detector.process(event)`, then dispatch any alerts.
5. Commit the offset (synchronously, or batched every N messages).
6. On shutdown signal: close the consumer cleanly (final commit and group leave).

## 7. Configuration

All via environment variables, with defaults in `config.py` and examples in `.env.example`:

| Variable | Default | Used by |
|---|---|---|
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9092` | both |
| `KAFKA_TOPIC` | `crypto-prices` | both |
| `SYMBOLS` | `BTCUSDT,ETHUSDT,SOLUSDT` | producer |
| `POLL_INTERVAL_SECONDS` | `5` | producer |
| `BINANCE_BASE_URL` | `https://api.binance.com` | producer |
| `HTTP_TIMEOUT_SECONDS` | `5` | producer |
| `SIMULATE` | `false` | producer |
| `SIM_CRASH_AFTER_TICKS` | `20` | producer (sim) |
| `SIM_SPIKE_AFTER_TICKS` | `60` | producer (sim) |
| `CONSUMER_GROUP_ID` | `crypto-alert-detector` | consumer |
| `WINDOW_SECONDS` | `300` | consumer |
| `DROP_THRESHOLD_PCT` | `5.0` | consumer |
| `SPIKE_THRESHOLD_PCT` | `5.0` | consumer |
| `ALERT_COOLDOWN_SECONDS` | `300` | consumer |
| `ALERT_LOG_PATH` | `alerts.log` | consumer |
| `LOG_LEVEL` | `INFO` | both |

## 8. Docker Compose (infrastructure)

- **kafka:** `apache/kafka` image, KRaft mode with combined broker+controller roles, listener `PLAINTEXT://localhost:9092` advertised, replication factors for internal topics set to 1.
- **kafka-ui:** exposed on `localhost:8080`, pointed at the broker's internal listener.
- A healthcheck on the broker so `create_topic.sh` can wait until it is ready.

Note: Kafka UI runs inside the Compose network, so the broker needs a second listener advertised on the internal hostname (e.g. `kafka:29092`) in addition to the host-facing `localhost:9092`. The agent should configure both listeners explicitly.

## 9. Testing Strategy

| Layer | Approach |
|---|---|
| Detector | Table-driven unit tests with synthetic event sequences (no Kafka) |
| Schema | Valid, missing-field, negative-price, and bad-timestamp cases |
| Binance client | Mocked HTTP: success, timeout, 429 with `Retry-After`, malformed JSON |
| Simulator | Scenario produces the expected ~6% crash and spike |
| End to end | Manual script: start Kafka, producer with `SIMULATE=true`, consumer, and confirm exactly one DROP and one SPIKE alert |

## 10. Failure Modes

| Failure | Behavior |
|---|---|
| Binance unreachable | Producer logs and backs off; no messages published; consumer idles |
| Kafka broker down | Producer's delivery callbacks log errors and the client retries internally; consumer reconnects automatically |
| Malformed message | Consumer logs and skips |
| Consumer restart | Resumes from the committed offset; window re-warms (no alerts until enough history exists) |
| Duplicate delivery | Ignored by the detector's timestamp check |

## 11. Security and Hygiene

- No API keys are required. Do not add any.
- `.env` is gitignored, and `.env.example` is committed.
- Pin dependency versions in `requirements.txt`.
- Log files and virtualenvs are gitignored.
