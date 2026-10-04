# memory.md

## Project
Real-Time Crypto Price Tracker (Python, Kafka, Binance). Docs in docs/.

## Current Status
- Milestone: M6 completed
- Last completed: M6 Simulation mode and end-to-end verification
- Next step: Milestone M7 (Hardening, README, final review)
- Blockers: None

## Milestone Checklist
- [x] M1 Scaffold, Docker Compose, topic creation
- [x] M2 Config and message schema
- [x] M3 Producer (live Binance)
- [x] M4 Detector (pure logic + tests)
- [x] M5 Consumer and alerts
- [x] M6 Simulation mode and end-to-end verification
- [ ] M7 Hardening, README, final review

## Decisions
- 2026-10-04 Implemented synthetic price `Simulator` with bounded uniform noise (max +/-0.1%), deterministic seed support, scripted anomaly crash (~-6.5% over 3 ticks) and spike (~+6.7% over 3 ticks) scenarios, and position-based symbol targeting with fallback baselines.
- 2026-10-04 Implemented cross-platform `scripts/e2e_check.py` with isolated Kafka topic `crypto-prices-sim`, fresh consumer group `crypto-alert-demo`, subprocess management, and automated verification of DROP and SPIKE alerts.
- 2026-10-04 Implemented `AlertDispatcher` implementing `AlertSender` protocol with UTF-8 file logging, formatted mock email generation, and structured WARNING logs.
- 2026-10-04 Implemented pure `handle_message` per-message processing function with manual synchronous offset commits after processing (at-least-once delivery) and error tolerance for malformed messages.
- 2026-10-04 Implemented pure `Detector` with zero Kafka imports, 1e-9 floating-point tolerance on threshold comparisons, strict `<= window_seconds` sample retention, signed `Alert.change_pct`, and 100% unit test coverage.
- 2026-10-04 Pinned `pytest-cov==7.1.0` and `coverage==7.16.2` in `requirements.txt` for test coverage reporting.
- 2026-10-04 Implemented `BinanceClient` with requests.Session, User-Agent header, compact JSON symbols param, and typed exception hierarchy.
- 2026-10-04 Implemented pure `calculate_backoff` supporting exponential backoff with jitter and Retry-After header support (capped at 300s).
- 2026-10-04 Implemented `PricePublisher` with confluent-kafka Producer, BufferError retry logic, `linger.ms=50`, `message.timeout.ms=30000`, and shutdown flush.
- 2026-10-04 Implemented producer loop with `threading.Event` immediate shutdown on SIGINT/SIGTERM/SIGBREAK and monotonic clock drift compensation.
- 2026-10-04 Implemented pure `load_settings(environ)` separating .env file loading from settings parsing for isolated testing, with cached `get_settings()`.
- 2026-10-04 Implemented `PriceEvent` in `schema.py` enforcing strict number types, timezone-aware UTC timestamps with `Z` suffix and millisecond precision in `to_json()`, and full validation in `from_json()`.
- 2026-10-04 Pinned Docker images: `apache/kafka:3.9.0` (KRaft single node) and `provectuslabs/kafka-ui:v0.7.2`.
- 2026-10-04 Pinned `confluent-kafka==2.15.1` for Windows Python 3.13 support; installed into `.venv`.
- 2026-10-04 Created both `scripts/create_topic.ps1` and `scripts/create_topic.sh` using `docker exec` and full path `/opt/kafka/bin/kafka-topics.sh` with idempotent `--if-not-exists`.
- 2026-10-04 Added `export MSYS_NO_PATHCONV=1` in `scripts/create_topic.sh` for Git Bash path safety on Windows.

## Environment Notes (Windows)
- OS: Windows 11 (AMD64)
- Shell: PowerShell / Git Bash (`C:\Program Files\Git\bin\bash.exe`)
- Python: Python 3.13.1 (Virtualenv in `.venv`, python at `.venv\Scripts\python.exe`)
- Docker: Docker version 29.8.1 (WSL2 backend)
- Pinned Dependencies: `confluent-kafka==2.15.1`, `requests==2.32.3`, `python-dotenv==1.0.1`, `pytest==8.3.3`, `pytest-cov==7.1.0`, `coverage==7.16.2`
- Binance Endpoint: `https://api.binance.com` is reachable and working directly.
- Kafka Broker Listener: `localhost:9092` (host), `kafka:29092` (container internal)
- Kafka UI: `http://localhost:8080` (connected to `kafka:29092`)

## Commands
- Start infra: `docker compose up -d`
- Stop infra: `docker compose down`
- Create topic (PowerShell): `powershell -ExecutionPolicy Bypass -File scripts/create_topic.ps1`
- Create topic (Bash): `bash scripts/create_topic.sh`
- Describe topic: `docker exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic crypto-prices`
- Run producer (PowerShell): `.venv\Scripts\python.exe -m crypto_tracker.producer`
- Run producer (Bash/zsh): `python -m crypto_tracker.producer` (with `.venv` activated)
- Run consumer (PowerShell): `.venv\Scripts\python.exe -m crypto_tracker.consumer`
- Run consumer (Bash/zsh): `python -m crypto_tracker.consumer` (with `.venv` activated)
- Run tests with coverage: `.venv\Scripts\python.exe -m pytest -v --cov=crypto_tracker --cov-report=term-missing`

## Known Issues / Gotchas
- Git Bash on Windows converts container paths like `/opt/kafka/...` unless `MSYS_NO_PATHCONV=1` is set; handled inside `scripts/create_topic.sh`.
- Kafka KRaft image requires full listener separation: host `PLAINTEXT://:9092` (`localhost:9092`), container `PLAINTEXT_INTERNAL://:29092` (`kafka:29092`), controller `CONTROLLER://:9093`.

## Log (newest first, one line each)
- 2026-10-04 Completed M6: Implemented Simulator with scripted crash/spike anomalies, isolated demo topic e2e_check.py, verified end-to-end alert pipeline with 107 passing tests and 100% core simulator test coverage.
- 2026-10-04 Completed M5: Consumer service and AlertDispatcher implemented with manual offset commits, 97 passing unit tests, and live multi-minute verification with consumer group re-join.
- 2026-10-04 Completed M4: Implemented Alert dataclass and pure sliding-window Detector logic (100% test coverage, 89 passed tests).
- 2026-10-04 Completed M3: Producer implemented with live Binance client, exponential backoff with jitter, Kafka publisher, 30s live verification with partition persistence, and 78 passing unit tests.
- 2026-10-04 Completed M2: Implemented typed Settings, load_settings/get_settings, logging_setup, PriceEvent schema with UTC normalization and strict validation, and 61 passing unit tests.
- 2026-10-04 Completed M1: Scaffolding, Docker KRaft broker, Kafka UI, idempotent topic creation scripts (.ps1 and .sh), and venv setup with confluent-kafka 2.15.1 verified.
- 2026-10-04 Initialized repository memory and verified Python 3.13.1 environment.
