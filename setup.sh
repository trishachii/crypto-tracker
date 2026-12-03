#!/usr/bin/env bash
set -e

# Always anchor working directory to repository root
cd "$(dirname "$0")"

echo "============================================================"
echo " CRYPTO TRACKER - FIRST-TIME SETUP (macOS / Linux)"
echo " Real-Time Ingestion, Kafka KRaft, Anomaly Detector & Web UI"
echo "============================================================"

# ── Ensure script permissions ─────────────────────────────────
chmod +x *.sh scripts/*.sh 2>/dev/null || true

# ── Docker CLI path detection (macOS / Linux) ─────────────────
if ! command -v docker &>/dev/null; then
    for docker_dir in \
        "/Applications/Docker.app/Contents/Resources/bin" \
        "/usr/local/bin" \
        "/opt/homebrew/bin" \
        "$HOME/.docker/bin" \
        "/c/Users/$USER/AppData/Local/Programs/DockerDesktop/resources/bin"; do
        if [ -d "$docker_dir" ]; then
            export PATH="$docker_dir:$PATH"
            break
        fi
    done
fi

# ── 1. Detect Python 3 & Create virtual environment ───────────
PYTHON_CMD=""
if command -v python3 &>/dev/null; then
    PYTHON_CMD="python3"
elif command -v python &>/dev/null; then
    PYTHON_CMD="python"
elif [ -x "/opt/homebrew/bin/python3" ]; then
    PYTHON_CMD="/opt/homebrew/bin/python3"
elif [ -x "/usr/local/bin/python3" ]; then
    PYTHON_CMD="/usr/local/bin/python3"
else
    echo "ERROR: Python 3 not found!"
    echo "Please install Python 3.11+ via Homebrew ('brew install python') or from python.org"
    exit 1
fi

echo "[1/5] Checking Python environment using $PYTHON_CMD..."
if [ ! -d ".venv" ]; then
    echo "       Creating virtual environment at .venv..."
    "$PYTHON_CMD" -m venv .venv
    echo "       Done."
else
    echo "       Virtual environment already exists, skipping creation."
fi

# Determine python/pip inside .venv
if [ -f ".venv/bin/pip" ]; then
    VENV_PIP=".venv/bin/pip"
    VENV_PYTHON=".venv/bin/python"
elif [ -f ".venv/Scripts/pip" ]; then
    VENV_PIP=".venv/Scripts/pip"
    VENV_PYTHON=".venv/Scripts/python"
else
    echo "ERROR: Corrupt virtual environment. Please remove .venv and run setup.sh again."
    exit 1
fi

# ── 2. Install dependencies ────────────────────────────────────
echo "[2/5] Upgrading pip and installing dependencies..."
"$VENV_PYTHON" -m pip install --upgrade pip --quiet
"$VENV_PIP" install -r requirements.txt --quiet
echo "       Dependencies installed successfully."

# ── 3. Copy .env if missing ────────────────────────────────────
if [ ! -f ".env" ]; then
    echo "[3/5] Creating .env from template (.env.example)..."
    cp .env.example .env
    echo "       Done. (Default settings applied)"
else
    echo "[3/5] .env configuration file already exists, skipping."
fi

# ── 4. Verify Docker and start Kafka cluster ───────────────────
echo "[4/5] Checking Docker daemon and starting infrastructure..."

if ! command -v docker &>/dev/null; then
    echo "WARNING: 'docker' CLI not found in PATH."
    echo "Please install Docker Desktop for Mac: https://www.docker.com/products/docker-desktop/"
    echo "You can still run tests and mock simulation without Docker."
else
    # Auto-launch Docker Desktop on macOS if not running
    if ! docker info >/dev/null 2>&1; then
        if [ "$(uname -s)" = "Darwin" ] && [ -d "/Applications/Docker.app" ]; then
            echo "       Docker Desktop is not running. Launching Docker Desktop..."
            open -a Docker
            echo "       Waiting for Docker daemon to become ready (up to 30s)..."
            for i in {1..30}; do
                if docker info >/dev/null 2>&1; then
                    echo "       Docker is ready!"
                    break
                fi
                sleep 1
            done
        fi
    fi

    if docker info >/dev/null 2>&1; then
        echo "       Starting Kafka (KRaft mode) and Kafka UI containers..."
        if ! docker compose up -d >/dev/null 2>&1; then
            echo "       Recovering stale Kafka state..."
            docker rm -f kafka kafka-ui >/dev/null 2>&1 || true
            docker compose down -v >/dev/null 2>&1 || true
            docker compose up -d
        fi
        echo "       Kafka cluster started."

        # ── 5. Create Kafka topics ─────────────────────────────
        echo "[5/5] Provisioning Kafka topics..."
        bash scripts/create_topic.sh crypto-prices
        bash scripts/create_topic.sh crypto-prices-sim
        echo "       Topics 'crypto-prices' and 'crypto-prices-sim' ready."
    else
        echo "WARNING: Docker daemon is not active. Please start Docker Desktop manually."
        echo "         Skipping container startup for now."
    fi
fi

echo ""
echo "============================================================"
echo " SETUP COMPLETE!"
echo "============================================================"
echo " Next steps:"
echo "   1. Run Unit Tests:      bash test.sh   (113 automated tests)"
echo "   2. Run Simulation Demo: bash demo.sh   (60s crash/spike demo)"
echo "   3. Launch Live System:  bash live.sh   (Binance stream + Web UI)"
echo ""
echo " Dashboard URLs (when live.sh is running):"
echo "   • Live Web Dashboard:  http://localhost:5000"
echo "   • Kafka Management UI: http://localhost:8085"
echo "============================================================"
