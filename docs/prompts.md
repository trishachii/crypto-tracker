# prompts.md — Antigravity Build Prompts

Paste these into Antigravity **one at a time, in order**. Review the plan the agent proposes before approving it. Do not move to the next prompt until the current one's acceptance checks pass.

Before starting: create an empty folder `crypto-tracker/`, put `prd.md`, `architecture.md`, and this file into `crypto-tracker/docs/`, and open that folder as your Antigravity workspace. You need Docker Desktop and Python 3.11+ installed.

> Tip: put **Prompt 0** into Antigravity's project rules (or workflow) file as well, so every new agent session inherits it automatically.

---

## Prompt 0 — Ground Rules and Memory Protocol (run first, and keep as a standing rule)

```
You are building the "Real-Time Crypto Price Tracker" project.

SOURCES OF TRUTH
- docs/prd.md       -> what to build and the definition of done
- docs/architecture.md -> how to build it (stack, layout, schema, algorithms, config)
- docs/prompts.md   -> the ordered build prompts (this file)
Read all three fully before doing anything. If they conflict, stop and ask me.
Do not invent requirements, add dependencies, or change the architecture without
telling me first and recording the decision in memory.md.

MEMORY PROTOCOL (mandatory)
Maintain a file at the repo root named memory.md. It is your working memory across
sessions and agents. 
1. At the START of every session or task: read memory.md first. If it does not exist,
   create it using the template below.
2. During work: update memory.md whenever you finish a step, make a decision,
   hit a problem, or learn something about the environment.
3. At the END of every task: update memory.md BEFORE reporting back to me, then
   tell me what you changed in it.
4. Keep it concise and current. Rewrite stale entries instead of piling up history;
   move finished detail into a short dated line in the Log. Target under 200 lines.
5. Never store secrets, tokens, or personal data in it.

memory.md TEMPLATE
---
# memory.md

## Project
Real-Time Crypto Price Tracker (Python, Kafka, Binance). Docs in docs/.

## Current Status
- Milestone: <M1..M7>
- Last completed: <what>
- Next step: <what>
- Blockers: <none | description>

## Milestone Checklist
- [ ] M1 Scaffold, Docker Compose, topic creation
- [ ] M2 Config and message schema
- [ ] M3 Producer (live Binance)
- [ ] M4 Detector (pure logic + tests)
- [ ] M5 Consumer and alerts
- [ ] M6 Simulation mode and end-to-end verification
- [ ] M7 Hardening, README, final review

## Decisions
- <date> <decision> -- <reason>

## Environment Notes
- OS / Python version / Docker version / ports in use / commands that work

## Commands
- Start infra: <cmd>
- Run producer: <cmd>
- Run consumer: <cmd>
- Run tests: <cmd>

## Known Issues / Gotchas
- <issue> -- <workaround>

## Log (newest first, one line each)
- <date> <what happened>
---

CODING STANDARDS
- Python 3.11+, type hints, docstrings on public functions, small modules.
- Follow the repo layout in docs/architecture.md exactly.
- All config via environment variables (see architecture.md section 7). No hardcoded
  settings, no secrets.
- Use the standard logging module; no stray print() except for the mock email output.
- Write tests alongside code. Run them and show me the results.
- After each task: summarize what you did, list files changed, show how you verified
  it, and update memory.md.

WORKFLOW
- For each prompt I give you: first produce a short plan and task list, wait for my
  approval, then implement, verify, and report.
- Do exactly the scope of the current prompt. Do not start later milestones early.

Confirm you understand by creating memory.md from the template (Milestone: M1 not
started) and summarizing the project in 5 lines.
```

**Acceptance:** `memory.md` exists at the repo root with the template filled in.

---

## Prompt 1 — M1: Scaffold, Docker Compose, Topic Creation

```
Read memory.md, docs/prd.md, and docs/architecture.md. Then do Milestone M1 only.

Tasks:
1. Create the full folder structure from architecture.md section 3 (empty modules with
   docstrings are fine for now), plus .gitignore (Python, .env, logs, venv), 
   requirements.txt (pinned: confluent-kafka, requests, python-dotenv, pytest),
   and .env.example containing every variable from architecture.md section 7.
2. Create a Python virtual environment instructions block (do not commit the venv) and
   install the requirements.
3. Write docker-compose.yml with:
   - a single Apache Kafka broker in KRaft mode (no ZooKeeper), with two listeners:
     one advertised as localhost:9092 for host scripts and one internal (e.g. kafka:29092)
     for other containers
   - Kafka UI on http://localhost:8080 connected to the internal listener
   - a healthcheck on the broker
4. Write scripts/create_topic.sh that waits for the broker to be healthy and creates
   topic crypto-prices with 3 partitions and replication factor 1, idempotently
   (safe to run twice).
5. Start the stack, run the script, and verify the topic exists (via CLI inside the
   container and via Kafka UI).

Acceptance checks (show me evidence for each):
- `docker compose up -d` succeeds and the broker is healthy.
- `crypto-prices` exists with 3 partitions.
- Running create_topic.sh a second time does not error.
- Kafka UI loads and shows the topic.

Update memory.md (status, commands, environment notes, decisions) before reporting.
```

---

## Prompt 2 — M2: Config and Message Schema

```
Read memory.md first. Do Milestone M2 only.

Tasks:
1. Implement src/crypto_tracker/config.py: a typed, frozen Settings dataclass loaded
   from environment variables (using python-dotenv), with the defaults and names from
   architecture.md section 7. Parse SYMBOLS into a list, booleans safely, numbers with
   validation (e.g. thresholds > 0). Provide a get_settings() function.
2. Implement src/crypto_tracker/logging_setup.py: configure logging from LOG_LEVEL with
   a clear format (time, level, logger name, message).
3. Implement src/crypto_tracker/schema.py: a PriceEvent dataclass matching
   architecture.md section 5, with to_json() and from_json() (from_json validates and
   raises ValueError on: invalid JSON, missing fields, price <= 0, bad timestamp,
   unsupported schema_version). Timestamps are timezone-aware UTC.
4. Write tests/test_schema.py covering valid round-trip and every invalid case.
5. Add a tests/test_config.py with a few tests for defaults and invalid values.

Acceptance: `pytest` passes; show output. Update memory.md.
```

---

## Prompt 3 — M3: Producer (Live Binance)

```
Read memory.md first. Do Milestone M3 only.

Tasks:
1. src/crypto_tracker/producer/binance_client.py:
   - fetch_prices(symbols, base_url, timeout) calling
     GET /api/v3/ticker/price?symbols=["BTCUSDT","ETHUSDT","SOLUSDT"] (JSON array,
     URL-encoded) and returning {symbol: float_price}.
   - Raise typed exceptions for timeout/connection errors, HTTP 429/418 (include
     Retry-After if present), other HTTP errors, and malformed responses.
2. src/crypto_tracker/producer/publisher.py: a thin wrapper around
   confluent_kafka.Producer using the settings in architecture.md section 4
   (acks=all, idempotence on, linger.ms=50), key=symbol, value=PriceEvent JSON,
   a delivery callback that logs failures, poll(0) after produce, flush on close.
3. src/crypto_tracker/producer/__main__.py: the main loop from architecture.md
   section 6.1: fetch -> build one PriceEvent per symbol with a shared UTC timestamp ->
   publish -> sleep using a monotonic clock. Exponential backoff (1s doubling, cap 60s,
   reset on success), honor Retry-After, never crash on network/API errors, and shut
   down cleanly on SIGINT/SIGTERM with flush(10).
4. tests/test_binance_client.py with mocked HTTP: success, timeout, 429 with
   Retry-After, malformed JSON.
5. Run the producer against the live Binance API for ~30 seconds and confirm messages
   arrive in the topic (Kafka UI or kafka-console-consumer).

If api.binance.com is unreachable from this machine, tell me and switch
BINANCE_BASE_URL to https://data-api.binance.vision (record this in memory.md).

Acceptance: tests pass; live run shows BTC/ETH/SOL messages every ~5 seconds, keyed by
symbol, spread across partitions; Ctrl+C exits cleanly. Update memory.md.
```

---

## Prompt 4 — M4: Detector (Pure Logic + Tests)

```
Read memory.md first. Do Milestone M4 only. No Kafka code in this milestone.

Tasks:
1. src/crypto_tracker/consumer/alerts.py: the frozen Alert dataclass from
   architecture.md section 6.3 (do not write the dispatcher yet).
2. src/crypto_tracker/consumer/detector.py: implement Detector exactly as specified in
   architecture.md section 6.2:
   - per-symbol deque window evicted by message timestamps
   - ignore events with timestamp <= last seen for that symbol
   - drop % from window high, spike % from window low
   - per-symbol, per-direction cooldown using message timestamps
3. tests/test_detector.py (table-driven with synthetic sequences) covering at minimum:
   - no alert when the move is below the threshold
   - alert exactly at the threshold (>=)
   - old samples are evicted, so a drop that happened outside the window does not alert
   - cooldown suppresses repeat alerts, then allows one after it expires
   - out-of-order and duplicate timestamps are ignored
   - symbols are isolated from each other
   - a spike alert fires independently of a drop alert
   - the first message for a symbol never alerts

Acceptance: all detector tests pass; show output and a coverage summary of detector.py
if available. Update memory.md.
```

---

## Prompt 5 — M5: Consumer and Alerts

```
Read memory.md first. Do Milestone M5 only.

Tasks:
1. Extend src/crypto_tracker/consumer/alerts.py with an AlertDispatcher that, for each
   Alert, (a) logs a WARNING with all fields and (b) builds a mock email (To, Subject,
   Body), prints it to the console, and appends it to ALERT_LOG_PATH. Subject format:
   "[ALERT] BTCUSDT DROP -5.8% in 5 min". Hide it behind a small send(alert) interface
   so a real sender can replace it later.
2. src/crypto_tracker/consumer/__main__.py: the consumer loop from architecture.md
   section 6.4 and the settings in section 4: group crypto-alert-detector, manual
   commits after processing, auto.offset.reset=latest. Decode with
   PriceEvent.from_json; on ValueError log, commit, and skip. Feed events to Detector
   and dispatch alerts. Clean shutdown on SIGINT/SIGTERM (close the consumer).
3. Add a short test for the dispatcher (alert text and file append, using a temp path).
4. Run the live producer and consumer together for a couple of minutes to confirm they
   connect and process messages without errors (real alerts are unlikely; that is
   expected).

Acceptance: consumer logs each processed message at DEBUG and runs without errors
against live data; Ctrl+C exits cleanly; dispatcher test passes. Update memory.md.
```

---

## Prompt 6 — M6: Simulation Mode and End-to-End Verification

```
Read memory.md first. Do Milestone M6 only.

Tasks:
1. src/crypto_tracker/producer/simulator.py: a synthetic price generator per
   architecture.md section 6.1 (random walk with ~±0.1% noise per tick). Scripted
   scenario: after SIM_CRASH_AFTER_TICKS one symbol drops about 6% over a few ticks;
   after SIM_SPIKE_AFTER_TICKS another symbol rises about 6%. Use a seedable RNG so
   tests are deterministic. Messages use source="simulator".
2. Wire it into the producer: when SIMULATE=true, skip Binance and use the simulator
   at the same publish path. For quick demos allow a shorter POLL_INTERVAL_SECONDS
   (e.g. 1) without changing code.
3. tests/test_simulator.py: the scenario produces a >= 5% drop and a >= 5% rise at the
   expected ticks.
4. Write scripts/e2e_demo.md (or .sh): exact steps to run the full demo.
5. Run the full demo: infra up, consumer running, producer with SIMULATE=true.
   Capture the output.

Acceptance (show evidence):
- Exactly ONE DROP alert and ONE SPIKE alert for the scripted events.
- No duplicate alerts inside the cooldown window.
- Mock emails appear in the console and in alerts.log.
- Everything is visible in Kafka UI.
Update memory.md.
```

---

## Prompt 7 — M7: Hardening, README, Final Review

```
Read memory.md first. Do Milestone M7 only.

Tasks:
1. Hardening checks:
   - Stop Docker's Kafka while the producer runs, then restart it; confirm the producer
     keeps running and recovers. Report what happened.
   - Block network access to Binance (or point BINANCE_BASE_URL at a bad host); confirm
     backoff logs and no crash; restore and confirm recovery.
   - Publish a malformed message to the topic manually; confirm the consumer logs and
     skips it.
2. Fix any issues you find. Add tests where practical.
3. Write README.md: overview, architecture diagram (mermaid from architecture.md),
   prerequisites, setup, how to run infra / producer / consumer / simulation mode /
   tests, configuration table, troubleshooting (Binance region blocks, port 9092 in
   use, Docker not running).
4. Final review against docs/prd.md section 7 (Definition of Done): go through each of
   the 6 criteria and mark pass/fail with evidence. Also list anything in the PRD
   or architecture that the implementation changed or skipped.
5. Run the whole test suite and a linter/formatter if one is configured.

Acceptance: all six Definition of Done criteria pass, README lets a new developer run
everything, and memory.md shows all milestones checked. Update memory.md.
```

---

## Prompt 8 — Stretch Goals (optional, only after M7)

```
Read memory.md first. All milestones are done. Pick the stretch goals from
docs/prd.md section 10 one at a time, asking me which to do first. For each: plan,
implement, test, update docs/architecture.md and the README if the design changes,
and update memory.md.
```

---

## Resume Prompt (use whenever you start a new session, or an agent loses context)

```
Read memory.md, then docs/prd.md and docs/architecture.md. Tell me in a few lines:
where the project stands, what the next step is, and any blockers. Do not change
anything yet. Wait for my go-ahead.
```

## Debug Prompt (use when something fails)

```
Something failed: <paste error or describe it>.
Read memory.md for context. Find the root cause rather than patching symptoms.
Explain what went wrong, propose the fix, and wait for my approval if it changes the
design or adds a dependency. After fixing, re-run the relevant checks, add a test if
practical, and record the problem and its resolution under "Known Issues / Gotchas"
in memory.md.
```
