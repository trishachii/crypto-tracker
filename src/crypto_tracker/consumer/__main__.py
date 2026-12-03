"""Entrypoint for the price consumer and alert detector service."""

from __future__ import annotations

import logging
import signal
import sys
import threading
from typing import Any

import confluent_kafka

from crypto_tracker.config import Settings, get_settings
from crypto_tracker.consumer.alerts import AlertDispatcher, AlertSender
from crypto_tracker.consumer.detector import Detector
from crypto_tracker.logging_setup import setup_logging
from crypto_tracker.schema import PriceEvent

logger = logging.getLogger("crypto_tracker.consumer")


def handle_message(
    msg_value: bytes | str | None,
    detector: Detector,
    dispatcher: AlertSender,
) -> bool:
    """Process a single Kafka message value.

    Decodes JSON, evaluates sliding window detector, and dispatches alerts.
    Returns True if the message offset should be committed, False if message
    processing should be retried. Malformed messages and dispatch failures log
    errors and return True to avoid stream blockage.
    """
    if msg_value is None:
        logger.warning("Received message with None value; skipping.")
        return True

    # 1. Decode & validate schema
    try:
        event = PriceEvent.from_json(msg_value)
    except ValueError as e:
        logger.warning("Malformed message received, skipping: %s (payload: %r)", e, msg_value)
        return True

    logger.debug(
        "Processing price event: symbol=%s, price=%.4f, timestamp=%s, source=%s",
        event.symbol,
        event.price,
        event.timestamp.isoformat(),
        event.source,
    )

    # 2. Process through sliding-window detector
    alerts = detector.process(event)

    # 3. Dispatch alerts if any triggered
    for alert in alerts:
        try:
            dispatcher.send(alert)
        except Exception as e:
            logger.error("Failed to dispatch alert for %s: %s", alert.symbol, e, exc_info=True)

    return True


def run_consumer_loop(
    consumer: confluent_kafka.Consumer,
    detector: Detector,
    dispatcher: AlertSender,
    topic: str,
    shutdown_event: threading.Event,
) -> int:
    """Run the Kafka consumer polling and dispatch loop. Returns exit code (0 for success)."""
    logger.info("Subscribing to topic: %s", topic)
    consumer.subscribe([topic])

    try:
        while not shutdown_event.is_set():
            msg = consumer.poll(timeout=1.0)
            if msg is None:
                continue

            err = msg.error()
            if err is not None:
                if err.code() == confluent_kafka.KafkaError._PARTITION_EOF:
                    # Reached end of partition; normal polling behavior
                    continue
                if err.is_fatal():
                    logger.critical("Fatal Kafka consumer error: %s", err)
                    return 1
                logger.warning("Transient Kafka consumer error: %s", err)
                continue

            should_commit = handle_message(msg.value(), detector, dispatcher)
            if should_commit:
                try:
                    consumer.commit(message=msg, asynchronous=False)
                except Exception as e:
                    logger.error("Failed to commit offset for topic=%s partition=%s: %s", msg.topic(), msg.partition(), e)

        return 0

    finally:
        logger.info("Closing Kafka consumer and leaving group...")
        try:
            consumer.close()
        except Exception as e:
            logger.error("Error closing Kafka consumer: %s", e)


def main() -> None:
    """Consumer process main entrypoint."""
    settings = get_settings()
    setup_logging(settings.LOG_LEVEL)

    shutdown_event = threading.Event()

    def _handle_signal(signum: int, frame: object) -> None:
        signame = signal.Signals(signum).name if hasattr(signal, "Signals") else str(signum)
        logger.info("Received signal %s (%d), initiating graceful shutdown...", signame, signum)
        shutdown_event.set()

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, _handle_signal)

    detector = Detector(
        window_seconds=settings.WINDOW_SECONDS,
        drop_pct=settings.DROP_THRESHOLD_PCT,
        spike_pct=settings.SPIKE_THRESHOLD_PCT,
        cooldown_seconds=settings.ALERT_COOLDOWN_SECONDS,
    )

    dispatcher = AlertDispatcher(
        log_path=settings.ALERT_LOG_PATH,
        email_to=settings.ALERT_EMAIL_TO,
    )

    conf = {
        "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,
        "group.id": settings.CONSUMER_GROUP_ID,
        "enable.auto.commit": False,
        "auto.offset.reset": "latest",
    }
    consumer = confluent_kafka.Consumer(conf)

    exit_code = run_consumer_loop(
        consumer=consumer,
        detector=detector,
        dispatcher=dispatcher,
        topic=settings.KAFKA_TOPIC,
        shutdown_event=shutdown_event,
    )

    if exit_code != 0:
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
