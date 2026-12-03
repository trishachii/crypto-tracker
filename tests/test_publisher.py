"""Unit tests for PricePublisher."""

from datetime import datetime, timezone
from unittest.mock import MagicMock
import pytest

from crypto_tracker.producer.publisher import PricePublisher
from crypto_tracker.schema import PriceEvent


def test_publisher_produce_success():
    mock_producer = MagicMock()
    publisher = PricePublisher(bootstrap_servers="localhost:9092", producer=mock_producer)

    event = PriceEvent(
        schema_version=1,
        symbol="BTCUSDT",
        price=65000.0,
        currency="USDT",
        timestamp=datetime(2026, 10, 4, 12, 0, 0, tzinfo=timezone.utc),
        source="binance",
    )
    publisher.publish(event, topic="crypto-prices")

    assert mock_producer.produce.call_count == 1
    call_args = mock_producer.produce.call_args[1]
    assert call_args["topic"] == "crypto-prices"
    assert call_args["key"] == b"BTCUSDT"
    assert b"BTCUSDT" in call_args["value"]
    mock_producer.poll.assert_called_once_with(0)


def test_publisher_buffer_error_retry():
    mock_producer = MagicMock()
    # First call raises BufferError, second succeeds
    mock_producer.produce.side_effect = [BufferError("Local queue full"), None]
    publisher = PricePublisher(bootstrap_servers="localhost:9092", producer=mock_producer)

    event = PriceEvent(
        schema_version=1,
        symbol="ETHUSDT",
        price=2500.0,
        currency="USDT",
        timestamp=datetime(2026, 10, 4, 12, 0, 0, tzinfo=timezone.utc),
        source="binance",
    )
    publisher.publish(event, topic="crypto-prices")

    assert mock_producer.produce.call_count == 2
    mock_producer.poll.assert_any_call(1.0)
    mock_producer.poll.assert_any_call(0)


def test_publisher_buffer_error_failure():
    mock_producer = MagicMock()
    # Always raises BufferError
    mock_producer.produce.side_effect = BufferError("Local queue full")
    publisher = PricePublisher(bootstrap_servers="localhost:9092", producer=mock_producer)

    event = PriceEvent(
        schema_version=1,
        symbol="SOLUSDT",
        price=150.0,
        currency="USDT",
        timestamp=datetime(2026, 10, 4, 12, 0, 0, tzinfo=timezone.utc),
        source="binance",
    )
    with pytest.raises(BufferError):
        publisher.publish(event, topic="crypto-prices")


def test_publisher_flush_and_context_manager():
    mock_producer = MagicMock()
    mock_producer.flush.return_value = 0

    with PricePublisher(bootstrap_servers="localhost:9092", producer=mock_producer) as pub:
        pub.flush(5.0)

    assert mock_producer.flush.call_count >= 1
