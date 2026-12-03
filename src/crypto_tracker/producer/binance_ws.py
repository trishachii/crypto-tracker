"""Binance public WebSocket stream client with automatic reconnection."""

from __future__ import annotations

import asyncio
import json
import logging
import threading
import time
from collections.abc import Callable, Sequence
from datetime import datetime, timezone
from typing import Any

import websockets

logger = logging.getLogger(__name__)

BINANCE_WS_URL = "wss://stream.binance.com:9443/stream"


class BinanceWebSocketClient:
    """Manages real-time ticker stream from Binance via WebSocket.

    Runs in a dedicated background thread with its own asyncio event loop.
    Emits prices through an on_price(symbol: str, price: float, timestamp: datetime) callback.
    Automatically reconnects on disconnects or network errors with exponential backoff.
    """

    def __init__(
        self,
        symbols: Sequence[str],
        on_price: Callable[[str, float, datetime], None],
        base_ws_url: str = BINANCE_WS_URL,
    ) -> None:
        self.symbols = [s.strip().upper() for s in symbols if s.strip()]
        self.on_price = on_price
        self.base_ws_url = base_ws_url
        self._shutdown_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._connected = threading.Event()
        self._latest_prices: dict[str, float] = {}
        self._lock = threading.Lock()

    @property
    def is_connected(self) -> bool:
        """Return True if WebSocket is actively connected and streaming."""
        return self._connected.is_set()

    def get_latest_prices(self) -> dict[str, float]:
        """Thread-safe snapshot of the latest received prices."""
        with self._lock:
            return dict(self._latest_prices)

    def _build_stream_url(self) -> str:
        streams = "/".join(f"{s.lower()}@ticker" for s in self.symbols)
        return f"{self.base_ws_url}?streams={streams}"

    async def _stream_loop(self) -> None:
        url = self._build_stream_url()
        backoff = 1.0

        while not self._shutdown_event.is_set():
            logger.info("Connecting to Binance WebSocket stream: %s", url)
            try:
                async with websockets.connect(
                    url,
                    ping_interval=20,
                    ping_timeout=10,
                    close_timeout=5,
                ) as ws:
                    self._connected.set()
                    backoff = 1.0
                    logger.info("Binance WebSocket connected for symbols: %s", self.symbols)

                    while not self._shutdown_event.is_set():
                        try:
                            msg = await asyncio.wait_for(ws.recv(), timeout=10.0)
                        except asyncio.TimeoutError:
                            # Periodic heartbeat check; continue loop
                            continue

                        payload = json.loads(msg)
                        data = payload.get("data")
                        if not isinstance(data, dict):
                            continue

                        symbol = data.get("s")
                        raw_price = data.get("c")
                        event_time_ms = data.get("E")

                        if symbol and raw_price is not None:
                            try:
                                price_float = float(raw_price)
                                if event_time_ms:
                                    ts = datetime.fromtimestamp(event_time_ms / 1000.0, tz=timezone.utc)
                                else:
                                    ts = datetime.now(timezone.utc)

                                with self._lock:
                                    self._latest_prices[symbol] = price_float

                                self.on_price(symbol, price_float, ts)
                            except (ValueError, TypeError) as e:
                                logger.debug("Failed to parse ticker payload: %s", e)

            except Exception as e:
                self._connected.clear()
                if self._shutdown_event.is_set():
                    break
                logger.warning("Binance WebSocket disconnected: %s. Reconnecting in %.1fs...", e, backoff)
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2.0, 30.0)

        self._connected.clear()

    def _run_event_loop(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self._stream_loop())
        finally:
            loop.close()

    def start(self) -> None:
        """Start the background WebSocket thread."""
        if self._thread is not None and self._thread.is_alive():
            return
        self._shutdown_event.clear()
        self._thread = threading.Thread(target=self._run_event_loop, name="BinanceWSClient", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 3.0) -> None:
        """Signal the WebSocket thread to stop and wait for it."""
        self._shutdown_event.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout)
