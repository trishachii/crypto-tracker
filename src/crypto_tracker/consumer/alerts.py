"""Alert dataclass, sender interface, and notification dispatchers."""

from __future__ import annotations

import logging
import pathlib
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Alert:
    """Represents a price movement threshold alert.

    Attributes:
        symbol: The cryptocurrency ticker symbol (e.g. 'BTCUSDT').
        direction: 'DROP' when price fell from window high, 'SPIKE' when price rose from window low.
        change_pct: Signed percentage change (-X.X% for DROP, +X.X% for SPIKE).
        window_high: Highest price recorded within the sliding window.
        window_low: Lowest price recorded within the sliding window.
        current_price: Current price triggering the alert.
        timestamp: Timezone-aware UTC timestamp of the triggering event.
        window_seconds: Size of the analysis window in seconds.
    """

    symbol: str
    direction: Literal["DROP", "SPIKE"]
    change_pct: float
    window_high: float
    window_low: float
    current_price: float
    timestamp: datetime
    window_seconds: int

    def __post_init__(self) -> None:
        if self.direction not in ("DROP", "SPIKE"):
            raise ValueError(f"Invalid alert direction: {self.direction}. Must be 'DROP' or 'SPIKE'.")
        if not self.symbol.strip():
            raise ValueError("symbol cannot be empty")
        if self.window_seconds <= 0:
            raise ValueError("window_seconds must be > 0")
        if self.timestamp.tzinfo is None or self.timestamp.utcoffset() is None:
            raise ValueError("timestamp must be timezone-aware")


class AlertSender(Protocol):
    """Protocol for dispatching price movement alerts."""

    def send(self, alert: Alert) -> None:
        """Send or dispatch an alert."""
        ...


class AlertDispatcher:
    """Dispatches alerts by logging a warning, printing a mock email, and appending to a log file."""

    def __init__(
        self,
        log_path: pathlib.Path | str = pathlib.Path("alerts.log"),
        email_to: str = "alerts@example.com",
    ) -> None:
        self.log_path = pathlib.Path(log_path)
        self.email_to = email_to

    def format_email(self, alert: Alert) -> tuple[str, str, str]:
        """Generate (to, subject, body) for mock email notification."""
        window_min = max(1, round(alert.window_seconds / 60))
        subject = f"[ALERT] {alert.symbol} {alert.direction} {alert.change_pct:+.1f}% in {window_min} min"

        body = (
            f"Symbol:        {alert.symbol}\n"
            f"Direction:     {alert.direction}\n"
            f"Change:        {alert.change_pct:+.2f}%\n"
            f"Current Price: {alert.current_price:.4f} USDT\n"
            f"Window High:   {alert.window_high:.4f} USDT\n"
            f"Window Low:    {alert.window_low:.4f} USDT\n"
            f"Window Size:   {alert.window_seconds}s ({window_min} min)\n"
            f"Timestamp:     {alert.timestamp.isoformat()}\n"
        )
        return self.email_to, subject, body

    def send(self, alert: Alert) -> None:
        """Process and deliver alert via logs, console mock email, and log file append."""
        # 1. Structured WARNING log
        logger.warning(
            "ALERT [%s] %s %+.2f%% | Price: %.4f (Window High: %.4f, Low: %.4f) | Time: %s",
            alert.direction,
            alert.symbol,
            alert.change_pct,
            alert.current_price,
            alert.window_high,
            alert.window_low,
            alert.timestamp.isoformat(),
        )

        # 2. Build mock email
        to_addr, subject, body = self.format_email(alert)
        email_block = (
            "\n"
            + "=" * 60 + "\n"
            + f"MOCK EMAIL NOTIFICATION\n"
            + f"To:      {to_addr}\n"
            + f"Subject: {subject}\n"
            + "-" * 60 + "\n"
            + body
            + "=" * 60 + "\n"
        )

        # 3. Print to console (allowed per PRD/architecture ground rules)
        print(email_block)

        # 4. Append to file with UTF-8 encoding
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(email_block)
        except Exception as e:
            logger.error("Failed to append alert to file '%s': %s", self.log_path, e)
            raise
