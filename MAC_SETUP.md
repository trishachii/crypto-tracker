# macOS Setup & Migration Guide
## Real-Time Cryptocurrency Price Tracking, Anomaly Detection & Streaming Analytics Pipeline

This guide provides step-by-step instructions to transfer, set up, and operate the complete project on any **MacBook (Apple Silicon M1/M2/M3/M4 or Intel x86_64)** running macOS 12 Monterey, macOS 13 Ventura, macOS 14 Sonoma, or macOS 15 Sequoia.

---

## ⚡ Quick Start (Transferring from Windows/PC to Mac)

Once you copy or clone this folder to your Mac (e.g. at `~/crypto-tracker`):

```bash
cd ~/crypto-tracker

# 1. Grant execute permissions to shell scripts
chmod +x *.sh scripts/*.sh

# 2. Run automated one-command setup
./setup.sh

# 3. Verify that all 113 automated tests pass
./test.sh

# 4. Launch the live system & web dashboard
./live.sh
```

---

## 📋 System Prerequisites on Mac

Before running the setup, ensure your Mac has:

### 1. Python 3.11+
Check if Python is installed:
```bash
python3 --version
```
If not installed, install it easily using [Homebrew](https://brew.sh/):
```bash
brew install python
```

### 2. Docker Desktop for Mac
- Download and install Docker Desktop: [https://www.docker.com/products/docker-desktop/](https://www.docker.com/products/docker-desktop/)
- Select the correct architecture:
  - **Mac with Apple Silicon** (M1, M2, M3, M4)
  - **Mac with Intel chip**
- After installing, open **Docker.app** from Applications and ensure the Docker whale icon in the menu bar shows *"Engine running"*.

*(Note: The `confluent-kafka` client downloads pre-compiled ARM64/x86_64 wheels automatically. If you ever need to compile it from source on Mac, you can run `brew install librdkafka`).*

---

## 🛠️ Step-by-Step Setup Guide

### Step 1: Copy/Transfer the Project to Your Mac
You can transfer the project via Git, AirDrop, or external drive:
- **Via Git Clone:**
  ```bash
  git clone <repo-url> crypto-tracker
  cd crypto-tracker
  ```
- **Via Zip / AirDrop:**
  Extract the folder into your home directory (e.g., `~/crypto-tracker`), open Terminal, and navigate into it:
  ```bash
  cd ~/crypto-tracker
  ```

> [!TIP]
> If you unzipped an archive downloaded from the web and macOS displays a security/quarantine notice, remove quarantine flags with:
> ```bash
> xattr -dr com.apple.quarantine .
> ```

### Step 2: Grant Execution Permissions
Make sure all shell scripts have executable permissions:
```bash
chmod +x *.sh scripts/*.sh
```

### Step 3: Run First-Time Setup (`./setup.sh` or `./macsetup.sh`)
Execute the automated setup script:
```bash
./setup.sh
```

**What the setup script does automatically:**
1. **Detects Python 3** from standard macOS paths (`/opt/homebrew/bin/python3`, `/usr/local/bin/python3`, or system `python3`).
2. **Creates an isolated virtual environment** at `.venv`.
3. **Upgrades `pip`** and installs all dependencies from `requirements.txt` (`confluent-kafka`, `fastapi`, `uvicorn`, `websockets`, `pytest`, `requests`, `pydantic`).
4. **Initializes `.env`** configuration from `.env.example`.
5. **Starts Docker Desktop** and provisions the Apache Kafka broker (KRaft mode) and Kafka UI.
6. **Idempotently creates Kafka topics** (`crypto-prices` and `crypto-prices-sim`) with 3 symbol partitions.

---

## 🧪 Verification & Demonstration

### Step 4: Run the Test Suite (`./test.sh`)
Execute all 113 unit, contract, and edge-case tests:
```bash
./test.sh
```
**Expected Output:**
```
============================= 113 passed in ~4.5s =============================
```
This confirms that:
- Kafka producers, Binance WebSocket client, and REST watchdog are operational.
- Anomaly detector rolling sliding-window math (1m, 5m, 15m) and cooldown logic pass 100%.
- FastAPI Web Gateway endpoints and WebSocket broadcasters function correctly.

### Step 5: Run the 60-Second Anomaly Simulation (`./demo.sh`)
To demonstrate anomaly detection without needing live exchange internet access:
```bash
./demo.sh
```
**What happens:**
1. Streams synthetic realistic market ticks.
2. Injects a simulated **BTC drop (-6.5%)** and **ETH spike (+6.9%)**.
3. Confirms that both anomalies are detected, logged, and written to `alerts-demo.log`.
4. Exits with exit code 0 (`DEMO PASSED!`).

---

## 🚀 Running Live Tracking & Web Dashboard

### Step 6: Launch Live Production Mode (`./live.sh`)
To stream real-time price trades from Binance and view them on the interactive web dashboard:
```bash
./live.sh
```

**What this launches:**
1. **Anomaly Detector Consumer:** Subscribes to `crypto-prices` topic, calculates rolling window extremes, and triggers alerts.
2. **FastAPI Web Gateway:** High-performance async gateway bridging Kafka to web browsers over persistent WebSockets.
3. **Binance WebSocket Ingestion Client:** Streams live trades directly from Binance for `BTCUSDT`, `ETHUSDT`, `SOLUSDT`, `BNBUSDT`, and `ADAUSDT` with automated REST watchdog fallback.
4. **Browser Launch:** Automatically opens your default macOS browser (Safari / Chrome) to `http://localhost:5000` (or `http://localhost:5001`).

---

## 🖥️ System URLs & Monitoring Dashboards

| Service | macOS URL | Purpose |
| :--- | :--- | :--- |
| **Trader Web Dashboard** | `http://localhost:5000` (or `5001`) | Live asset price flash cards, Chart.js multi-window curves, interactive threshold sliders, and Web Audio chimes |
| **Kafka Management UI** | `http://localhost:8085` | Topic inspector, partition offsets, consumer group lag, and live message browser |
| **System Health Check** | `http://localhost:5000/api/health` | JSON status indicator for FastAPI gateway and WebSocket manager |
| **Alert Log File** | `alerts.log` (in project root) | Formatted email alert notifications and audit log |

To stop all background services cleanly, simply press `Ctrl + C` in the terminal where `./live.sh` is running.

---

## 💡 macOS Specific Tips & Troubleshooting

### 1. macOS Monterey / Ventura / Sonoma Port 5000 Conflict (AirPlay Receiver)
- **Cause:** Starting with macOS 12 (Monterey), macOS binds `ControlCenter` to port 5000 for **AirPlay Receiver**.
- **Automatic Handling:** `live.sh` automatically detects if port 5000 is occupied by `ControlCenter` and switches to port `5001` with zero user configuration required.
- **Manual override:** You can explicitly choose any custom port in your terminal or `.env`:
  ```bash
  export WEB_PORT=5002
  ./live.sh
  ```
  Or turn off AirPlay Receiver in macOS: *System Settings -> General -> AirDrop & AirPlay -> Toggle off "AirPlay Receiver"*.

### 2. Docker Daemon Not Starting
- If `setup.sh` displays a warning that Docker is not running, ensure Docker Desktop is launched from `/Applications/Docker.app`.
- If the Docker CLI is not found, verify that Docker command line tools are installed:
  *Docker Desktop -> Settings -> Advanced -> Choose "System" for CLI tool symlinks*.

### 3. Stale Kafka Logs Recovery
- If Kafka fails to start due to prior unclean shutdown on macOS, `setup.sh` and `live.sh` automatically run recovery logic:
  ```bash
  docker compose down -v
  docker compose up -d
  ```

### 4. Background Process Cleanup
If you ever close the terminal without pressing `Ctrl+C` and processes remain in the background:
```bash
pkill -f "crypto_tracker"
```

---

## 📁 Project Directory Structure on macOS

```
crypto-tracker/
├── setup.sh                 # One-step Mac/Linux setup script
├── macsetup.sh              # Alias wrapper for setup.sh
├── test.sh                  # Runs all 113 automated unit tests
├── demo.sh                  # Runs 60-second anomaly simulation
├── live.sh                  # Launches live Binance stream + web UI
├── MAC_SETUP.md             # This macOS migration & operations guide
├── docker-compose.yml       # KRaft Kafka broker & Kafka UI
├── requirements.txt         # Python project dependencies
│
├── src/crypto_tracker/
│   ├── config.py            # Environment configuration & settings
│   ├── schema.py            # PriceEvent & AlertEvent contracts
│   ├── producer/
│   │   ├── binance_ws.py    # Binance WebSocket streaming client
│   │   ├── binance_client.py# REST API fallback client
│   │   └── publisher.py     # Kafka message publisher
│   ├── consumer/
│   │   ├── detector.py      # Sliding-window anomaly detection
│   │   └── alerts.py        # Multi-channel alert dispatcher
│   └── web/
│       ├── server.py        # FastAPI async WebSocket gateway
│       └── static/index.html# Dark-mode responsive trader dashboard
└── tests/                   # 113 automated unit & integration tests
```
