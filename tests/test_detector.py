"""Unit tests for sliding window price drop and spike Detector."""

import logging
from datetime import datetime, timedelta, timezone
import pytest

from crypto_tracker.consumer.alerts import Alert
from crypto_tracker.consumer.detector import Detector
from crypto_tracker.schema import PriceEvent

BASE_TIME = datetime(2026, 10, 4, 12, 0, 0, tzinfo=timezone.utc)


def make_event(
    symbol: str = "BTCUSDT",
    price: float = 100.0,
    offset_seconds: float = 0.0,
    source: str = "binance",
) -> PriceEvent:
    """Helper to construct deterministic PriceEvents relative to BASE_TIME."""
    return PriceEvent(
        schema_version=1,
        symbol=symbol,
        price=price,
        currency="USDT",
        timestamp=BASE_TIME + timedelta(seconds=offset_seconds),
        source=source,
    )


def test_detector_constructor_validation(caplog):
    with pytest.raises(ValueError, match="window_seconds must be > 0"):
        Detector(window_seconds=0)

    with pytest.raises(ValueError, match="drop_pct must be > 0"):
        Detector(drop_pct=0.0)

    with pytest.raises(ValueError, match="spike_pct must be > 0"):
        Detector(spike_pct=-1.0)

    with pytest.raises(ValueError, match="cooldown_seconds must be >= 0"):
        Detector(cooldown_seconds=-5)

    # Cooldown shorter than window logs a warning
    with caplog.at_level(logging.WARNING):
        Detector(window_seconds=300, cooldown_seconds=60)
    assert "is shorter than WINDOW_SECONDS" in caplog.text


def test_first_message_never_alerts():
    detector = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0, cooldown_seconds=300)
    event = make_event("BTCUSDT", 100.0, 0)
    alerts = detector.process(event)
    assert alerts == []


def test_sub_threshold_moves_do_not_alert():
    detector = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0, cooldown_seconds=300)
    detector.process(make_event("BTCUSDT", 100.0, 0))

    # 4.9% drop (100 -> 95.1)
    alerts_drop = detector.process(make_event("BTCUSDT", 95.1, 5))
    assert alerts_drop == []

    # 4.9% spike (95.1 -> 99.7599)
    alerts_spike = detector.process(make_event("BTCUSDT", 99.75, 10))
    assert alerts_spike == []


def test_exact_threshold_alerts_with_awkward_floats():
    detector = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0, cooldown_seconds=300)

    # Simple exact 5.0% drop (100.0 -> 95.0)
    detector.process(make_event("BTCUSDT", 100.0, 0))
    alerts = detector.process(make_event("BTCUSDT", 95.0, 5))
    assert len(alerts) == 1
    assert alerts[0].direction == "DROP"
    assert alerts[0].change_pct == -5.0
    assert alerts[0].window_high == 100.0
    assert alerts[0].current_price == 95.0

    # Awkward float: 67250.12 falling by exactly 5% (to 63887.614)
    detector_awkward = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0, cooldown_seconds=300)
    high_price = 67250.12
    target_5pct_drop = high_price * 0.95  # 63887.614
    detector_awkward.process(make_event("ETHUSDT", high_price, 0))
    alerts_awkward = detector_awkward.process(make_event("ETHUSDT", target_5pct_drop, 5))
    assert len(alerts_awkward) == 1
    assert alerts_awkward[0].direction == "DROP"
    assert alerts_awkward[0].window_high == high_price
    assert alerts_awkward[0].current_price == target_5pct_drop


def test_window_eviction_boundary():
    detector = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0, cooldown_seconds=600)

    # Establish high at t=0
    detector.process(make_event("BTCUSDT", 100.0, offset_seconds=0))
    # Move slightly at t=100
    detector.process(make_event("BTCUSDT", 99.0, offset_seconds=100))

    # At t=300, age is exactly 300s (300 - 0 = 300 <= window_seconds) -> retained!
    alerts_at_boundary = detector.process(make_event("BTCUSDT", 94.0, offset_seconds=300))
    assert len(alerts_at_boundary) == 1
    assert alerts_at_boundary[0].direction == "DROP"
    assert alerts_at_boundary[0].window_high == 100.0

    # New detector to test beyond boundary (t=301)
    detector2 = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0, cooldown_seconds=600)
    detector2.process(make_event("BTCUSDT", 100.0, offset_seconds=0))
    detector2.process(make_event("BTCUSDT", 95.0, offset_seconds=50))

    # At t=301, the t=0 sample (price=100) is evicted; window now only has t=50 (price=95)
    # Price 94 at t=301 is only a 1.05% drop from 95, so NO alert!
    alerts_after_boundary = detector2.process(make_event("BTCUSDT", 94.0, offset_seconds=301))
    assert alerts_after_boundary == []


def test_cooldown_suppression_and_rearm():
    detector = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0, cooldown_seconds=120)

    detector.process(make_event("BTCUSDT", 100.0, 0))

    # First drop at t=10: triggers DROP alert
    alerts1 = detector.process(make_event("BTCUSDT", 94.0, 10))
    assert len(alerts1) == 1
    assert alerts1[0].direction == "DROP"

    # Further drop at t=30 (20s into 120s cooldown): suppressed!
    alerts2 = detector.process(make_event("BTCUSDT", 90.0, 30))
    assert alerts2 == []

    # Further drop at t=129 (119s after last alert): still suppressed!
    alerts3 = detector.process(make_event("BTCUSDT", 88.0, 129))
    assert alerts3 == []

    # Further drop at t=130 (120s elapsed): cooldown passed, fires new alert!
    alerts4 = detector.process(make_event("BTCUSDT", 85.0, 130))
    assert len(alerts4) == 1
    assert alerts4[0].direction == "DROP"
    assert alerts4[0].current_price == 85.0


def test_direction_independence():
    detector = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0, cooldown_seconds=300)

    # Initial high
    detector.process(make_event("BTCUSDT", 100.0, 0))

    # Drop 10% at t=10: fires DROP alert
    drop_alerts = detector.process(make_event("BTCUSDT", 90.0, 10))
    assert len(drop_alerts) == 1
    assert drop_alerts[0].direction == "DROP"

    # Spike from 90 to 95.5 (+6.11% from low 90) at t=20: fires SPIKE alert independently despite DROP cooldown
    spike_alerts = detector.process(make_event("BTCUSDT", 95.5, 20))
    assert len(spike_alerts) == 1
    assert spike_alerts[0].direction == "SPIKE"
    assert spike_alerts[0].change_pct > 6.0


def test_out_of_order_and_duplicate_events_ignored():
    detector = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0, cooldown_seconds=300)

    detector.process(make_event("BTCUSDT", 100.0, 10))
    detector.process(make_event("BTCUSDT", 99.0, 20))

    # Duplicate timestamp (t=20)
    dup_alerts = detector.process(make_event("BTCUSDT", 80.0, 20))
    assert dup_alerts == []

    # Out-of-order timestamp (t=15 < t=20)
    old_alerts = detector.process(make_event("BTCUSDT", 50.0, 15))
    assert old_alerts == []

    # Legitimate subsequent event (t=30)
    alerts = detector.process(make_event("BTCUSDT", 93.0, 30))
    assert len(alerts) == 1
    assert alerts[0].direction == "DROP"
    assert alerts[0].window_high == 100.0  # High was not corrupted by ignored events


def test_per_symbol_isolation():
    detector = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0, cooldown_seconds=300)

    # Establish baselines
    detector.process(make_event("BTCUSDT", 60000.0, 0))
    detector.process(make_event("ETHUSDT", 3000.0, 0))
    detector.process(make_event("SOLUSDT", 150.0, 0))

    # BTC drops 6% -> alert BTC only
    btc_alerts = detector.process(make_event("BTCUSDT", 56400.0, 5))
    assert len(btc_alerts) == 1
    assert btc_alerts[0].symbol == "BTCUSDT"

    # ETH remains steady -> no alert
    eth_alerts = detector.process(make_event("ETHUSDT", 2990.0, 10))
    assert eth_alerts == []

    # SOL spikes 7% -> alert SOL only
    sol_alerts = detector.process(make_event("SOLUSDT", 160.5, 15))
    assert len(sol_alerts) == 1
    assert sol_alerts[0].symbol == "SOLUSDT"
    assert sol_alerts[0].direction == "SPIKE"


def test_recovery_does_not_produce_spurious_spike():
    detector = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0, cooldown_seconds=300)

    # 100 -> 94 (6% drop) -> alerts
    detector.process(make_event("BTCUSDT", 100.0, 0))
    detector.process(make_event("BTCUSDT", 94.0, 10))

    # Partial recovery to 97.0 (+3.19% from low of 94) -> below 5% spike threshold -> NO alert
    recovery_alerts = detector.process(make_event("BTCUSDT", 97.0, 20))
    assert recovery_alerts == []


def test_bounded_window_size_over_long_sequence():
    detector = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0, cooldown_seconds=300)

    # Send 1,000 events spaced 5 seconds apart (spanning 5,000 seconds)
    for i in range(1000):
        detector.process(make_event("BTCUSDT", 100.0 + (i % 3), offset_seconds=i * 5))

    # Window covers 300 seconds. With 5-second ticks, window size should be ~61 samples
    state = detector._states["BTCUSDT"]
    assert len(state.samples) <= 61
    assert len(state.samples) >= 60


def test_update_thresholds_dynamic():
    detector = Detector(window_seconds=300, drop_pct=5.0, spike_pct=5.0)
    detector.update_thresholds(drop_pct=3.0, spike_pct=4.0, window_seconds=600)
    assert detector.drop_pct == 3.0
    assert detector.spike_pct == 4.0
    assert detector.window_seconds == 600

    with pytest.raises(ValueError, match="drop_pct must be > 0"):
        detector.update_thresholds(drop_pct=0.0)
    with pytest.raises(ValueError, match="spike_pct must be > 0"):
        detector.update_thresholds(spike_pct=-1.0)
    with pytest.raises(ValueError, match="window_seconds must be > 0"):
        detector.update_thresholds(window_seconds=0)


def test_get_symbol_stats_multi_window():
    detector = Detector(window_seconds=300, max_window_seconds=900)
    assert detector.get_symbol_stats("BTCUSDT") is None

    # Populate 10 events over 60 seconds: 100 to 110
    for i in range(11):
        detector.process(make_event("BTCUSDT", 100.0 + i, offset_seconds=i * 6))

    stats = detector.get_symbol_stats("BTCUSDT", windows=(60, 300))
    assert stats is not None
    assert stats["symbol"] == "BTCUSDT"
    assert stats["current_price"] == 110.0
    assert 60 in stats["windows"]
    assert stats["windows"][60]["high"] == 110.0
    assert stats["windows"][60]["low"] == 100.0
    assert len(stats["history"]) == 11
