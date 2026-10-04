"""Tests for synthetic price generator and scripted scenarios."""

from __future__ import annotations

import threading
from unittest.mock import MagicMock

import pytest

from crypto_tracker.config import Settings
from crypto_tracker.producer.__main__ import run_producer_loop
from crypto_tracker.producer.simulator import (
    CRASH_STEP_PCT,
    DEFAULT_BASELINES,
    FALLBACK_BASELINE,
    SCENARIO_DURATION_TICKS,
    SPIKE_STEP_PCT,
    Simulator,
)


def test_simulator_baseline_first_tick():
    sim = Simulator(seed=42)
    symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
    prices = sim.tick(symbols)
    assert sim.tick_count == 1
    assert prices == {
        "BTCUSDT": DEFAULT_BASELINES["BTCUSDT"],
        "ETHUSDT": DEFAULT_BASELINES["ETHUSDT"],
        "SOLUSDT": DEFAULT_BASELINES["SOLUSDT"],
    }


def test_simulator_unknown_symbol_fallback():
    sim = Simulator(seed=42)
    prices = sim.tick(["DOGEUSDT"])
    assert prices["DOGEUSDT"] == FALLBACK_BASELINE


def test_simulator_custom_initial_prices():
    sim = Simulator(initial_prices={"BTCUSDT": 50000.0}, seed=42)
    prices = sim.tick(["BTCUSDT"])
    assert prices["BTCUSDT"] == 50000.0


def test_simulator_empty_symbols():
    sim = Simulator()
    assert sim.tick([]) == {}
    assert sim.tick_count == 0


def test_simulator_bounded_noise_normal_ticks():
    sim = Simulator(crash_after_ticks=100, spike_after_ticks=200, seed=123)
    symbols = ["BTCUSDT"]
    base_price = DEFAULT_BASELINES["BTCUSDT"]

    prev_price = base_price
    for _ in range(20):
        prices = sim.tick(symbols)
        curr_price = prices["BTCUSDT"]
        pct_change = abs((curr_price - prev_price) / prev_price)
        # Max noise is 0.1% = 0.001 (allowing for float rounding)
        assert pct_change <= 0.0011, f"Step change {pct_change} exceeded bounded noise"
        prev_price = curr_price


def test_simulator_seed_reproducibility():
    sim1 = Simulator(crash_after_ticks=10, spike_after_ticks=20, seed=999)
    sim2 = Simulator(crash_after_ticks=10, spike_after_ticks=20, seed=999)

    symbols = ["BTCUSDT", "ETHUSDT"]
    for _ in range(25):
        assert sim1.tick(symbols) == sim2.tick(symbols)


def test_simulator_scripted_crash():
    crash_after = 5
    sim = Simulator(crash_after_ticks=crash_after, spike_after_ticks=100, seed=42)
    symbols = ["BTCUSDT", "ETHUSDT"]

    # Ticks 1 to crash_after: normal ticks
    for _ in range(crash_after):
        sim.tick(symbols)

    price_before_crash = sim._prices["BTCUSDT"]

    # Ticks during crash: ticks 6, 7, 8
    for _ in range(SCENARIO_DURATION_TICKS):
        sim.tick(symbols)

    price_after_crash = sim._prices["BTCUSDT"]
    total_drop_pct = (price_after_crash - price_before_crash) / price_before_crash
    expected_approx_drop = (1.0 + CRASH_STEP_PCT) ** 3 - 1.0  # ~ -0.0646 (-6.46%)

    assert pytest.approx(total_drop_pct, rel=1e-2) == expected_approx_drop
    assert total_drop_pct < -0.05  # Dropped more than 5%


def test_simulator_scripted_spike():
    spike_after = 5
    sim = Simulator(crash_after_ticks=100, spike_after_ticks=spike_after, seed=42)
    symbols = ["BTCUSDT", "ETHUSDT"]

    # Ticks 1 to spike_after
    for _ in range(spike_after):
        sim.tick(symbols)

    price_before_spike = sim._prices["ETHUSDT"]

    # Ticks during spike: ticks 6, 7, 8
    for _ in range(SCENARIO_DURATION_TICKS):
        sim.tick(symbols)

    price_after_spike = sim._prices["ETHUSDT"]
    total_spike_pct = (price_after_spike - price_before_spike) / price_before_spike
    expected_approx_spike = (1.0 + SPIKE_STEP_PCT) ** 3 - 1.0  # ~ +0.0674 (+6.74%)

    assert pytest.approx(total_spike_pct, rel=1e-2) == expected_approx_spike
    assert total_spike_pct > 0.05  # Spiked more than 5%


def test_simulator_single_symbol_fallback():
    # When only one symbol is given, both crash and spike target symbols[0]
    sim = Simulator(crash_after_ticks=5, spike_after_ticks=10, seed=42)
    symbols = ["BTCUSDT"]

    for _ in range(5):
        sim.tick(symbols)

    price_before_crash = sim._prices["BTCUSDT"]
    for _ in range(3):
        sim.tick(symbols)
    price_after_crash = sim._prices["BTCUSDT"]
    assert price_after_crash < price_before_crash  # Crash triggered on BTCUSDT

    for _ in range(2):  # advance to tick 10
        sim.tick(symbols)

    price_before_spike = sim._prices["BTCUSDT"]
    for _ in range(3):
        sim.tick(symbols)
    price_after_spike = sim._prices["BTCUSDT"]
    assert price_after_spike > price_before_spike  # Spike triggered on BTCUSDT


def test_producer_loop_source_tagging():
    """Verify that PriceEvents have source='simulator' or 'binance' depending on parameter."""
    mock_pub = MagicMock()
    mock_pub.flush.return_value = 0
    shutdown_evt = threading.Event()

    settings = Settings(POLL_INTERVAL_SECONDS=0.01, SYMBOLS=("BTCUSDT",))

    # 1. Test simulator source
    def get_sim_prices(_syms):
        shutdown_evt.set()
        return {"BTCUSDT": 67000.0}

    run_producer_loop(
        settings=settings,
        get_prices=get_sim_prices,
        publisher=mock_pub,
        shutdown_event=shutdown_evt,
        source="simulator",
    )
    # The first call should have event with source="simulator"
    assert mock_pub.publish.call_count >= 1
    event = mock_pub.publish.call_args_list[0][0][0]
    assert event.source == "simulator"

    # 2. Test binance source
    mock_pub.reset_mock()
    shutdown_evt.clear()

    def get_binance_prices(_syms):
        shutdown_evt.set()
        return {"BTCUSDT": 67000.0}

    run_producer_loop(
        settings=settings,
        get_prices=get_binance_prices,
        publisher=mock_pub,
        shutdown_event=shutdown_evt,
        source="binance",
    )
    assert mock_pub.publish.call_count >= 1
    event = mock_pub.publish.call_args_list[0][0][0]
    assert event.source == "binance"


# ---------------------------------------------------------------------------
# G3: Simulator → Detector integration (no Kafka)
# ---------------------------------------------------------------------------

def test_simulator_detector_integration_exactly_one_drop_one_spike():
    """Feed the Simulator's full output through the real Detector and confirm
    exactly one DROP alert and one SPIKE alert, with no duplicates.

    This test is fully deterministic (fixed seed) and requires no Kafka.
    Settings mirror the e2e_check.py demo: window=30s, threshold=5%, cooldown=30s,
    crash@tick 15, spike@tick 35, 1-second poll interval.
    """
    from datetime import datetime, timedelta, timezone

    from crypto_tracker.consumer.detector import Detector
    from crypto_tracker.schema import PriceEvent

    symbols = ("BTCUSDT", "ETHUSDT", "SOLUSDT")
    crash_after_ticks = 15
    spike_after_ticks = 35
    total_ticks = 52  # enough ticks to cover both events + cooldown buffer
    window_seconds = 30
    cooldown_seconds = 30
    threshold_pct = 5.0

    sim = Simulator(
        crash_after_ticks=crash_after_ticks,
        spike_after_ticks=spike_after_ticks,
        seed=0,
    )
    detector = Detector(
        window_seconds=window_seconds,
        drop_pct=threshold_pct,
        spike_pct=threshold_pct,
        cooldown_seconds=cooldown_seconds,
    )

    base_time = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    all_alerts: list = []

    for tick in range(total_ticks):
        ts = base_time + timedelta(seconds=tick)
        prices = sim.tick(list(symbols))
        for sym, price in prices.items():
            event = PriceEvent(
                schema_version=1,
                symbol=sym,
                price=price,
                currency="USDT",
                timestamp=ts,
                source="simulator",
            )
            all_alerts.extend(detector.process(event))

    drop_alerts = [a for a in all_alerts if a.direction == "DROP"]
    spike_alerts = [a for a in all_alerts if a.direction == "SPIKE"]

    assert len(drop_alerts) == 1, (
        f"Expected exactly 1 DROP alert, got {len(drop_alerts)}: "
        + str([(a.symbol, a.change_pct) for a in drop_alerts])
    )
    assert len(spike_alerts) == 1, (
        f"Expected exactly 1 SPIKE alert, got {len(spike_alerts)}: "
        + str([(a.symbol, a.change_pct) for a in spike_alerts])
    )

    assert drop_alerts[0].symbol == "BTCUSDT", (
        f"DROP alert should be for BTCUSDT, got {drop_alerts[0].symbol}"
    )
    assert spike_alerts[0].symbol == "ETHUSDT", (
        f"SPIKE alert should be for ETHUSDT, got {spike_alerts[0].symbol}"
    )

    # Confirm magnitudes match expected scripted scenario
    assert drop_alerts[0].change_pct < -5.0, (
        f"DROP change_pct should be < -5%, got {drop_alerts[0].change_pct}"
    )
    assert spike_alerts[0].change_pct > 5.0, (
        f"SPIKE change_pct should be > 5%, got {spike_alerts[0].change_pct}"
    )

