# memory.md

## Project
Real-Time Crypto Price Tracker (Python, Kafka, Binance). Docs in docs/.

## Current Status
- Milestone: M8 completed
- Last completed: M8 Real-time Trading Web Dashboard, Binance WebSocket stream, Multi-window & dynamic thresholds
- Next step: Additional user requests or deployment options
- Blockers: None

## Milestone Checklist
- [x] M1 Scaffold, Docker Compose, topic creation
- [x] M2 Config and message schema
- [x] M3 Producer (live Binance)
- [x] M4 Detector (pure logic + tests)
- [x] M5 Consumer and alerts
- [x] M6 Simulation mode and end-to-end verification
- [x] M7 Hardening, README, final review
- [x] M8 Web Dashboard (FastAPI + WebSockets), Binance WS stream, multi-window & audio alerts

## Decisions
- 2026-10-04 e2e_check.py asserts exactly 2 alerts (1 BTCUSDT DROP, 1 ETHUSDT SPIKE) by counting mock-email blocks; fails on any extras.
- 2026-10-04 e2e_check.py run settings configurable via E2E_* env vars for easier iteration.
- 2026-10-04 Shutdown signal on Windows: CTRL_BREAK_EVENT (triggers SIGBREAK); CTRL_C_EVENT is blocked when CREATE_NEW_PROCESS_GROUP is set. Both SIGINT and SIGBREAK are registered in signal handlers.
- 2026-10-04 Broker restart test confirmed: librdkafka handles reconnection transparently — producer and consumer both survived 20s broker outage without crashing.
- 2026-10-04 Bad URL hardening: black-hole IP (192.0.2.1) and unresolvable hostname both trigger exponential backoff (observed: 2s->4s->7s->17s), no crash.
- 2026-10-04 Malformed message test: 6 bad message types (empty, non-UTF-8, invalid JSON, missing fields, price=0, naive timestamp) all logged+skipped; valid message processed. Scratch topic deleted after test.
- 2026-10-04 Implemented synthetic price Simulator with bounded uniform noise (max +/-0.1%), deterministic seed, crash and spike scenarios, and fallback baselines.
- 2026-10-04 Implemented cross-platform e2e_check.py with isolated topic crypto-prices-sim, consumer group crypto-alert-demo, and automated verification.
- 2026-10-04 Implemented AlertDispatcher with UTF-8 file logging, mock email generation, and structured WARNING logs.
- 2026-10-04 Implemented pure handle_message function with manual offset commits and malformed message tolerance.
- 2026-10-04 Implemented pure Detector with 1e-9 float tolerance, strict <=window retention, signed Alert.change_pct, 100% test coverage.
- 2026-10-04 Pinned pytest-cov==7.1.0 and coverage==7.16.2.
- 2026-10-04 Implemented BinanceClient with requests.Session, User-Agent, compact JSON symbols param.
- 2026-10-04 Implemented calculate_backoff: exponential 1s doubling, cap 60s, jitter, Retry-After cap 300s.
- 2026-10-04 Implemented PricePublisher with confluent-kafka, BufferError retry, linger.ms=50, message.timeout.ms=30000.
- 2026-10-04 Producer loop uses threading.Event for immediate shutdown on SIGINT/SIGTERM/SIGBREAK.
- 2026-10-04 Implemented load_settings(environ) pure loader with cached get_settings().
- 2026-10-04 PriceEvent enforces UTC timestamps (Z suffix, ms precision), strict number types.
- 2026-10-04 Pinned confluent-kafka==2.15.1 for Windows Python 3.13 support.
- 2026-10-04 Scripts create_topic.ps1 and create_topic.sh both accept optional topic name argument (default crypto-prices), idempotent via --if-not-exists.
- 2026-10-04 ALERT_EMAIL_TO added to config and .env.example (default alerts@example.com).

## Environment Notes (Windows — Verified)
- OS: Windows 11 (AMD64)
- Shell: PowerShell / Git Bash (C:\Program Files\Git\bin\bash.exe)
- Python: 3.13.1 (venv at .venv, python at .venv\Scripts\python.exe)
- Docker: 29.8.1 (WSL2 backend)
- Pinned: confluent-kafka==2.15.1, requests==2.32.3, python-dotenv==1.0.1, pytest==8.3.3, pytest-cov==7.1.0, coverage==7.16.2
- Binance: https://api.binance.com reachable directly
- Kafka: localhost:9092 (host), kafka:29092 (container internal)
- Kafka UI: http://localhost:8080

## Environment Notes (macOS — Unverified)
- UNVERIFIED: create_topic.sh on a real Mac (tested only under Windows Git Bash)
- UNVERIFIED: confluent-kafka install on Apple Silicon (M1/M2/M3) — librdkafka fallback documented in README
- UNVERIFIED: e2e_check.py subprocess timing on macOS (may need E2E_RUN_SECONDS=70)
- UNVERIFIED: Full README Mac walkthrough (documented but not end-to-end tested)
- Expected approach: brew install librdkafka, pip install confluent-kafka==2.15.1, chmod +x scripts/create_topic.sh

## Commands (Windows)
- Start infra: docker compose up -d
- Stop infra: docker compose down
- Activate venv: .venv\Scripts\Activate.ps1
- Create live topic (PowerShell): powershell -ExecutionPolicy Bypass -File scripts\create_topic.ps1
- Create sim topic (PowerShell): powershell -ExecutionPolicy Bypass -File scripts\create_topic.ps1 -TopicName crypto-prices-sim
- Run producer (live): .venv\Scripts\python.exe -m crypto_tracker.producer
- Run producer (sim): SIMULATE=true .venv\Scripts\python.exe -m crypto_tracker.producer
- Run consumer: .venv\Scripts\python.exe -m crypto_tracker.consumer
- Run tests: .venv\Scripts\pytest -v --cov=src/crypto_tracker
- Run e2e demo: .venv\Scripts\python scripts\e2e_check.py
- Run broker hardening: .venv\Scripts\python scripts\hardening_broker.py
- Run bad-URL hardening: .venv\Scripts\python scripts\hardening_bad_url.py
- Run malformed hardening: .venv\Scripts\python scripts\hardening_malformed.py
- Run shutdown hardening: .venv\Scripts\python scripts\hardening_shutdown.py
- List Kafka topics: docker exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
- Get topic offsets: docker exec kafka /opt/kafka/bin/kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic crypto-prices

## Commands (macOS / Linux)
- Activate venv: source .venv/bin/activate
- Create topic: bash scripts/create_topic.sh [topic-name]
- Run producer: python -m crypto_tracker.producer
- Run consumer: python -m crypto_tracker.consumer
- Run tests: python -m pytest -v --cov=src/crypto_tracker
- Run e2e demo: python scripts/e2e_check.py

## Known Issues / Gotchas
- SIGBREAK vs SIGINT on Windows: Use Ctrl+Break for graceful shutdown from terminal (sends SIGBREAK); Ctrl+C in some terminals sends SIGINT — both are registered. In subprocesses, use os.kill(pid, signal.CTRL_BREAK_EVENT) with CREATE_NEW_PROCESS_GROUP flag.
- CTRL_C_EVENT is blocked when CREATE_NEW_PROCESS_GROUP is set — must use CTRL_BREAK_EVENT instead.
- Git Bash on Windows converts /opt/kafka/... paths unless MSYS_NO_PATHCONV=1 is set; handled in create_topic.sh.
- Kafka KRaft requires listener separation: host PLAINTEXT://:9092, container PLAINTEXT_INTERNAL://:29092, controller CONTROLLER://:9093.
- Robocopy exit code 1 = "some files skipped" (not an error when excluding .venv etc).
- cp1252 console on Windows cannot print Unicode chars like ≤; use ASCII equivalents (<=) in print statements.

## Log (newest first, one line each)
- 2026-10-04 Completed M7: README (both shells, mermaid, troubleshooting, macOS), 5 hardening tests all PASS, DoD all 6 criteria PASS, git init + initial commit (42 files), 108 unit tests, README dry-run 26.8s.
- 2026-10-04 Completed M6: Simulator, e2e_check.py with exact-count assertion, e2e_demo.md, Simulator->Detector integration test, isolated demo topic, 107 passing tests.
- 2026-10-04 Completed M5: Consumer service and AlertDispatcher, manual offset commits, 97 tests, live multi-minute verification.
- 2026-10-04 Completed M4: Alert dataclass and pure sliding-window Detector, 100% test coverage, 89 tests.
- 2026-10-04 Completed M3: Producer, live Binance client, exponential backoff, Kafka publisher, 78 tests.
- 2026-10-04 Completed M2: typed Settings, PriceEvent schema, UTC normalization, strict validation, 61 tests.
- 2026-10-04 Completed M1: Scaffold, Docker KRaft broker, Kafka UI, idempotent topic creation scripts, venv with confluent-kafka 2.15.1.
- 2026-10-04 Initialized repository memory, verified Python 3.13.1 environment.
