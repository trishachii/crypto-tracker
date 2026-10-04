# Real-Time Crypto Price Tracker

A streaming pipeline that polls live BTC, ETH, and SOL prices from the Binance
public REST API, publishes them to Apache Kafka, and raises alerts when a price
drops or spikes more than 5% within a sliding window.

This is a learning/portfolio project — alerts are informational only and are not
financial advice.

---

## Architecture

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

**Producer** — polls Binance every 5 s, publishes one `PriceEvent` JSON message
per symbol per poll.  In simulation mode, synthetic prices are generated instead
with a scripted crash and spike scenario.

**Consumer** — maintains a per-symbol sliding window of recent prices and fires
an alert whenever the price moves ≥ 5% from the window high (DROP) or low (SPIKE).

---

## Prerequisites

| Tool | Version | Notes |
|---|---|---|
| Python | 3.11+ | `python --version` |
| Docker Desktop | 4.x+ | Must be running |
| Git | any | Optional, for cloning |

No Binance API key is required.

---

## Setup — Windows (PowerShell)

> Time to first alert: **~5 minutes** for infrastructure + live run, **~2 minutes** for simulation demo.

### 1. Clone and enter the repo

```powershell
git clone <repo-url> crypto-tracker
cd crypto-tracker
```

### 2. Create and activate a virtual environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

> If you get an `execution policy` error, run:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure environment

```powershell
Copy-Item .env.example .env
# Edit .env if you want to change any defaults — the defaults work out of the box.
```

### 5. Start Kafka infrastructure

```powershell
docker compose up -d
```

Verify it is healthy:

```powershell
docker ps
# Both 'kafka' and 'kafka-ui' should show "healthy" or "Up"
```

Kafka UI is available at **http://localhost:8080**.

### 6. Create the Kafka topic

```powershell
powershell -ExecutionPolicy Bypass -File scripts\create_topic.ps1
```

Expected output: `Topic 'crypto-prices' is present and ready.`

---

## Running the Services — Windows (PowerShell)

Open **two PowerShell terminals** (both with `.venv\Scripts\Activate.ps1` run).

**Terminal 1 — Consumer:**

```powershell
python -m crypto_tracker.consumer
```

**Terminal 2 — Producer (live Binance):**

```powershell
python -m crypto_tracker.producer
```

You should see prices logged every 5 seconds.  Alerts appear in `alerts.log`
when a threshold is crossed.

Stop either service with **Ctrl+Break** (graceful) or **Ctrl+C**.

---

## Setup — macOS / Linux (zsh / bash)

### 1. Clone and enter the repo

```bash
git clone <repo-url> crypto-tracker
cd crypto-tracker
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> **Apple Silicon note:** `confluent-kafka` requires `librdkafka`.  If the pip
> install fails, install it first:
> ```bash
> brew install librdkafka
> pip install confluent-kafka==2.15.1
> ```

### 4. Configure environment

```bash
cp .env.example .env
# Edit .env if desired — defaults work out of the box.
```

### 5. Start Kafka infrastructure

```bash
docker compose up -d
```

### 6. Create the Kafka topic

```bash
chmod +x scripts/create_topic.sh
bash scripts/create_topic.sh
```

---

## Running the Services — macOS / Linux (zsh / bash)

**Terminal 1 — Consumer:**

```bash
python -m crypto_tracker.consumer
```

**Terminal 2 — Producer (live Binance):**

```bash
python -m crypto_tracker.producer
```

Stop with **Ctrl+C** (graceful shutdown on both platforms).

---

## Simulation Demo (~60 seconds)

The simulation demo creates a synthetic price stream with a scripted crash and
spike, confirms exactly one DROP and one SPIKE alert, and exits with code 0.

### Windows (PowerShell)

```powershell
# Create the simulation topic (idempotent)
powershell -ExecutionPolicy Bypass -File scripts\create_topic.ps1 -TopicName crypto-prices-sim

# Run the demo
python scripts\e2e_check.py
```

### macOS / Linux (bash)

```bash
bash scripts/create_topic.sh crypto-prices-sim
python scripts/e2e_check.py
```

Expected output (tail):

```
[PASS] Exactly 1 BTCUSDT DROP alert detected.
[PASS] Exactly 1 ETHUSDT SPIKE alert detected.
[PASS] No unexpected extra alerts.
>>> ALL E2E VERIFICATION CHECKS PASSED! <<<
```

See [`scripts/e2e_demo.md`](scripts/e2e_demo.md) for a detailed walkthrough
and explanation of why cooldown must be ≥ window.

---

## Running Tests

```powershell
# Windows
python -m pytest -v --cov=src/crypto_tracker

# macOS / Linux
python -m pytest -v --cov=src/crypto_tracker
```

Current status: **108 tests passing**, 78% total coverage (100% on core
`detector.py` and `simulator.py`).

---

## Configuration Reference

All settings are read from environment variables (or `.env`).  The defaults
work without any changes.

| Variable | Default | Used by | Description |
|---|---|---|---|
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9092` | both | Kafka broker address |
| `KAFKA_TOPIC` | `crypto-prices` | both | Topic name |
| `SYMBOLS` | `BTCUSDT,ETHUSDT,SOLUSDT` | producer | Comma-separated symbols |
| `POLL_INTERVAL_SECONDS` | `5` | producer | Seconds between Binance polls |
| `BINANCE_BASE_URL` | `https://api.binance.com` | producer | API base URL |
| `HTTP_TIMEOUT_SECONDS` | `5` | producer | HTTP request timeout |
| `SIMULATE` | `false` | producer | Enable simulation mode |
| `SIM_CRASH_AFTER_TICKS` | `20` | producer | Tick number to start scripted crash |
| `SIM_SPIKE_AFTER_TICKS` | `60` | producer | Tick number to start scripted spike |
| `CONSUMER_GROUP_ID` | `crypto-alert-detector` | consumer | Kafka consumer group |
| `WINDOW_SECONDS` | `300` | consumer | Sliding window size in seconds |
| `DROP_THRESHOLD_PCT` | `5.0` | consumer | % drop to trigger a DROP alert |
| `SPIKE_THRESHOLD_PCT` | `5.0` | consumer | % rise to trigger a SPIKE alert |
| `ALERT_COOLDOWN_SECONDS` | `300` | consumer | Min seconds between alerts per symbol/direction |
| `ALERT_LOG_PATH` | `alerts.log` | consumer | File to append alert emails to |
| `ALERT_EMAIL_TO` | `alerts@example.com` | consumer | Mock email recipient |
| `LOG_LEVEL` | `INFO` | both | Logging level (`DEBUG`, `INFO`, `WARNING`, …) |

> **Cooldown vs. window:** Set `ALERT_COOLDOWN_SECONDS >= WINDOW_SECONDS` to
> prevent duplicate alerts for the same price move.  When cooldown is shorter
> than the window, old high/low samples remain in the window after the cooldown
> expires and will re-trigger alerts.

---

## Troubleshooting

### Binance API returns errors or is blocked in your region

Some ISPs and regions block `api.binance.com`.  Try the alternative endpoint:

```
BINANCE_BASE_URL=https://data-api.binance.vision
```

Add this to your `.env` file.  The producer will automatically use it on the
next restart.

### Port 9092 or 8080 is already in use

Check what is using the port:

```powershell
# Windows
netstat -ano | findstr :9092
netstat -ano | findstr :8080
```

```bash
# macOS / Linux
lsof -i :9092
lsof -i :8080
```

Stop the conflicting process, or edit `docker-compose.yml` to use a different
host port (e.g. `"19092:9092"`) and update `KAFKA_BOOTSTRAP_SERVERS` in `.env`
accordingly.

### Docker is not running

Start Docker Desktop and wait for the whale icon to appear in the system tray
before running `docker compose up -d`.

### `confluent_kafka` import error

Make sure you activated the virtual environment:

```powershell
# Windows
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

Then verify the install:

```bash
python -c "import confluent_kafka; print(confluent_kafka.__version__)"
# Expected: 2.15.1
```

### Consumer shows no alerts after a long wait

- **Window not warm yet:** The detector needs at least two price samples before
  it can compute a move.  Wait one full window period (`WINDOW_SECONDS` seconds)
  after starting.
- **Threshold too high:** The default 5% threshold may not be crossed in normal
  markets.  Use simulation mode to test detection without waiting for a real move.
- **Wrong topic:** Make sure producer and consumer are configured with the same
  `KAFKA_TOPIC`.

---

## Moving to macOS

If you set up on Windows first and want to replicate on macOS, do the following:

1. **Copy the repo** (excluding `.venv`, `.env`, and `*.log` files).

2. **Recreate the virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
   > On Apple Silicon, if `confluent-kafka` fails to build from source:
   > ```bash
   > brew install librdkafka
   > pip install confluent-kafka==2.15.1
   > ```

3. **Recreate `.env`:**
   ```bash
   cp .env.example .env
   # Edit if needed
   ```

4. **Make scripts executable:**
   ```bash
   chmod +x scripts/create_topic.sh
   ```

5. **Start infrastructure and create topics:**
   ```bash
   docker compose up -d
   bash scripts/create_topic.sh              # crypto-prices
   bash scripts/create_topic.sh crypto-prices-sim
   ```

6. **Run the simulation demo:**
   ```bash
   python scripts/e2e_check.py
   ```

> **Still unverified on macOS (as of this writing):**
> - `create_topic.sh` on a real Mac (tested on Windows/Git Bash only)
> - `confluent-kafka` install on Apple Silicon (M1/M2/M3) — librdkafka fallback
>   documented above but not end-to-end tested
> - `e2e_check.py` subprocess timing on macOS (may need `E2E_RUN_SECONDS=70`)
> - README Mac steps — followed on Windows only

---

## Project Structure

```
crypto-tracker/
├── docker-compose.yml          # Kafka + Kafka UI infrastructure
├── .env.example                # Environment variable template
├── requirements.txt            # Pinned Python dependencies
├── pyproject.toml              # Package metadata (for python -m installs)
├── docs/
│   ├── prd.md                  # Product requirements
│   ├── architecture.md         # Technical design
│   └── prompts.md              # Build prompts (Antigravity)
├── scripts/
│   ├── create_topic.ps1        # Idempotent topic creation (PowerShell)
│   ├── create_topic.sh         # Idempotent topic creation (bash)
│   ├── e2e_check.py            # End-to-end simulation demo + verification
│   └── e2e_demo.md             # Demo walkthrough and troubleshooting
├── src/crypto_tracker/
│   ├── config.py               # Settings loaded from env
│   ├── schema.py               # PriceEvent dataclass + JSON serialisation
│   ├── logging_setup.py        # Structured logging configuration
│   ├── producer/
│   │   ├── __main__.py         # python -m crypto_tracker.producer
│   │   ├── binance_client.py   # Binance REST client with backoff
│   │   ├── publisher.py        # Kafka producer wrapper
│   │   └── simulator.py        # Synthetic price generator
│   └── consumer/
│       ├── __main__.py         # python -m crypto_tracker.consumer
│       ├── detector.py         # Pure sliding-window logic (no Kafka)
│       └── alerts.py           # Alert dataclass + mock email dispatcher
└── tests/                      # pytest test suite (108 tests)
```
