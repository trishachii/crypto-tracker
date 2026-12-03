#!/usr/bin/env bash
set -euo pipefail

# Disable path conversion when running under MSYS / Git Bash on Windows
export MSYS_NO_PATHCONV=1

if ! command -v docker &>/dev/null; then
    for docker_dir in \
        "$LOCALAPPDATA/Programs/DockerDesktop/resources/bin" \
        "/c/Users/$USER/AppData/Local/Programs/DockerDesktop/resources/bin" \
        "/usr/local/bin" \
        "/opt/homebrew/bin" \
        "/Applications/Docker.app/Contents/Resources/bin"; do
        if [ -d "$docker_dir" ]; then
            export PATH="$docker_dir:$PATH"
            break
        fi
    done
fi

CONTAINER_NAME="kafka"
TOPIC_NAME="${1:-crypto-prices}"
PARTITIONS=3
REPLICATION_FACTOR=1

echo "Waiting for Kafka broker in container '${CONTAINER_NAME}' to be ready..."
MAX_RETRIES=30
RETRY_COUNT=0

until docker exec "${CONTAINER_NAME}" /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list > /dev/null 2>&1; do
    RETRY_COUNT=$((RETRY_COUNT + 1))
    if [ "${RETRY_COUNT}" -ge "${MAX_RETRIES}" ]; then
        echo "Error: Kafka broker was not ready after ${MAX_RETRIES} attempts." >&2
        exit 1
    fi
    echo "Broker not ready yet (attempt ${RETRY_COUNT}/${MAX_RETRIES}). Retrying in 2s..."
    sleep 2
done

echo "Kafka broker is ready."
echo "Creating topic '${TOPIC_NAME}' idempotently..."

docker exec "${CONTAINER_NAME}" /opt/kafka/bin/kafka-topics.sh \
    --bootstrap-server localhost:9092 \
    --create \
    --if-not-exists \
    --topic "${TOPIC_NAME}" \
    --partitions "${PARTITIONS}" \
    --replication-factor "${REPLICATION_FACTOR}"

echo "Topic '${TOPIC_NAME}' is present and ready."
