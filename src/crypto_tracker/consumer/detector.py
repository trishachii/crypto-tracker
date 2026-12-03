"""Sliding window price drop and spike detector (pure logic)."""

from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from crypto_tracker.consumer.alerts import Alert
from crypto_tracker.schema import PriceEvent

logger = logging.getLogger(__name__)

# Floating-point tolerance for percentage comparison
FLOAT_TOLERANCE = 1e-9


@dataclass
class _SymbolState:
    """Internal sliding window and alert state for a single cryptocurrency symbol."""

    # Deque of (timestamp, price) pairs ordered chronologically
    samples: deque[tuple[datetime, float]] = field(default_factory=deque)
    last_timestamp: datetime | None = None
    last_alert_at: dict[str, datetime | None] = field(
        default_factory=lambda: {"DROP": None, "SPIKE": None}
    )


class Detector:
    """Sliding-window threshold detector for sharp drops and spikes in cryptocurrency prices.

    Maintains an independent sliding window per symbol. For each received event:
    1. Ignores out-of-order or duplicate events (timestamp <= last seen for that symbol).
    2. Evicts samples older than (event.timestamp - window_seconds), retaining samples
       whose age is <= window_seconds.
    3. Computes drop percentage from the window high and spike percentage from the window low.
    4. Emits Alert objects when movement exceeds configured thresholds (>= threshold - 1e-9)
       and per-direction cooldown has elapsed based on event timestamps.
    """

    def __init__(
        self,
        window_seconds: int = 300,
        drop_pct: float = 5.0,
        spike_pct: float = 5.0,
        cooldown_seconds: int = 300,
        max_window_seconds: int | None = None,
    ) -> None:
        if window_seconds <= 0:
            raise ValueError(f"window_seconds must be > 0, got {window_seconds}")
        if drop_pct <= 0:
            raise ValueError(f"drop_pct must be > 0, got {drop_pct}")
        if spike_pct <= 0:
            raise ValueError(f"spike_pct must be > 0, got {spike_pct}")
        if cooldown_seconds < 0:
            raise ValueError(f"cooldown_seconds must be >= 0, got {cooldown_seconds}")

        if cooldown_seconds < window_seconds:
            logger.warning(
                "ALERT_COOLDOWN_SECONDS (%d) is shorter than WINDOW_SECONDS (%d); "
                "the same price movement may trigger repeat alerts.",
                cooldown_seconds,
                window_seconds,
            )

        self.window_seconds = window_seconds
        self.drop_pct = float(drop_pct)
        self.spike_pct = float(spike_pct)
        self.cooldown_seconds = cooldown_seconds
        self.max_window_seconds = max(window_seconds, max_window_seconds) if max_window_seconds is not None else window_seconds

        # Per-symbol state isolation
        self._states: dict[str, _SymbolState] = {}

    def process(self, event: PriceEvent) -> list[Alert]:
        """Process a single PriceEvent and return any triggered alerts.

        Deterministic: uses event.timestamp rather than wall-clock time.
        """
        symbol = event.symbol
        if symbol not in self._states:
            self._states[symbol] = _SymbolState()

        state = self._states[symbol]

        # Ignore duplicate or out-of-order events without modifying state
        if state.last_timestamp is not None and event.timestamp <= state.last_timestamp:
            logger.debug(
                "Ignoring out-of-order or duplicate event for %s at %s (last seen: %s)",
                symbol,
                event.timestamp.isoformat(),
                state.last_timestamp.isoformat(),
            )
            return []

        # Record newest timestamp and append sample
        state.last_timestamp = event.timestamp
        state.samples.append((event.timestamp, event.price))

        # Evict samples whose age is > max_window_seconds
        cutoff = event.timestamp - timedelta(seconds=self.max_window_seconds)
        while state.samples and state.samples[0][0] < cutoff:
            state.samples.popleft()

        # Samples within active alert window
        active_cutoff = event.timestamp - timedelta(seconds=self.window_seconds)
        window_samples = [p for ts, p in state.samples if ts >= active_cutoff]

        # First message or single sample window cannot calculate drop/spike across history
        if len(window_samples) < 2:
            return []

        # Find window extrema
        high = max(window_samples)
        low = min(window_samples)

        alerts: list[Alert] = []

        # Calculate percentage movements
        drop = ((high - event.price) / high) * 100.0 if high > 0 else 0.0
        spike = ((event.price - low) / low) * 100.0 if low > 0 else 0.0

        # Check DROP threshold and cooldown
        if drop >= (self.drop_pct - FLOAT_TOLERANCE):
            last_drop = state.last_alert_at["DROP"]
            drop_cooldown_passed = (
                last_drop is None
                or (event.timestamp - last_drop).total_seconds() >= self.cooldown_seconds
            )
            if drop_cooldown_passed:
                state.last_alert_at["DROP"] = event.timestamp
                alerts.append(
                    Alert(
                        symbol=symbol,
                        direction="DROP",
                        change_pct=-round(drop, 4),
                        window_high=high,
                        window_low=low,
                        current_price=event.price,
                        timestamp=event.timestamp,
                        window_seconds=self.window_seconds,
                    )
                )

        # Check SPIKE threshold and cooldown
        if spike >= (self.spike_pct - FLOAT_TOLERANCE):
            last_spike = state.last_alert_at["SPIKE"]
            spike_cooldown_passed = (
                last_spike is None
                or (event.timestamp - last_spike).total_seconds() >= self.cooldown_seconds
            )
            if spike_cooldown_passed:
                state.last_alert_at["SPIKE"] = event.timestamp
                alerts.append(
                    Alert(
                        symbol=symbol,
                        direction="SPIKE",
                        change_pct=round(spike, 4),
                        window_high=high,
                        window_low=low,
                        current_price=event.price,
                        timestamp=event.timestamp,
                        window_seconds=self.window_seconds,
                    )
                )

        return alerts

    def update_thresholds(
        self,
        drop_pct: float | None = None,
        spike_pct: float | None = None,
        window_seconds: int | None = None,
    ) -> None:
        """Dynamically update threshold percentages and/or window size."""
        if drop_pct is not None:
            if drop_pct <= 0:
                raise ValueError(f"drop_pct must be > 0, got {drop_pct}")
            self.drop_pct = float(drop_pct)
        if spike_pct is not None:
            if spike_pct <= 0:
                raise ValueError(f"spike_pct must be > 0, got {spike_pct}")
            self.spike_pct = float(spike_pct)
        if window_seconds is not None:
            if window_seconds <= 0:
                raise ValueError(f"window_seconds must be > 0, got {window_seconds}")
            self.window_seconds = window_seconds
            self.max_window_seconds = max(self.max_window_seconds, window_seconds)

    def get_symbol_stats(self, symbol: str, windows: tuple[int, ...] = (60, 300, 900)) -> dict[str, Any] | None:
        """Compute multi-window metrics (1m, 5m, 15m) and price history for a given symbol."""
        state = self._states.get(symbol)
        if not state or not state.samples:
            return None

        now = state.samples[-1][0]
        current_price = state.samples[-1][1]

        stats_by_window: dict[int, dict[str, Any]] = {}
        for w in windows:
            cutoff = now - timedelta(seconds=w)
            window_prices = [p for ts, p in state.samples if ts >= cutoff]
            if not window_prices:
                continue
            w_high = max(window_prices)
            w_low = min(window_prices)
            w_drop = ((w_high - current_price) / w_high) * 100.0 if w_high > 0 else 0.0
            w_spike = ((current_price - w_low) / w_low) * 100.0 if w_low > 0 else 0.0
            w_change = ((current_price - window_prices[0]) / window_prices[0]) * 100.0 if window_prices[0] > 0 else 0.0

            stats_by_window[w] = {
                "high": w_high,
                "low": w_low,
                "drop_pct": round(w_drop, 2),
                "spike_pct": round(w_spike, 2),
                "change_pct": round(w_change, 2),
                "samples_count": len(window_prices),
            }

        return {
            "symbol": symbol,
            "current_price": current_price,
            "last_timestamp": now.isoformat(),
            "windows": stats_by_window,
            "history": [
                {"timestamp": ts.isoformat(), "price": p}
                for ts, p in list(state.samples)[-60:]
            ],
        }
