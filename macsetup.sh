#!/usr/bin/env bash
# macOS setup entrypoint wrapper
cd "$(dirname "$0")"
chmod +x setup.sh live.sh demo.sh test.sh scripts/*.sh 2>/dev/null || true
exec bash setup.sh "$@"
