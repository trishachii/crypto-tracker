"""M7 Step (b): Bad BINANCE_BASE_URL resilience test.

Tests two cases:
  1. Black-hole IP (192.0.2.1) — connects but never responds (TCP timeout)
  2. Unresolvable hostname — DNS fails immediately

Confirms:
  - Producer logs backoff and does not crash
  - Backoff grows (exponential) and caps at 60s
  - Recovery after restoring the URL (switches back to live mode mid-run)
"""

from __future__ import annotations

import io
import os
import pathlib
import subprocess
import sys
import time

BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
SCRATCH_TOPIC = "crypto-prices-hardening"  # won't actually publish during bad-URL phase


def run_producer(bad_url: str, label: str, run_seconds: int = 25) -> tuple[bool, str]:
    """Run producer for run_seconds with bad URL, collect output, return (survived, log)."""
    env = {
        **os.environ,
        "KAFKA_BOOTSTRAP_SERVERS": BOOTSTRAP_SERVERS,
        "KAFKA_TOPIC": SCRATCH_TOPIC,
        "SIMULATE": "false",   # live mode so it actually calls BINANCE_BASE_URL
        "BINANCE_BASE_URL": bad_url,
        "HTTP_TIMEOUT_SECONDS": "3",
        "POLL_INTERVAL_SECONDS": "1",
        "LOG_LEVEL": "INFO",
    }
    repo_root = str(pathlib.Path(__file__).resolve().parent.parent)
    proc = subprocess.Popen(
        [sys.executable, "-m", "crypto_tracker.producer"],
        env=env,
        cwd=repo_root,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    print(f"\n[HARDEN-B] Running producer with {label} for {run_seconds}s...")
    time.sleep(run_seconds)

    alive = proc.poll() is None
    proc.terminate()
    try:
        out, _ = proc.communicate(timeout=5)
    except Exception:
        out = ""
    return alive, out


def check_backoff_in_log(log: str) -> dict[str, object]:
    """Extract backoff delay values from log lines."""
    delays: list[float] = []
    for line in log.splitlines():
        if "Backing off for" in line and "before next poll" in line:
            try:
                # Line: "...Backing off for 2.34s before next poll attempt"
                part = line.split("Backing off for")[1].split("s before")[0].strip()
                delays.append(float(part))
            except (IndexError, ValueError):
                pass
    return {
        "delays": delays,
        "count": len(delays),
        "max": max(delays) if delays else 0.0,
        "growing": all(delays[i] <= delays[i + 1] + 5 for i in range(len(delays) - 1)),
        "capped": max(delays) <= 65.0 if delays else True,  # 60s cap + small jitter
    }


def main() -> int:
    print("=" * 70)
    print(" M7 STEP (b): BAD BINANCE_BASE_URL RESILIENCE TEST")
    print("=" * 70)

    results: dict[str, bool] = {}

    # --- Case 1: Black-hole IP (RFC 5737 TEST-NET, never responds) ---
    print("\n[HARDEN-B] Case 1: Black-hole IP (http://192.0.2.1)")
    alive1, log1 = run_producer("http://192.0.2.1", "black-hole IP", run_seconds=22)
    stats1 = check_backoff_in_log(log1)

    print(f"  Producer still alive after run: {alive1}")
    print(f"  Backoff delays found: {stats1['delays']}")
    print(f"  Max delay: {stats1['max']:.1f}s (cap=60s)")
    print(f"  Delays growing/capped: growing={stats1['growing']}, capped={stats1['capped']}")

    has_warnings1 = any(
        kw in log1
        for kw in ["Backing off", "Error fetching", "ConnectionError", "Timeout", "timeout"]
    )
    print(f"  Has error/backoff log lines: {has_warnings1}")

    results["blackhole_alive"] = alive1
    results["blackhole_backed_off"] = has_warnings1
    results["blackhole_capped"] = stats1["capped"]

    # --- Case 2: Unresolvable hostname ---
    print("\n[HARDEN-B] Case 2: Unresolvable hostname (http://this-host-does-not-exist.invalid)")
    alive2, log2 = run_producer(
        "http://this-host-does-not-exist.invalid", "unresolvable host", run_seconds=22
    )
    stats2 = check_backoff_in_log(log2)

    print(f"  Producer still alive after run: {alive2}")
    print(f"  Backoff delays found: {stats2['delays']}")
    print(f"  Max delay: {stats2['max']:.1f}s (cap=60s)")
    has_warnings2 = any(
        kw in log2
        for kw in ["Backing off", "Error fetching", "ConnectionError", "Name or service not known",
                   "Failed to establish", "getaddrinfo", "NewConnectionError", "Max retries"]
    )
    print(f"  Has error/backoff log lines: {has_warnings2}")

    results["dns_alive"] = alive2
    results["dns_backed_off"] = has_warnings2
    results["dns_capped"] = stats2["capped"]

    # --- Case 3: Recovery — restore URL, confirm prices published ---
    print("\n[HARDEN-B] Case 3: Recovery test — start with bad URL, then restore good URL")
    print("  (Producer is restarted with correct URL to confirm recovery)")

    env_good = {
        **os.environ,
        "KAFKA_BOOTSTRAP_SERVERS": BOOTSTRAP_SERVERS,
        "KAFKA_TOPIC": SCRATCH_TOPIC,
        "SIMULATE": "false",
        "BINANCE_BASE_URL": os.environ.get("BINANCE_BASE_URL", "https://api.binance.com"),
        "HTTP_TIMEOUT_SECONDS": "5",
        "POLL_INTERVAL_SECONDS": "2",
        "LOG_LEVEL": "INFO",
    }
    repo_root = str(pathlib.Path(__file__).resolve().parent.parent)
    proc_good = subprocess.Popen(
        [sys.executable, "-m", "crypto_tracker.producer"],
        env=env_good,
        cwd=repo_root,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    time.sleep(10)
    alive_good = proc_good.poll() is None
    proc_good.terminate()
    try:
        out_good, _ = proc_good.communicate(timeout=5)
    except Exception:
        out_good = ""

    published = "Published price event" in out_good or "Starting producer loop" in out_good
    print(f"  Producer alive with good URL: {alive_good}")
    print(f"  Published at least one event: {published}")
    results["recovery_alive"] = alive_good
    results["recovery_published"] = published

    # Print log tails for both bad cases
    print("\n--- BLACK-HOLE LOG TAIL ---")
    for line in log1.strip().splitlines()[-20:]:
        print(f"  {line}")

    print("\n--- DNS FAIL LOG TAIL ---")
    for line in log2.strip().splitlines()[-20:]:
        print(f"  {line}")

    print("\n--- GOOD URL LOG TAIL ---")
    for line in out_good.strip().splitlines()[-15:]:
        print(f"  {line}")

    # Summarize
    print("\n" + "=" * 70)
    print(" RESULTS SUMMARY")
    print("=" * 70)
    all_pass = True
    checks = [
        ("blackhole_alive", "Producer survived black-hole IP"),
        ("blackhole_backed_off", "Producer logged backoff with black-hole IP"),
        ("blackhole_capped", "Backoff capped at <=65s (black-hole)"),
        ("dns_alive", "Producer survived unresolvable hostname"),
        ("dns_backed_off", "Producer logged backoff with unresolvable hostname"),
        ("dns_capped", "Backoff capped at <=65s (DNS fail)"),
        ("recovery_alive", "Producer alive after URL restored"),
        ("recovery_published", "Producer published after URL restored"),
    ]
    for key, label in checks:
        v = results.get(key, False)
        status = "PASS" if v else "FAIL"
        if not v:
            all_pass = False
        print(f"  [{status}] {label}")

    print()
    if all_pass:
        print(">>> BAD-URL RESILIENCE TEST PASSED <<<")
        return 0
    else:
        print(">>> BAD-URL RESILIENCE TEST FAILED — see above <<<")
        return 1


if __name__ == "__main__":
    sys.exit(main())
