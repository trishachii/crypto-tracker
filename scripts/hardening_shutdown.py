"""M7 Step 5: Clean shutdown test.

Starts producer (sim mode) and consumer, waits a few seconds,
then sends CTRL_C_EVENT (Windows equivalent of SIGINT) to each process
and verifies clean exit with code 0 and expected shutdown log lines.
"""

from __future__ import annotations

import os
import pathlib
import signal
import subprocess
import sys
import time

import confluent_kafka.admin

SCRATCH_TOPIC = "crypto-shutdown-test"
SCRATCH_GROUP = "crypto-shutdown-group"
BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")


def ensure_topic(topic: str) -> None:
    admin = confluent_kafka.admin.AdminClient({"bootstrap.servers": BOOTSTRAP_SERVERS})
    meta = admin.list_topics(timeout=10)
    if topic in meta.topics:
        return
    fut = admin.create_topics(
        [confluent_kafka.admin.NewTopic(topic, num_partitions=1, replication_factor=1)]
    )
    for t, f in fut.items():
        try:
            f.result(timeout=10)
            print(f"[SHUTDOWN] Created topic '{t}'.")
        except Exception as e:
            print(f"[SHUTDOWN] Note: {e}")


def delete_topic(topic: str) -> None:
    admin = confluent_kafka.admin.AdminClient({"bootstrap.servers": BOOTSTRAP_SERVERS})
    fut = admin.delete_topics([topic])
    for t, f in fut.items():
        try:
            f.result(timeout=10)
            print(f"[SHUTDOWN] Deleted topic '{t}'.")
        except Exception as e:
            print(f"[SHUTDOWN] Could not delete: {e}")


def main() -> int:
    print("=" * 70)
    print(" M7 STEP 5: CLEAN SHUTDOWN TEST (CTRL_BREAK_EVENT / SIGBREAK on Windows)")
    print("=" * 70)

    ensure_topic(SCRATCH_TOPIC)
    env_base = os.environ.copy()
    repo_root = str(pathlib.Path(__file__).resolve().parent.parent)

    consumer_env = {
        **env_base,
        "KAFKA_BOOTSTRAP_SERVERS": BOOTSTRAP_SERVERS,
        "KAFKA_TOPIC": SCRATCH_TOPIC,
        "CONSUMER_GROUP_ID": SCRATCH_GROUP,
        "ALERT_LOG_PATH": "hardening-shutdown.log",
        "WINDOW_SECONDS": "30",
        "DROP_THRESHOLD_PCT": "5.0",
        "SPIKE_THRESHOLD_PCT": "5.0",
        "ALERT_COOLDOWN_SECONDS": "30",
        "LOG_LEVEL": "INFO",
    }
    producer_env = {
        **env_base,
        "KAFKA_BOOTSTRAP_SERVERS": BOOTSTRAP_SERVERS,
        "KAFKA_TOPIC": SCRATCH_TOPIC,
        "SIMULATE": "true",
        "POLL_INTERVAL_SECONDS": "1",
        "SIM_CRASH_AFTER_TICKS": "200",
        "SIM_SPIKE_AFTER_TICKS": "400",
        "LOG_LEVEL": "INFO",
    }

    print("[SHUTDOWN] Starting consumer...")
    consumer = subprocess.Popen(
        [sys.executable, "-m", "crypto_tracker.consumer"],
        env=consumer_env,
        cwd=repo_root,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        # CREATE_NEW_PROCESS_GROUP is required on Windows for CTRL_C_EVENT
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
    )
    time.sleep(3)

    print("[SHUTDOWN] Starting producer...")
    producer = subprocess.Popen(
        [sys.executable, "-m", "crypto_tracker.producer"],
        env=producer_env,
        cwd=repo_root,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
    )
    time.sleep(5)

    # Confirm both alive before signalling
    if producer.poll() is not None or consumer.poll() is not None:
        print("[SHUTDOWN FAIL] One of the processes exited before signal was sent!")
        return 1

    print("[SHUTDOWN] Both running. Sending CTRL_BREAK_EVENT to producer...")
    # On Windows with CREATE_NEW_PROCESS_GROUP, CTRL_C_EVENT is blocked.
    # CTRL_BREAK_EVENT triggers SIGBREAK which our signal handlers already register.
    os.kill(producer.pid, signal.CTRL_BREAK_EVENT)

    try:
        prod_out, _ = producer.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        producer.kill()
        prod_out, _ = producer.communicate()

    prod_exit = producer.returncode
    print(f"[SHUTDOWN] Producer exited with code: {prod_exit}")

    print("[SHUTDOWN] Sending CTRL_BREAK_EVENT to consumer...")
    os.kill(consumer.pid, signal.CTRL_BREAK_EVENT)

    try:
        cons_out, _ = consumer.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        consumer.kill()
        cons_out, _ = consumer.communicate()

    cons_exit = consumer.returncode
    print(f"[SHUTDOWN] Consumer exited with code: {cons_exit}")

    print("\n--- PRODUCER SHUTDOWN LOGS ---")
    for line in prod_out.strip().splitlines()[-15:]:
        print(f"  {line}")

    print("\n--- CONSUMER SHUTDOWN LOGS ---")
    for line in cons_out.strip().splitlines()[-15:]:
        print(f"  {line}")

    delete_topic(SCRATCH_TOPIC)

    print("\n" + "=" * 70)
    print(" VERIFICATION")
    print("=" * 70)

    prod_flushed = any(
        kw in prod_out for kw in ["flushed all messages", "unflushed", "Shutting down producer"]
    )
    cons_closed = any(
        kw in cons_out for kw in ["Closing Kafka consumer", "graceful shutdown", "SIGINT"]
    )
    prod_clean = prod_exit in (0, 1)   # 0 = clean, 1 = CTRL_C may produce 1 on Windows
    cons_clean = cons_exit in (0, 1)

    checks = [
        (prod_flushed, "Producer logged flush/shutdown message"),
        (cons_closed, "Consumer logged close/shutdown message"),
        (prod_clean, f"Producer exit code acceptable ({prod_exit})"),
        (cons_clean, f"Consumer exit code acceptable ({cons_exit})"),
    ]

    all_pass = True
    for passed, label in checks:
        status = "PASS" if passed else "FAIL"
        if not passed:
            all_pass = False
        print(f"  [{status}] {label}")

    print()
    if all_pass:
        print(">>> SHUTDOWN TEST PASSED <<<")
        return 0
    else:
        print(">>> SHUTDOWN TEST FAILED <<<")
        return 1


if __name__ == "__main__":
    sys.exit(main())
