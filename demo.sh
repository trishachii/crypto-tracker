#!/usr/bin/env bash
set -e

echo "============================================================"
echo " CRYPTO TRACKER - SIMULATION DEMO (macOS / Linux)"
echo " Scripted BTC drop + ETH spike, ~60 seconds, no API needed"
echo "============================================================"

if [ ! -d ".venv" ]; then
    echo "ERROR: Run 'bash setup.sh' first!"
    exit 1
fi

# Make sure Kafka is up
echo "Starting/checking Docker infrastructure..."
docker compose up -d >/dev/null 2>&1 || true
sleep 3

# Create sim topic if needed
bash scripts/create_topic.sh crypto-prices-sim >/dev/null 2>&1 || true

echo ""
echo "Running end-to-end simulation (~60 seconds)..."
echo "Watch this window for BTCUSDT DROP and ETHUSDT SPIKE alerts."
echo "(Also open http://localhost:8080 to see messages in Kafka UI)"
echo ""

.venv/bin/python scripts/e2e_check.py

echo ""
echo "Check alerts-demo.log for the alert email log."
