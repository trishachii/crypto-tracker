#!/usr/bin/env bash

echo "============================================================"
echo " CRYPTO TRACKER - LIVE MODE (macOS / Linux)"
echo " Polls real BTC/ETH/SOL prices from Binance every 5 seconds"
echo "============================================================"

if [ ! -d ".venv" ]; then
    echo "ERROR: Run 'bash setup.sh' first!"
    exit 1
fi

# Make sure Kafka is up
echo "Starting/checking Docker infrastructure..."
docker compose up -d >/dev/null 2>&1 || true
sleep 3

# Create live topic if needed
bash scripts/create_topic.sh >/dev/null 2>&1 || true

echo ""
echo "Starting Consumer in background..."
.venv/bin/python -m crypto_tracker.consumer &
CONSUMER_PID=$!
echo "  Consumer PID: $CONSUMER_PID"

sleep 2

echo "Starting Producer (live Binance) in background..."
.venv/bin/python -m crypto_tracker.producer &
PRODUCER_PID=$!
echo "  Producer PID: $PRODUCER_PID"

echo ""
echo "============================================================"
echo " Both services running!"
echo ""
echo "  Logs are printing above. Press Ctrl+C to stop both."
echo "  Kafka UI:   http://localhost:8080"
echo "  Alert log:  alerts.log"
echo "============================================================"
echo ""

# Trap Ctrl+C to kill both cleanly
trap "echo ''; echo 'Stopping...'; kill $CONSUMER_PID $PRODUCER_PID 2>/dev/null; echo 'Done.'; exit 0" INT TERM

# Wait and stream output
wait $CONSUMER_PID $PRODUCER_PID
