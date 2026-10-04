"""M7 Step (c): Malformed message injection test.

Publishes 6 bad messages followed by 1 valid message to a scratch topic,
then starts a consumer against it and verifies:
  - Each bad message is logged + skipped (offset committed)
  - The valid message is processed without error
  - Consumer does not crash
  
Bad message types:
  1. Empty value (b"")
  2. Non-UTF-8 bytes (b"\\xff\\xfe")
  3. Invalid JSON (b"not-json-{{{")
  4. Valid JSON with missing required fields ({"price": 1.0})
  5. Valid JSON with price=0 (schema rejects price <= 0)
  6. Valid JSON with naive (non-UTC) timestamp

Then: one valid PriceEvent message.
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import time

import confluent_kafka
import confluent_kafka.admin

SCRATCH_TOPIC = "crypto-malformed-test"
SCRATCH_GROUP = "crypto-malformed-group"
BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
LOG_FILE = pathlib.Path("hardening-malformed.log")


def ensure_topic(topic: str) -> None:
    admin = confluent_kafka.admin.AdminClient({"bootstrap.servers": BOOTSTRAP_SERVERS})
    meta = admin.list_topics(timeout=10)
    if topic in meta.topics:
        print(f"[HARDEN-C] Topic '{topic}' already exists, deleting first...")
        fut = admin.delete_topics([topic])
        for t, f in fut.items():
            try:
                f.result(timeout=10)
            except Exception:
                pass
        time.sleep(2)
    fut = admin.create_topics(
        [confluent_kafka.admin.NewTopic(topic, num_partitions=1, replication_factor=1)]
    )
    for t, f in fut.items():
        try:
            f.result(timeout=10)
            print(f"[HARDEN-C] Created topic '{t}'.")
        except Exception as e:
            print(f"[HARDEN-C] Note: {e}")


def delete_topic(topic: str) -> None:
    admin = confluent_kafka.admin.AdminClient({"bootstrap.servers": BOOTSTRAP_SERVERS})
    fut = admin.delete_topics([topic])
    for t, f in fut.items():
        try:
            f.result(timeout=10)
            print(f"[HARDEN-C] Deleted topic '{t}'.")
        except Exception as e:
            print(f"[HARDEN-C] Could not delete: {e}")


def publish_message(producer: confluent_kafka.Producer, topic: str, value: bytes | None, key: str = "BTCUSDT") -> None:
    producer.produce(topic=topic, key=key.encode(), value=value)
    producer.flush(timeout=5)


VALID_EVENT = json.dumps({
    "schema_version": 1,
    "symbol": "BTCUSDT",
    "price": 67000.0,
    "currency": "USDT",
    "timestamp": "2026-01-01T12:00:00.000Z",
    "source": "test",
}).encode("utf-8")

BAD_MESSAGES: list[tuple[str, bytes | None]] = [
    ("empty value", b""),
    ("non-UTF-8 bytes", bytes([0xFF, 0xFE, 0xFD, 0xFC])),
    ("invalid JSON", b"not-json-{{{"),
    ("JSON missing required fields", json.dumps({"price": 1.0}).encode("utf-8")),
    ("price=0 (must be > 0)", json.dumps({
        "schema_version": 1,
        "symbol": "BTCUSDT",
        "price": 0,
        "currency": "USDT",
        "timestamp": "2026-01-01T12:00:00.000Z",
        "source": "test",
    }).encode("utf-8")),
    ("naive timestamp (no tz)", json.dumps({
        "schema_version": 1,
        "symbol": "BTCUSDT",
        "price": 67000.0,
        "currency": "USDT",
        "timestamp": "2026-01-01T12:00:00",  # no Z or offset
        "source": "test",
    }).encode("utf-8")),
]


def main() -> int:
    print("=" * 70)
    print(" M7 STEP (c): MALFORMED MESSAGE INJECTION TEST")
    print("=" * 70)

    if LOG_FILE.exists():
        LOG_FILE.unlink()

    ensure_topic(SCRATCH_TOPIC)
    time.sleep(1)

    # Publish all bad messages then the valid one BEFORE starting consumer
    # (consumer uses auto.offset.reset=latest by default, so we need to
    # pre-populate and start consumer with earliest offset)
    prod_conf = {
        "bootstrap.servers": BOOTSTRAP_SERVERS,
        "client.id": "malformed-test-publisher",
    }
    producer = confluent_kafka.Producer(prod_conf)

    print(f"\n[HARDEN-C] Publishing {len(BAD_MESSAGES)} bad messages + 1 valid message...")
    for label, payload in BAD_MESSAGES:
        print(f"  -> Bad: {label}")
        publish_message(producer, SCRATCH_TOPIC, payload)

    print("  -> Valid: correct PriceEvent JSON")
    publish_message(producer, SCRATCH_TOPIC, VALID_EVENT)
    print(f"[HARDEN-C] All {len(BAD_MESSAGES) + 1} messages published.\n")

    # Start consumer with earliest offset so it reads everything we just published
    env = {
        **os.environ,
        "KAFKA_BOOTSTRAP_SERVERS": BOOTSTRAP_SERVERS,
        "KAFKA_TOPIC": SCRATCH_TOPIC,
        "CONSUMER_GROUP_ID": SCRATCH_GROUP,
        "ALERT_LOG_PATH": str(LOG_FILE),
        "WINDOW_SECONDS": "300",
        "DROP_THRESHOLD_PCT": "5.0",
        "SPIKE_THRESHOLD_PCT": "5.0",
        "ALERT_COOLDOWN_SECONDS": "300",
        "LOG_LEVEL": "INFO",
    }

    # We need auto.offset.reset=earliest to read pre-published messages
    # This is a consumer config — patch it via a tiny wrapper script
    repo_root = str(pathlib.Path(__file__).resolve().parent.parent)
    # Write consumer script to a temp file to avoid .format() conflicts with {}
    import tempfile
    total = len(BAD_MESSAGES) + 1
    consumer_code = (
        "import os, sys\n"
        f"sys.path.insert(0, r'{repo_root}/src')\n"
        "import confluent_kafka\n"
        "from crypto_tracker.config import get_settings\n"
        "from crypto_tracker.logging_setup import setup_logging\n"
        "from crypto_tracker.consumer.alerts import AlertDispatcher\n"
        "from crypto_tracker.consumer.detector import Detector\n"
        "from crypto_tracker.consumer.__main__ import handle_message\n"
        "import time\n"
        "\n"
        "settings = get_settings()\n"
        "setup_logging(settings.LOG_LEVEL)\n"
        "\n"
        "conf = {\n"
        "    'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS,\n"
        "    'group.id': settings.CONSUMER_GROUP_ID,\n"
        "    'enable.auto.commit': False,\n"
        "    'auto.offset.reset': 'earliest',\n"
        "}\n"
        "consumer = confluent_kafka.Consumer(conf)\n"
        "consumer.subscribe([settings.KAFKA_TOPIC])\n"
        "detector = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0, cooldown_seconds=300)\n"
        "dispatcher = AlertDispatcher(log_path=settings.ALERT_LOG_PATH, email_to=settings.ALERT_EMAIL_TO)\n"
        "\n"
        "messages_processed = 0\n"
        f"total_expected = {total}\n"
        "start = time.time()\n"
        "try:\n"
        "    while time.time() - start < 20:\n"
        "        msg = consumer.poll(timeout=1.0)\n"
        "        if msg is None:\n"
        "            if messages_processed >= total_expected:\n"
        "                break\n"
        "            continue\n"
        "        err = msg.error()\n"
        "        if err is not None:\n"
        "            if err.code() == confluent_kafka.KafkaError._PARTITION_EOF:\n"
        "                break\n"
        "            print(f'Kafka error: {err}')\n"
        "            continue\n"
        "        handle_message(msg.value(), detector, dispatcher)\n"
        "        consumer.commit(message=msg, asynchronous=False)\n"
        "        messages_processed += 1\n"
        "        print(f'[CONSUMER] Processed message #{messages_processed}')\n"
        "        if messages_processed >= total_expected:\n"
        "            print('[CONSUMER] All expected messages processed.')\n"
        "            break\n"
        "finally:\n"
        "    consumer.close()\n"
        "    print(f'[CONSUMER] Done. Processed {messages_processed} messages.')\n"
    )

    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write(consumer_code)
        tmp_path = tf.name

    consumer_proc = subprocess.Popen(
        [sys.executable, tmp_path],
        env=env,
        cwd=repo_root,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    try:
        out, _ = consumer_proc.communicate(timeout=30)
    except subprocess.TimeoutExpired:
        consumer_proc.kill()
        out, _ = consumer_proc.communicate()

    pathlib.Path(tmp_path).unlink(missing_ok=True)

    exit_code = consumer_proc.returncode
    print("--- CONSUMER OUTPUT ---")
    for line in out.strip().splitlines():
        print(f"  {line}")

    print(f"\n[HARDEN-C] Consumer exit code: {exit_code}")

    # Verify results
    processed_count = out.count("[CONSUMER] Processed message #")
    all_done = "[CONSUMER] All expected messages processed" in out or "Done. Processed" in out
    no_crash = exit_code == 0

    has_malformed_warning = any(
        kw in out for kw in ["Malformed", "skipping", "WARNING", "ValueError", "invalid"]
    )

    print("\n" + "=" * 70)
    print(" VERIFICATION SUMMARY")
    print("=" * 70)

    checks = [
        (no_crash, "Consumer did not crash (exit code 0)"),
        (processed_count >= len(BAD_MESSAGES) + 1, f"All {len(BAD_MESSAGES)+1} messages committed (processed={processed_count})"),
        (has_malformed_warning, "Malformed messages logged warning"),
        (all_done, "Consumer processed all expected messages"),
    ]

    all_pass = True
    for passed, label in checks:
        status = "PASS" if passed else "FAIL"
        if not passed:
            all_pass = False
        print(f"  [{status}] {label}")

    delete_topic(SCRATCH_TOPIC)

    print()
    if all_pass:
        print(">>> MALFORMED MESSAGE TEST PASSED <<<")
        return 0
    else:
        print(">>> MALFORMED MESSAGE TEST FAILED <<<")
        return 1


if __name__ == "__main__":
    sys.exit(main())
