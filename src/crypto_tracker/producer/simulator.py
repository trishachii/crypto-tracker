"""Synthetic crypto price stream simulator for testing and demonstrations."""

from __future__ import annotations

import logging
import random
from collections.abc import Sequence

logger = logging.getLogger(__name__)

DEFAULT_BASELINES: dict[str, float] = {
    "BTCUSDT": 67000.0,
    "ETHUSDT": 2600.0,
    "SOLUSDT": 140.0,
}
FALLBACK_BASELINE: float = 100.0

# Scenario step parameters: ~2.2% per tick over 3 ticks
CRASH_STEP_PCT: float = -0.022  # (1 - 0.022)^3 ≈ 0.9354 (-6.46% total drop)
SPIKE_STEP_PCT: float = 0.022   # (1 + 0.022)^3 ≈ 1.0674 (+6.74% total spike)
SCENARIO_DURATION_TICKS: int = 3


class Simulator:
    """Deterministic synthetic price generator with random walk and scripted anomaly events.

    - Random walk: Bounded uniform noise within [-0.1%, +0.1%] per tick.
    - Scripted crash: First symbol in SYMBOLS drops ~2.2% per tick for 3 ticks (total ~-6.5%).
    - Scripted spike: Second symbol in SYMBOLS rises ~2.2% per tick for 3 ticks (total ~+6.7%).
    """

    def __init__(
        self,
        crash_after_ticks: int = 20,
        spike_after_ticks: int = 60,
        seed: int | None = None,
        initial_prices: dict[str, float] | None = None,
    ) -> None:
        self.crash_after_ticks = crash_after_ticks
        self.spike_after_ticks = spike_after_ticks
        self._rng = random.Random(seed)
        self.tick_count = 0

        self._prices: dict[str, float] = {}
        if initial_prices:
            self._prices.update(initial_prices)

    def _init_symbol(self, symbol: str) -> float:
        if symbol not in self._prices:
            base = DEFAULT_BASELINES.get(symbol, FALLBACK_BASELINE)
            self._prices[symbol] = base
        return self._prices[symbol]

    def tick(self, symbols: Sequence[str]) -> dict[str, float]:
        """Advance the simulation by one tick and return current prices for symbols."""
        if not symbols:
            return {}

        self.tick_count += 1

        # Initialize any unseen symbols
        for sym in symbols:
            self._init_symbol(sym)

        # First tick establishes baseline prices without movement
        if self.tick_count == 1:
            return {sym: self._prices[sym] for sym in symbols}

        crash_symbol = symbols[0]
        spike_symbol = symbols[1] if len(symbols) > 1 else symbols[0]

        result: dict[str, float] = {}

        for sym in symbols:
            price = self._prices[sym]

            # 1. Check if sym is in scripted crash window
            # Active on ticks [crash_after_ticks + 1 .. crash_after_ticks + 3]
            is_crashing = (
                sym == crash_symbol
                and self.crash_after_ticks < self.tick_count <= (self.crash_after_ticks + SCENARIO_DURATION_TICKS)
            )

            # 2. Check if sym is in scripted spike window
            # Active on ticks [spike_after_ticks + 1 .. spike_after_ticks + 3]
            is_spiking = (
                sym == spike_symbol
                and self.spike_after_ticks < self.tick_count <= (self.spike_after_ticks + SCENARIO_DURATION_TICKS)
            )

            if is_crashing:
                price *= (1.0 + CRASH_STEP_PCT)
            elif is_spiking:
                price *= (1.0 + SPIKE_STEP_PCT)
            else:
                # Normal tick: bounded uniform noise within [-0.1%, +0.1%]
                noise = self._rng.uniform(-0.001, 0.001)
                price *= (1.0 + noise)

            self._prices[sym] = round(price, 4)
            result[sym] = self._prices[sym]

        return result
