#!/usr/bin/env bash
set -e

echo "============================================================"
echo " CRYPTO TRACKER - FIRST-TIME SETUP (macOS / Linux)"
echo "============================================================"

# ── 1. Create virtual environment ──────────────────────────────
if [ ! -d ".venv" ]; then
    echo "[1/5] Creating virtual environment..."
    python3 -m venv .venv
    echo "       Done."
else
    echo "[1/5] Virtual environment already exists, skipping."
fi

# ── 2. Install dependencies ─────────────────────────────────────
echo "[2/5] Installing dependencies..."
.venv/bin/pip install -r requirements.txt --quiet
echo "       Done."

# ── 3. Copy .env if missing ─────────────────────────────────────
if [ ! -f ".env" ]; then
    echo "[3/5] Creating .env from template..."
    cp .env.example .env
    echo "       Done. Edit .env to customise settings."
else
    echo "[3/5] .env already exists, skipping."
fi

# ── 4. Start Docker (Kafka + Kafka UI) ─────────────────────────
echo "[4/5] Starting Docker infrastructure..."
docker compose up -d
echo "       Waiting for Kafka to be healthy..."
sleep 5

# ── 5. Create Kafka topics ──────────────────────────────────────
echo "[5/5] Creating Kafka topics..."
chmod +x scripts/create_topic.sh
bash scripts/create_topic.sh
bash scripts/create_topic.sh crypto-prices-sim

echo ""
echo "============================================================"
echo " SETUP COMPLETE!"
echo ""
echo " Next steps:"
echo "   Run tests:        bash test.sh"
echo "   Simulation demo:  bash demo.sh"
echo "   Live Binance:     bash live.sh"
echo "   Kafka UI:         http://localhost:8080"
echo "============================================================"
