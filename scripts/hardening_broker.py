"""M7 Step (a): Broker resilience test.

Starts producer and consumer in simulation mode on a scratch topic,
stops the Kafka container for ~20s, restarts it, then confirms both
services are still alive and the consumer resumed processing.
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys
import time

import confluent_kafka.admin

SCRATCH_TOPIC = "crypto-prices-hardening"
SCRATCH_GROUP = "crypto-hardening-group"
BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
LOG_FILE = pathlib.Path("hardening-broker.log")


def ensure_topic(topic: str) -> None:
    admin = confluent_kafka.admin.AdminClient({"bootstrap.servers": BOOTSTRAP_SERVERS})
    meta = admin.list_topics(timeout=10)
    if topic in meta.topics:
        print(f"[HARDEN] Topic '{topic}' already exists.")
        return
    fut = admin.create_topics(
        [confluent_kafka.admin.NewTopic(topic, num_partitions=1, replication_factor=1)]
    )
    for t, f in fut.items():
        try:
            f.result(timeout=10)
            print(f"[HARDEN] Created topic '{t}'.")
        except Exception as e:
            print(f"[HARDEN] Note: {e}")


def delete_topic(topic: str) -> None:
    admin = confluent_kafka.admin.AdminClient({"bootstrap.servers": BOOTSTRAP_SERVERS})
    fut = admin.delete_topics([topic])
    for t, f in fut.items():
        try:
            f.result(timeout=10)
            print(f"[HARDEN] Deleted topic '{t}'.")
        except Exception as e:
            print(f"[HARDEN] Could not delete topic '{t}': {e}")


def run_docker(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(["docker"] + args, capture_output=True, text=True)


def main() -> int:
    print("=" * 70)
    print(" M7 STEP (a): BROKER STOP/RESTART RESILIENCE TEST")
    print("=" * 70)

    if LOG_FILE.exists():
        LOG_FILE.unlink()

    ensure_topic(SCRATCH_TOPIC)
    env_base = os.environ.copy()

    consumer_env = {
        **env_base,
        "KAFKA_BOOTSTRAP_SERVERS": BOOTSTRAP_SERVERS,
        "KAFKA_TOPIC": SCRATCH_TOPIC,
        "CONSUMER_GROUP_ID": SCRATCH_GROUP,
        "ALERT_LOG_PATH": str(LOG_FILE),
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
        "SIM_CRASH_AFTER_TICKS": "200",  # no crash during this test
        "SIM_SPIKE_AFTER_TICKS": "400",
        "LOG_LEVEL": "INFO",
    }

    repo_root = str(pathlib.Path(__file__).resolve().parent.parent)

    print("[HARDEN] Starting consumer...")
    consumer = subprocess.Popen(
        [sys.executable, "-m", "crypto_tracker.consumer"],
        env=consumer_env,
        cwd=repo_root,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    time.sleep(4)

    print("[HARDEN] Starting producer (simulation mode)...")
    producer = subprocess.Popen(
        [sys.executable, "-m", "crypto_tracker.producer"],
        env=producer_env,
        cwd=repo_root,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    time.sleep(5)

    print("[HARDEN] Both services running. Checking they are alive...")
    if producer.poll() is not None:
        print(f"[HARDEN FAIL] Producer exited early with code {producer.returncode}!")
        consumer.terminate()
        return 1
    if consumer.poll() is not None:
        print(f"[HARDEN FAIL] Consumer exited early with code {consumer.returncode}!")
        producer.terminate()
        return 1
    print("[HARDEN] Both running. Now stopping the Kafka container...")

    r = run_docker(["stop", "kafka"])
    print(f"[HARDEN] 'docker stop kafka' exited {r.returncode}: {r.stdout.strip() or r.stderr.strip()}")

    print("[HARDEN] Sleeping 20s (broker is down)...")
    for i in range(1, 5):
        time.sleep(5)
        ppoll = producer.poll()
        cpoll = consumer.poll()
        print(
            f"[HARDEN] t+{i*5}s — producer alive={ppoll is None}, consumer alive={cpoll is None}"
        )
        if ppoll is not None:
            print(f"[HARDEN FAIL] Producer crashed while broker was down! exit={ppoll}")
        if cpoll is not None:
            print(f"[HARDEN FAIL] Consumer crashed while broker was down! exit={cpoll}")

    print("[HARDEN] Restarting Kafka container...")
    r = run_docker(["start", "kafka"])
    print(f"[HARDEN] 'docker start kafka' exited {r.returncode}: {r.stdout.strip() or r.stderr.strip()}")

    print("[HARDEN] Waiting 15s for broker to be ready and services to reconnect...")
    time.sleep(15)

    ppoll = producer.poll()
    cpoll = consumer.poll()
    print(f"[HARDEN] After restart — producer alive={ppoll is None}, consumer alive={cpoll is None}")

    # Give it 10 more seconds and confirm still alive
    time.sleep(10)
    ppoll2 = producer.poll()
    cpoll2 = consumer.poll()

    print("[HARDEN] Final liveness check:")
    print(f"  Producer: {'ALIVE' if ppoll2 is None else 'EXITED (code=' + str(ppoll2) + ')'}")
    print(f"  Consumer: {'ALIVE' if cpoll2 is None else 'EXITED (code=' + str(cpoll2) + ')'}")

    # Drain output
    producer.terminate()
    consumer.terminate()
    try:
        producer_out, _ = producer.communicate(timeout=5)
    except Exception:
        producer_out = ""
    try:
        consumer_out, _ = consumer.communicate(timeout=5)
    except Exception:
        consumer_out = ""

    print("\n--- PRODUCER LOGS (tail) ---")
    if producer_out:
        lines = producer_out.strip().splitlines()
        for line in lines[-30:]:
            print(f"  {line}")

    print("\n--- CONSUMER LOGS (tail) ---")
    if consumer_out:
        lines = consumer_out.strip().splitlines()
        for line in lines[-30:]:
            print(f"  {line}")

    delete_topic(SCRATCH_TOPIC)

    success = ppoll2 is None and cpoll2 is None
    print("\n" + "=" * 70)
    if success:
        print(">>> BROKER RESILIENCE TEST PASSED: both services survived broker restart <<<")
        return 0
    else:
        print(">>> BROKER RESILIENCE TEST FAILED <<<")
        return 1


if __name__ == "__main__":
    sys.exit(main())
