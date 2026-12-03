"""End-to-end integration and demonstration runner for crypto price alert pipeline.

Orchestrates simulated price stream and real-time alert consumer against Kafka,
verifying detection of scripted price drops and spikes.

Exit codes:
  0 - exactly one BTCUSDT DROP and one ETHUSDT SPIKE alert detected, no extras
  1 - missing alert, extra alert, or file not created
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys
import time

import confluent_kafka.admin


DEMO_TOPIC = "crypto-prices-sim"
DEMO_GROUP = "crypto-alert-demo"
DEMO_LOG_PATH = pathlib.Path("alerts-demo.log")
BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

# Each alert written to the log is one mock email block delimited by "=" * 60 lines.
# We count blocks rather than raw lines so formatting changes don't break the count.
_BLOCK_DELIMITER = "=" * 60


def ensure_topic(topic_name: str, bootstrap_servers: str) -> None:
    """Ensure that the Kafka topic exists (idempotent)."""
    admin_client = confluent_kafka.admin.AdminClient({"bootstrap.servers": bootstrap_servers})
    metadata = admin_client.list_topics(timeout=10.0)
    if topic_name in metadata.topics:
        print(f"[E2E] Topic '{topic_name}' already exists.")
        return

    print(f"[E2E] Creating topic '{topic_name}' with 3 partitions...")
    new_topic = confluent_kafka.admin.NewTopic(topic_name, num_partitions=3, replication_factor=1)
    futures = admin_client.create_topics([new_topic])
    for topic, future in futures.items():
        try:
            future.result(timeout=10.0)
            print(f"[E2E] Successfully created topic '{topic}'.")
        except Exception as e:
            print(f"[E2E] Note when creating topic '{topic}': {e}")


def parse_alert_log(log_path: pathlib.Path) -> list[str]:
    """Return a list of alert block texts (one element per alert).

    Each block is the full mock email between the '=' delimiters.
    """
    if not log_path.exists():
        return []
    content = log_path.read_text(encoding="utf-8")
    # Split on the opening delimiter; skip the first empty segment before the first block.
    raw_blocks = content.split(_BLOCK_DELIMITER)
    alerts: list[str] = []
    i = 0
    while i < len(raw_blocks):
        seg = raw_blocks[i]
        if "MOCK EMAIL NOTIFICATION" in seg:
            alerts.append(seg.strip())
        i += 1
    return alerts


def main() -> int:
    print("=" * 70)
    print(" CRYPTO ALERT TRACKER - END-TO-END SIMULATION RUNNER")
    print("=" * 70)

    # 1. Clean up prior demo log if present
    if DEMO_LOG_PATH.exists():
        print(f"[E2E] Removing existing demo log file: {DEMO_LOG_PATH}")
        DEMO_LOG_PATH.unlink()

    # 2. Ensure Kafka topic exists
    ensure_topic(DEMO_TOPIC, BOOTSTRAP_SERVERS)

    env_base = os.environ.copy()

    # Settings for this demo run
    window_seconds = int(os.environ.get("E2E_WINDOW_SECONDS", "30"))
    cooldown_seconds = int(os.environ.get("E2E_COOLDOWN_SECONDS", "30"))
    crash_after_ticks = int(os.environ.get("E2E_CRASH_AFTER_TICKS", "15"))
    spike_after_ticks = int(os.environ.get("E2E_SPIKE_AFTER_TICKS", "35"))
    total_wait_seconds = int(os.environ.get("E2E_RUN_SECONDS", "52"))

    # 3. Launch Consumer Subprocess
    consumer_env = {
        **env_base,
        "KAFKA_BOOTSTRAP_SERVERS": BOOTSTRAP_SERVERS,
        "KAFKA_TOPIC": DEMO_TOPIC,
        "CONSUMER_GROUP_ID": DEMO_GROUP,
        "ALERT_LOG_PATH": str(DEMO_LOG_PATH),
        "WINDOW_SECONDS": str(window_seconds),
        "DROP_THRESHOLD_PCT": "5.0",
        "SPIKE_THRESHOLD_PCT": "5.0",
        "ALERT_COOLDOWN_SECONDS": str(cooldown_seconds),
        "LOG_LEVEL": "INFO",
    }

    print(f"[E2E] Starting Consumer process (group={DEMO_GROUP}, topic={DEMO_TOPIC})...")
    print(f"[E2E]   window={window_seconds}s  cooldown={cooldown_seconds}s")
    consumer_proc = subprocess.Popen(
        [sys.executable, "-m", "crypto_tracker.consumer"],
        env=consumer_env,
        cwd=str(pathlib.Path(__file__).resolve().parent.parent),
    )

    # Wait for consumer group rebalance and partition assignment
    print("[E2E] Waiting 4s for consumer group initialization...")
    time.sleep(4.0)

    # 4. Launch Producer Subprocess in SIMULATION mode
    producer_env = {
        **env_base,
        "KAFKA_BOOTSTRAP_SERVERS": BOOTSTRAP_SERVERS,
        "KAFKA_TOPIC": DEMO_TOPIC,
        "SIMULATE": "true",
        "POLL_INTERVAL_SECONDS": "1",
        "SIM_CRASH_AFTER_TICKS": str(crash_after_ticks),
        "SIM_SPIKE_AFTER_TICKS": str(spike_after_ticks),
        "LOG_LEVEL": "INFO",
    }

    print(
        f"[E2E] Starting Producer in SIMULATION mode "
        f"(crash@tick {crash_after_ticks}, spike@tick {spike_after_ticks})..."
    )
    producer_proc = subprocess.Popen(
        [sys.executable, "-m", "crypto_tracker.producer"],
        env=producer_env,
        cwd=str(pathlib.Path(__file__).resolve().parent.parent),
    )

    print(f"[E2E] Pipeline running. Waiting {total_wait_seconds}s for simulation scenario...")
    run_start = time.time()

    try:
        while time.time() - run_start < total_wait_seconds:
            elapsed = int(time.time() - run_start)
            print(f"[E2E] Running simulation... ({elapsed}s / {total_wait_seconds}s elapsed)")
            time.sleep(5.0)
    except KeyboardInterrupt:
        print("[E2E] Early interrupt received.")

    # 5. Stop processes
    print("[E2E] Stopping Producer...")
    producer_proc.terminate()
    try:
        producer_proc.wait(timeout=5.0)
    except subprocess.TimeoutExpired:
        producer_proc.kill()

    print("[E2E] Stopping Consumer...")
    consumer_proc.terminate()
    try:
        consumer_proc.wait(timeout=5.0)
    except subprocess.TimeoutExpired:
        consumer_proc.kill()

    # 6. Verify and summarize results
    print("\n" + "=" * 70)
    print(" VERIFICATION & SUMMARY")
    print("=" * 70)

    if not DEMO_LOG_PATH.exists():
        print(f"[E2E FAIL] Alert log file '{DEMO_LOG_PATH}' was not created!")
        return 1

    alert_blocks = parse_alert_log(DEMO_LOG_PATH)
    print(f"[E2E] Total alert blocks detected: {len(alert_blocks)}\n")

    btc_drop_count = 0
    eth_spike_count = 0
    unexpected: list[str] = []

    for block in alert_blocks:
        is_btc_drop = "BTCUSDT" in block and "DROP" in block
        is_eth_spike = "ETHUSDT" in block and "SPIKE" in block
        print("-" * 60)
        print(block[:300])  # preview first 300 chars of each block
        if is_btc_drop:
            btc_drop_count += 1
        elif is_eth_spike:
            eth_spike_count += 1
        else:
            unexpected.append(block[:100])

    print("-" * 60)

    success = True

    # Require exactly one BTCUSDT DROP
    if btc_drop_count == 1:
        print("[PASS] Exactly 1 BTCUSDT DROP alert detected.")
    elif btc_drop_count == 0:
        print("[FAIL] Expected BTCUSDT DROP alert was NOT detected.")
        success = False
    else:
        print(f"[FAIL] Expected exactly 1 BTCUSDT DROP alert, got {btc_drop_count}.")
        success = False

    # Require exactly one ETHUSDT SPIKE
    if eth_spike_count == 1:
        print("[PASS] Exactly 1 ETHUSDT SPIKE alert detected.")
    elif eth_spike_count == 0:
        print("[FAIL] Expected ETHUSDT SPIKE alert was NOT detected.")
        success = False
    else:
        print(f"[FAIL] Expected exactly 1 ETHUSDT SPIKE alert, got {eth_spike_count}.")
        success = False

    # Fail on any unexpected extra alerts
    if unexpected:
        print(f"[FAIL] {len(unexpected)} unexpected extra alert(s) detected:")
        for u in unexpected:
            print(f"       {u!r}")
        success = False
    else:
        print("[PASS] No unexpected extra alerts.")

    if success:
        print("\n>>> ALL E2E VERIFICATION CHECKS PASSED! <<<")
        return 0
    else:
        print("\n>>> E2E VERIFICATION FAILED! <<<")
        return 1


if __name__ == "__main__":
    sys.exit(main())
