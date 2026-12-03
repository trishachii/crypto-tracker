"""Binance public REST API client with retry and backoff logic."""

from __future__ import annotations

import json
import logging
import math
import random
from collections.abc import Sequence
from typing import Any

import requests

logger = logging.getLogger(__name__)

DEFAULT_USER_AGENT = "CryptoTracker/0.1.0 (https://github.com/crypto-tracker)"


class BinanceClientError(Exception):
    """Base exception for Binance client errors."""


class BinanceConnectionError(BinanceClientError):
    """Network connection error or timeout."""


class BinanceRateLimitError(BinanceClientError):
    """HTTP 429 or 418 rate limiting."""

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class BinanceHTTPError(BinanceClientError):
    """Non-200 HTTP response other than rate limits."""

    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


class BinanceResponseError(BinanceClientError):
    """Malformed JSON response or unexpected schema from Binance."""


def calculate_backoff(
    attempt: int,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    jitter: float = 0.1,
    retry_after: float | None = None,
    max_retry_after: float = 300.0,
) -> float:
    """Calculate backoff duration in seconds.

    If retry_after is provided, honors it capped at max_retry_after.
    Otherwise applies exponential backoff (base * 2^attempt) capped at max_delay
    with a small uniform random jitter (+-jitter fraction).
    """
    if retry_after is not None and retry_after > 0:
        return min(float(retry_after), max_retry_after)

    attempt = max(0, attempt)
    raw_delay = min(base_delay * (2 ** attempt), max_delay)
    # Apply jitter: +- (raw_delay * jitter * random_factor)
    jitter_offset = raw_delay * jitter * (random.uniform(-1.0, 1.0))
    return max(0.0, raw_delay + jitter_offset)


class BinanceClient:
    """HTTP client for Binance public ticker endpoints."""

    def __init__(
        self,
        base_url: str = "https://api.binance.com",
        timeout: float = 5.0,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = session or requests.Session()
        self._session.headers.update({"User-Agent": DEFAULT_USER_AGENT})

    def fetch_prices(self, symbols: Sequence[str]) -> dict[str, float]:
        """Fetch current prices for the given symbols in a single request.

        Calls GET /api/v3/ticker/price?symbols=["BTCUSDT","ETHUSDT","SOLUSDT"]

        Returns a dictionary mapping {symbol: float_price}.
        Raises typed BinanceClientError subclasses on failure.
        """
        if not symbols:
            return {}

        endpoint = f"{self.base_url}/api/v3/ticker/price"
        symbols_param = json.dumps(list(symbols), separators=(",", ":"))

        try:
            response = self._session.get(
                endpoint,
                params={"symbols": symbols_param},
                timeout=self.timeout,
            )
        except requests.Timeout as e:
            raise BinanceConnectionError(f"Binance request timed out after {self.timeout}s: {e}") from e
        except requests.RequestException as e:
            raise BinanceConnectionError(f"Network error connecting to Binance: {e}") from e

        # Handle rate limiting (429 / 418)
        if response.status_code in (418, 429):
            retry_after: float | None = None
            raw_retry = response.headers.get("Retry-After")
            if raw_retry:
                try:
                    retry_after = float(raw_retry)
                except ValueError:
                    retry_after = None
            raise BinanceRateLimitError(
                f"Binance rate limit hit (HTTP {response.status_code}): {response.text}",
                retry_after=retry_after,
            )

        # Handle other HTTP errors
        if response.status_code != 200:
            raise BinanceHTTPError(
                f"Binance returned HTTP {response.status_code}: {response.text}",
                status_code=response.status_code,
            )

        # Parse JSON
        try:
            data = response.json()
        except Exception as e:
            raise BinanceResponseError(f"Failed to decode Binance JSON response: {e}") from e

        if not isinstance(data, list):
            raise BinanceResponseError(f"Expected JSON array from Binance, got {type(data).__name__}")

        prices: dict[str, float] = {}
        for item in data:
            if not isinstance(item, dict):
                raise BinanceResponseError(f"Expected ticker object in list, got {type(item).__name__}")
            symbol = item.get("symbol")
            raw_price = item.get("price")
            if not isinstance(symbol, str) or raw_price is None:
                raise BinanceResponseError(f"Ticker item missing 'symbol' or 'price': {item}")
            try:
                price_float = float(raw_price)
            except (ValueError, TypeError) as e:
                raise BinanceResponseError(f"Invalid price value '{raw_price}' for symbol '{symbol}': {e}") from e

            if not math.isfinite(price_float) or price_float <= 0:
                raise BinanceResponseError(f"Price for '{symbol}' must be a finite positive number, got {price_float}")

            prices[symbol] = price_float

        # Verify all requested symbols are present
        missing_symbols = set(symbols) - set(prices.keys())
        if missing_symbols:
            raise BinanceResponseError(f"Response missing requested symbols: {sorted(missing_symbols)}")

        return prices
