#!/usr/bin/env bash

# Always anchor working directory to repository root
cd "$(dirname "$0")"

echo "============================================================"
echo " CRYPTO TRACKER - SIMULATION DEMO (macOS / Linux / Git Bash)"
echo " Scripted BTC drop + ETH spike, ~60 seconds, no API needed"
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
        # Create sim topic if needed
        bash scripts/create_topic.sh crypto-prices-sim >/dev/null 2>&1 || true
    else
        echo "NOTE: Docker daemon not reachable. Using in-memory simulation queue."
    fi
fi

echo ""
echo "Running end-to-end simulation (~60 seconds)..."
echo "Watch this window for BTCUSDT DROP and ETHUSDT SPIKE alerts."
echo "(Kafka UI available at http://localhost:8085)"
echo ""

"$PYTHON" scripts/e2e_check.py

if [ $? -eq 0 ]; then
    echo ""
    echo "DEMO PASSED! Check alerts-demo.log for the generated alert records."
else
    echo ""
    echo "DEMO FAILED - see output above."
fi
