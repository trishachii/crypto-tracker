"""Kafka producer wrapper and publishing logic."""

from __future__ import annotations

import logging
from typing import Any

import confluent_kafka

from crypto_tracker.schema import PriceEvent

logger = logging.getLogger(__name__)


def _delivery_callback(err: confluent_kafka.KafkaError | None, msg: confluent_kafka.Message) -> None:
    """Delivery callback to log Kafka publishing failures."""
    if err is not None:
        logger.error(
            "Kafka message delivery failed for topic=%s partition=%s key=%s: %s",
            msg.topic() if msg else "unknown",
            msg.partition() if msg else "unknown",
            msg.key() if msg else "unknown",
            err,
        )
    else:
        logger.debug(
            "Delivered message to topic=%s partition=%s offset=%s key=%s",
            msg.topic(),
            msg.partition(),
            msg.offset(),
            msg.key(),
        )


class PricePublisher:
    """Publishes PriceEvent messages to a Kafka topic."""

    def __init__(
        self,
        bootstrap_servers: str,
        producer: confluent_kafka.Producer | None = None,
        extra_config: dict[str, Any] | None = None,
    ) -> None:
        if producer is not None:
            self._producer = producer
        else:
            config: dict[str, Any] = {
                "bootstrap.servers": bootstrap_servers,
                "acks": "all",
                "enable.idempotence": True,
                "linger.ms": 50,
                "message.timeout.ms": 30000,
            }
            if extra_config:
                config.update(extra_config)
            self._producer = confluent_kafka.Producer(config)

    def publish(self, event: PriceEvent, topic: str) -> None:
        """Publish a PriceEvent to the specified Kafka topic."""
        key = event.symbol.encode("utf-8")
        value = event.to_json().encode("utf-8")

        try:
            self._producer.produce(
                topic=topic,
                key=key,
                value=value,
                on_delivery=_delivery_callback,
            )
        except BufferError:
            logger.warning("Kafka producer buffer full, polling and retrying produce...")
            self._producer.poll(1.0)
            try:
                self._producer.produce(
                    topic=topic,
                    key=key,
                    value=value,
                    on_delivery=_delivery_callback,
                )
            except BufferError as e:
                logger.error("Failed to produce message after buffer drain: %s", e)
                raise

        # Poll immediately with 0 timeout to serve delivery callbacks
        self._producer.poll(0)

    def flush(self, timeout: float = 10.0) -> int:
        """Flush pending messages. Returns number of messages still unflushed."""
        return self._producer.flush(timeout)

    def close(self, timeout: float = 10.0) -> None:
        """Cleanly flush and close the publisher."""
        unflushed = self.flush(timeout)
        if unflushed > 0:
            logger.warning("Publisher closed with %d unflushed messages", unflushed)

    def __enter__(self) -> PricePublisher:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()
