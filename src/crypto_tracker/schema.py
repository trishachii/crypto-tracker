"""Message schema definitions, validation, and JSON serialization."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class PriceEvent:
    """Represents a standardized cryptocurrency price event."""

    schema_version: int
    symbol: str
    price: float
    currency: str
    timestamp: datetime
    source: str

    def __post_init__(self) -> None:
        if self.schema_version != 1:
            raise ValueError(f"Unsupported schema_version: {self.schema_version}. Expected 1.")
        if not isinstance(self.symbol, str) or not self.symbol.strip():
            raise ValueError("symbol must be a non-empty string")
        # Ensure price is int or float (and not bool, since bool is a subclass of int)
        if isinstance(self.price, bool) or not isinstance(self.price, (int, float)):
            raise ValueError(f"price must be a number, got {type(self.price).__name__}")
        if not math.isfinite(self.price) or self.price <= 0:
            raise ValueError(f"price must be a finite positive number, got {self.price}")
        if not isinstance(self.currency, str) or not self.currency.strip():
            raise ValueError("currency must be a non-empty string")
        if not isinstance(self.timestamp, datetime):
            raise ValueError("timestamp must be a datetime object")
        if self.timestamp.tzinfo is None or self.timestamp.utcoffset() is None:
            raise ValueError("timestamp must be timezone-aware")
        if not isinstance(self.source, str) or not self.source.strip():
            raise ValueError("source must be a non-empty string")

    def to_json(self) -> str:
        """Serialize event to a JSON string with ISO 8601 UTC millisecond timestamp."""
        # Convert timestamp to UTC
        utc_ts = self.timestamp.astimezone(timezone.utc)
        # Format with millisecond precision and 'Z' suffix
        ts_str = utc_ts.strftime("%Y-%m-%dT%H:%M:%S.") + f"{utc_ts.microsecond // 1000:03d}Z"

        payload = {
            "schema_version": self.schema_version,
            "symbol": self.symbol,
            "price": float(self.price),
            "currency": self.currency,
            "timestamp": ts_str,
            "source": self.source,
        }
        return json.dumps(payload, separators=(",", ":"))

    @classmethod
    def from_json(cls, data: str | bytes) -> PriceEvent:
        """Parse and validate a PriceEvent from JSON str or bytes.

        Raises ValueError on any parsing, missing field, type, or value error.
        Ignores unknown extra fields.
        """
        if not isinstance(data, (str, bytes)):
            raise ValueError(f"Expected str or bytes for JSON deserialization, got {type(data).__name__}")

        try:
            parsed = json.loads(data)
        except Exception as e:
            raise ValueError(f"Invalid JSON payload: {e}") from e

        if not isinstance(parsed, dict):
            raise ValueError(f"JSON payload must be an object, got {type(parsed).__name__}")

        required_fields = {"schema_version", "symbol", "price", "currency", "timestamp", "source"}
        missing = required_fields - set(parsed.keys())
        if missing:
            raise ValueError(f"Missing required fields: {sorted(missing)}")

        # Validate types and values
        raw_version = parsed["schema_version"]
        if isinstance(raw_version, bool) or not isinstance(raw_version, int):
            raise ValueError(f"schema_version must be an int, got {type(raw_version).__name__}")

        raw_symbol = parsed["symbol"]
        if not isinstance(raw_symbol, str):
            raise ValueError(f"symbol must be a string, got {type(raw_symbol).__name__}")

        raw_price = parsed["price"]
        if isinstance(raw_price, bool) or not isinstance(raw_price, (int, float)):
            raise ValueError(f"price must be a number, got {type(raw_price).__name__}")
        if not math.isfinite(raw_price) or raw_price <= 0:
            raise ValueError(f"price must be a finite positive number, got {raw_price}")

        raw_currency = parsed["currency"]
        if not isinstance(raw_currency, str):
            raise ValueError(f"currency must be a string, got {type(raw_currency).__name__}")

        raw_source = parsed["source"]
        if not isinstance(raw_source, str):
            raise ValueError(f"source must be a string, got {type(raw_source).__name__}")

        raw_ts = parsed["timestamp"]
        if not isinstance(raw_ts, str):
            raise ValueError(f"timestamp must be an ISO 8601 string, got {type(raw_ts).__name__}")

        # Parse ISO timestamp
        try:
            # Handle trailing 'Z' if present for datetime.fromisoformat
            clean_ts = raw_ts.replace("Z", "+00:00") if raw_ts.endswith("Z") else raw_ts
            dt = datetime.fromisoformat(clean_ts)
        except Exception as e:
            raise ValueError(f"Failed to parse timestamp '{raw_ts}': {e}") from e

        if dt.tzinfo is None or dt.utcoffset() is None:
            raise ValueError(f"Timestamp '{raw_ts}' is naive (missing timezone offset)")

        # Convert to UTC
        utc_dt = dt.astimezone(timezone.utc)

        return cls(
            schema_version=raw_version,
            symbol=raw_symbol,
            price=float(raw_price),
            currency=raw_currency,
            timestamp=utc_dt,
            source=raw_source,
        )
