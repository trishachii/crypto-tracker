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
    else:
        logger.info("Running in LIVE mode (Binance API)")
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
        if client is not None:
            client.close()
        publisher.close()


if __name__ == "__main__":
    main()
