# Simulation Demo — Step-by-Step

This guide shows how to run the full end-to-end simulation demo from scratch.
It starts Kafka, publishes synthetic price data, runs the alert consumer, and
confirms exactly **one DROP** and **one SPIKE** alert are generated.

> **Why cooldown must be ≥ window**
>
> The sliding-window detector fires an alert whenever the price has moved ≥ 5%
> relative to the window's high/low.  After the scripted 3-tick crash the price
> stays depressed; every subsequent tick still shows a ≥ 5% drop *from the
> window high* until old high-priced samples age out.  If
> `ALERT_COOLDOWN_SECONDS < WINDOW_SECONDS`, a second alert fires before the
> triggering samples leave the window — turning one crash into a cascade of
> duplicate alerts.  Setting `ALERT_COOLDOWN_SECONDS = WINDOW_SECONDS`
> (both default to 300 s, demo uses 30 s for both) ensures the cooldown
> expires only when the window has fully refreshed and the event is genuinely
> new information.

---

## Prerequisites

* Docker Desktop running
* Python 3.11+ with a virtual environment created and activated (see README)
* Kafka broker and UI started (`docker compose up -d`)
* `crypto-prices-sim` topic exists — create it if needed (see below)

---

## PowerShell (Windows)

```powershell
# 1. Activate virtual environment
.venv\Scripts\Activate.ps1

# 2. Start infrastructure (if not already up)
docker compose up -d

# 3. Create the simulation topic (idempotent — safe to run again)
powershell -ExecutionPolicy Bypass -File scripts\create_topic.ps1 -TopicName crypto-prices-sim

# 4. Run the end-to-end demo (~60 s)
python -m scripts.e2e_check
# Or equivalently:
python scripts\e2e_check.py
```

Expected output (tail):

```
[PASS] Exactly 1 BTCUSDT DROP alert detected.
[PASS] Exactly 1 ETHUSDT SPIKE alert detected.
[PASS] No unexpected extra alerts.

>>> ALL E2E VERIFICATION CHECKS PASSED! <<<
```

The file `alerts-demo.log` in the repo root will contain two mock email blocks.

### Manually adjusting the demo timing

```powershell
# Run with a shorter window/cooldown for faster iteration:
$env:E2E_WINDOW_SECONDS  = "20"
$env:E2E_COOLDOWN_SECONDS = "20"
$env:E2E_CRASH_AFTER_TICKS = "10"
$env:E2E_SPIKE_AFTER_TICKS = "25"
$env:E2E_RUN_SECONDS = "40"
python scripts\e2e_check.py
# Remember to unset afterwards:
Remove-Item Env:E2E_*
```

---

## zsh / bash (macOS / Linux)

```bash
# 1. Activate virtual environment
source .venv/bin/activate

# 2. Start infrastructure (if not already up)
docker compose up -d

# 3. Create the simulation topic (idempotent)
bash scripts/create_topic.sh crypto-prices-sim

# 4. Run the end-to-end demo (~60 s)
python scripts/e2e_check.py
```

### Manually adjusting the demo timing

```bash
E2E_WINDOW_SECONDS=20 E2E_COOLDOWN_SECONDS=20 \
E2E_CRASH_AFTER_TICKS=10 E2E_SPIKE_AFTER_TICKS=25 \
E2E_RUN_SECONDS=40 python scripts/e2e_check.py
```

---

## What happens under the hood

| Phase | Duration | Detail |
|-------|----------|--------|
| Consumer start | 0–4 s | Consumer subscribes to `crypto-prices-sim`, joins group `crypto-alert-demo` |
| Producer baseline | 4–19 s | 15 ticks of normal ±0.1% random walk |
| Scripted CRASH | 19–22 s | BTCUSDT drops ~2.2%/tick × 3 ticks ≈ −6.5% total |
| DROP alert fired | ≈22 s | Cooldown clock starts |
| Normal walk | 22–39 s | ETHUSDT warms up in the window |
| Scripted SPIKE | 39–42 s | ETHUSDT rises ~2.2%/tick × 3 ticks ≈ +6.7% total |
| SPIKE alert fired | ≈42 s | Cooldown clock starts |
| Verification | 52 s | Both processes stopped; `alerts-demo.log` parsed |

---

## Troubleshooting

**`alerts-demo.log` is empty** — The consumer may not have joined the group
before the producer started.  The script waits 4 s but on slow machines this
can be insufficient.  Try setting `E2E_RUN_SECONDS=70` so the simulation runs
longer.

**More than 2 alerts in the log** — Your `ALERT_COOLDOWN_SECONDS` is shorter
than `ALERT_WINDOW_SECONDS`.  The demo configures both to the same value for
this reason.

**`confluent_kafka` import error** — Make sure you activated the venv.  See
README "Troubleshooting" section for install notes.
