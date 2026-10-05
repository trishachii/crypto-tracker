#!/usr/bin/env bash
set -e

echo "============================================================"
echo " CRYPTO TRACKER - RUN TESTS (macOS / Linux)"
echo "============================================================"

if [ ! -d ".venv" ]; then
    echo "ERROR: Run 'bash setup.sh' first!"
    exit 1
fi

echo "Running 108 unit tests..."
echo ""
.venv/bin/pytest -v --tb=short
