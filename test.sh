#!/usr/bin/env bash
set -e

# Always anchor working directory to repository root
cd "$(dirname "$0")"

echo "============================================================"
echo " CRYPTO TRACKER - TEST SUITE (macOS / Linux)"
echo "============================================================"

if [ -f ".venv/bin/pytest" ]; then
    PYTEST=".venv/bin/pytest"
elif [ -f ".venv/Scripts/pytest" ]; then
    PYTEST=".venv/Scripts/pytest"
else
    echo "ERROR: Virtual environment not found (.venv). Run 'bash setup.sh' first!"
    exit 1
fi

echo "Running 113 automated unit and contract tests across all modules..."
echo ""
"$PYTEST" -v --tb=short "$@"
