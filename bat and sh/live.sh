#!/usr/bin/env bash

# Always anchor working directory to repository root
cd "$(dirname "$0")"

echo "============================================================"
echo " CRYPTO TRACKER - LIVE MODE (macOS / Linux / Git Bash)"
echo " Real-Time Binance Stream + Anomaly Detector + Web UI"
echo "============================================================"

# Detect Python inside venv (supports Unix and Windows Git Bash)
if [ -f ".venv/bin/python" ]; then
    PYTHON=".venv/bin/python"
elif [ -f ".venv/Scripts/python" ]; then
    PYTHON=".venv/Scripts/python"
else
    echo "ERROR: Virtual environment not found (.venv). Run bash setup.sh first!"
    exit 1
fi

# Ensure docker CLI is in PATH
if ! command -v docker &>/dev/null; then
    for docker_dir in \
        "/Applications/Docker.app/Contents/Resources/bin" \
        "/usr/local/bin" \
        "/opt/homebrew/bin" \
        "$HOME/.docker/bin" \
        "$LOCALAPPDATA/Programs/DockerDesktop/resources/bin" \
        "/c/Users/$USER/AppData/Local/Programs/DockerDesktop/resources/bin"; do
        if [ -d "$docker_dir" ]; then
            export PATH="$docker_dir:$PATH"
            break
        fi
    done
fi

# Make sure Kafka is up (auto-recover if stale)
if command -v docker &>/dev/null; then
    if ! docker info >/dev/null 2>&1 && [ "$(uname -s)" = "Darwin" ] && [ -d "/Applications/Docker.app" ]; then
        echo "Docker Desktop not active. Launching Docker Desktop..."
        open -a Docker
        for i in {1..20}; do
            docker info >/dev/null 2>&1 && break
            sleep 1
        done
    fi

    if docker info >/dev/null 2>&1; then
        echo "Checking Docker infrastructure..."
        if ! docker compose up -d >/dev/null 2>&1; then
            echo "Stale Kafka state detected. Recovering Kafka cluster..."
            docker rm -f kafka kafka-ui >/dev/null 2>&1 || true
            docker compose down -v >/dev/null 2>&1 || true
            docker compose up -d >/dev/null 2>&1 || true
        fi
        # Create live topic if needed
        bash scripts/create_topic.sh crypto-prices >/dev/null 2>&1 || true
    else
        echo "NOTE: Docker daemon not reachable. In-memory queue fallback will be used."
    fi
fi

# Determine Web Dashboard Port (handle macOS AirPlay Receiver port 5000 conflict)
PORT="${WEB_PORT:-5000}"
if [ "$(uname -s)" = "Darwin" ]; then
    if lsof -Pi :5000 -sTCP:LISTEN -t >/dev/null 2>&1; then
        OCCUPIER=$(lsof -Pi :5000 -sTCP:LISTEN 2>/dev/null | tail -n 1 | awk '{print $1}')
        if [ "$OCCUPIER" = "ControlCe" ] || [ "$OCCUPIER" = "ControlCenter" ] || [ -z "$WEB_PORT" ]; then
            echo "NOTE: Port 5000 is reserved by macOS AirPlay Receiver ($OCCUPIER)."
            echo "      Automatically routing Web Dashboard to port 5001."
            export WEB_PORT=5001
            PORT=5001
        fi
    fi
fi

echo ""
echo "Starting Anomaly Detector (Consumer) in background..."
"$PYTHON" -m crypto_tracker.consumer &
CONSUMER_PID=$!
echo "  Consumer PID: $CONSUMER_PID"

sleep 1

echo "Starting Real-Time Web Gateway in background (Port $PORT)..."
"$PYTHON" -m crypto_tracker.web &
WEB_PID=$!
echo "  Web Dashboard PID: $WEB_PID"

sleep 1

echo "Starting Market Ingestion (Binance Stream) in background..."
"$PYTHON" -m crypto_tracker.producer &
PRODUCER_PID=$!
echo "  Producer PID: $PRODUCER_PID"

# Open browser if open/xdg-open available
sleep 1
if command -v open &>/dev/null; then
    open "http://localhost:${PORT}"
elif command -v xdg-open &>/dev/null; then
    xdg-open "http://localhost:${PORT}"
fi

echo ""
echo "============================================================"
echo " ALL SERVICES RUNNING!"
echo ""
echo "  LIVE DASHBOARD: http://localhost:${PORT}"
echo "  Kafka UI:       http://localhost:8085"
echo "  Alert log:      alerts.log"
echo "  Press Ctrl+C to stop all services cleanly."
echo "============================================================"
echo ""

# Trap Ctrl+C to kill all background processes cleanly
cleanup() {
    echo ""
    echo "Stopping all services..."
    kill $CONSUMER_PID $WEB_PID $PRODUCER_PID 2>/dev/null || true
    echo "All services stopped."
    exit 0
}

trap cleanup INT TERM

# Wait and stream output
wait $CONSUMER_PID $WEB_PID $PRODUCER_PID
