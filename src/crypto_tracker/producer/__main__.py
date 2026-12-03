"""Entrypoint for the price producer service."""

from __future__ import annotations

import logging
import signal
import sys
import threading
import time
from collections.abc import Callable, Sequence
from datetime import datetime, timezone

from crypto_tracker.config import Settings, get_settings
from crypto_tracker.logging_setup import setup_logging
from crypto_tracker.producer.binance_client import (
    BinanceClient,
    BinanceClientError,
    BinanceRateLimitError,
    calculate_backoff,
)
from crypto_tracker.producer.binance_ws import BinanceWebSocketClient
from crypto_tracker.producer.publisher import PricePublisher
from crypto_tracker.schema import PriceEvent

logger = logging.getLogger("crypto_tracker.producer")


def run_producer_loop(
    settings: Settings,
    get_prices: Callable[[Sequence[str]], dict[str, float]],
    publisher: PricePublisher,
    shutdown_event: threading.Event,
    source: str = "binance",
) -> None:
    """Run the continuous price polling and publishing loop."""
    poll_interval = settings.POLL_INTERVAL_SECONDS
    symbols = settings.SYMBOLS
    topic = settings.KAFKA_TOPIC

    logger.info(
        "Starting producer loop (source=%s) for symbols=%s, poll_interval=%.1fs, topic=%s",
        source,
        symbols,
        poll_interval,
        topic,
    )

    error_attempt = 0
    next_tick = time.monotonic()

    while not shutdown_event.is_set():
        fetch_time = datetime.now(timezone.utc)
        retry_after: float | None = None
        had_error = False

        try:
            prices = get_prices(symbols)
            for symbol, price in prices.items():
                event = PriceEvent(
                    schema_version=1,
                    symbol=symbol,
                    price=price,
                    currency="USDT",
                    timestamp=fetch_time,
                    source=source,
                )
                publisher.publish(event, topic=topic)
                logger.debug("Published price event: %s = %.4f (source=%s)", symbol, price, source)

            error_attempt = 0

        except BinanceRateLimitError as e:
            had_error = True
            retry_after = e.retry_after
            logger.warning("Rate limit error fetching prices (attempt %d): %s", error_attempt + 1, e)
        except BinanceClientError as e:
            had_error = True
            logger.warning("Error fetching prices from Binance (attempt %d): %s", error_attempt + 1, e)
        except Exception as e:
            had_error = True
            logger.exception("Unexpected error in producer loop (attempt %d): %s", error_attempt + 1, e)

        if had_error:
            error_attempt += 1
            delay = calculate_backoff(error_attempt, retry_after=retry_after)
            logger.info("Backing off for %.2fs before next poll attempt", delay)
            shutdown_event.wait(delay)
            next_tick = time.monotonic() + poll_interval
        else:
            # Maintain regular tick cadence without drift
            next_tick += poll_interval
            sleep_duration = max(0.0, next_tick - time.monotonic())
            if shutdown_event.wait(sleep_duration):
                break

    logger.info("Shutting down producer loop, flushing pending messages...")
    unflushed = publisher.flush(timeout=10.0)
    if unflushed > 0:
        logger.warning("Producer exited with %d unflushed messages", unflushed)
    else:
        logger.info("Producer flushed all messages and stopped cleanly.")


def run_websocket_producer_loop(
    settings: Settings,
    ws_client: BinanceWebSocketClient,
    rest_client: BinanceClient,
    publisher: PricePublisher,
    shutdown_event: threading.Event,
) -> None:
    """Run real-time WebSocket ingestion with automatic REST fallback watchdog."""
    logger.info("Starting Binance WebSocket producer stream for symbols=%s", settings.SYMBOLS)
    ws_client.start()
    last_tick_time = {s: time.monotonic() for s in settings.SYMBOLS}

    try:
        while not shutdown_event.is_set():
            if shutdown_event.wait(timeout=settings.POLL_INTERVAL_SECONDS):
                break

            # Watchdog check: if WS disconnected or hasn't received ticks, fallback to REST
            now = time.monotonic()
            latest = ws_client.get_latest_prices()
            stale_symbols = [
                s for s in settings.SYMBOLS
                if s not in latest or (now - last_tick_time.get(s, 0) > settings.POLL_INTERVAL_SECONDS * 3)
            ]

            if stale_symbols and not ws_client.is_connected:
                logger.warning("WebSocket inactive; falling back to REST poll for %s", stale_symbols)
                try:
                    prices = rest_client.fetch_prices(stale_symbols)
                    fetch_time = datetime.now(timezone.utc)
                    for symbol, price in prices.items():
                        last_tick_time[symbol] = now
                        event = PriceEvent(
                            schema_version=1,
                            symbol=symbol,
                            price=price,
                            currency="USDT",
                            timestamp=fetch_time,
                            source="binance-rest-fallback",
                        )
                        publisher.publish(event, topic=settings.KAFKA_TOPIC)
                except Exception as e:
                    logger.warning("REST fallback poll encountered error: %s", e)
    finally:
        logger.info("Stopping Binance WebSocket client...")
        ws_client.stop()
        logger.info("Flushing pending messages...")
        publisher.flush(timeout=10.0)


def main() -> None:
    """Producer process main entrypoint."""
    settings = get_settings()
    setup_logging(settings.LOG_LEVEL)

    shutdown_event = threading.Event()

    def _handle_signal(signum: int, frame: object) -> None:
        signame = signal.Signals(signum).name if hasattr(signal, "Signals") else str(signum)
        logger.info("Received signal %s (%d), initiating graceful shutdown...", signame, signum)
        shutdown_event.set()

    # Register OS signal handlers
    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)
    if hasattr(signal, "SIGBREAK"):  # Available on Windows
        signal.signal(signal.SIGBREAK, _handle_signal)

    publisher = PricePublisher(bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS)

    if settings.SIMULATE:
        from crypto_tracker.producer.simulator import Simulator

        logger.info("Running in SIMULATION mode")
        sim = Simulator(
            crash_after_ticks=settings.SIM_CRASH_AFTER_TICKS,
            spike_after_ticks=settings.SIM_SPIKE_AFTER_TICKS,
        )
        get_prices = sim.tick
        source = "simulator"
        client = None

        try:
            run_producer_loop(
                settings=settings,
                get_prices=get_prices,
                publisher=publisher,
                shutdown_event=shutdown_event,
                source=source,
            )
        finally:
            publisher.close()

    elif settings.USE_WEBSOCKET:
        logger.info("Running in LIVE mode (Binance WebSocket with REST fallback)")
        client = BinanceClient(
            base_url=settings.BINANCE_BASE_URL,
            timeout=settings.HTTP_TIMEOUT_SECONDS,
        )

        def _on_price(symbol: str, price: float, ts: datetime) -> None:
            event = PriceEvent(
                schema_version=1,
                symbol=symbol,
                price=price,
                currency="USDT",
                timestamp=ts,
                source="binance-ws",
            )
            publisher.publish(event, topic=settings.KAFKA_TOPIC)
            logger.debug("Published WS price event: %s = %.4f", symbol, price)

        ws_client = BinanceWebSocketClient(
            symbols=settings.SYMBOLS,
            on_price=_on_price,
        )

        try:
            run_websocket_producer_loop(
                settings=settings,
                ws_client=ws_client,
                rest_client=client,
                publisher=publisher,
                shutdown_event=shutdown_event,
            )
        finally:
            client.close()
            publisher.close()

    else:
        logger.info("Running in LIVE mode (Binance REST API)")
        client = BinanceClient(
            base_url=settings.BINANCE_BASE_URL,
            timeout=settings.HTTP_TIMEOUT_SECONDS,
        )
        get_prices = client.fetch_prices
        source = "binance"

        try:
            run_producer_loop(
                settings=settings,
                get_prices=get_prices,
                publisher=publisher,
                shutdown_event=shutdown_event,
                source=source,
            )
        finally:
            client.close()
            publisher.close()


if __name__ == "__main__":
    main()
