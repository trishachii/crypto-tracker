"""Unit tests for consumer per-message handler."""

import logging
from datetime import datetime, timezone
from unittest.mock import MagicMock
import pytest

from crypto_tracker.consumer.__main__ import handle_message
from crypto_tracker.consumer.alerts import Alert
from crypto_tracker.consumer.detector import Detector


def test_handle_message_valid_payload():
    detector = MagicMock(spec=Detector)
    dispatcher = MagicMock()
    detector.process.return_value = []

    payload = b'{"schema_version":1,"symbol":"BTCUSDT","price":67000.0,"currency":"USDT","timestamp":"2026-10-04T12:00:00Z","source":"binance"}'
    should_commit = handle_message(payload, detector, dispatcher)

    assert should_commit is True
    assert detector.process.call_count == 1
    event = detector.process.call_args[0][0]
    assert event.symbol == "BTCUSDT"
    assert event.price == 67000.0
    assert dispatcher.send.call_count == 0


def test_handle_message_with_triggered_alert():
    detector = MagicMock(spec=Detector)
    dispatcher = MagicMock()
    mock_alert = Alert(
        symbol="BTCUSDT",
        direction="DROP",
        change_pct=-5.5,
        window_high=68000.0,
        window_low=64260.0,
        current_price=64260.0,
        timestamp=datetime(2026, 10, 4, 12, 0, 0, tzinfo=timezone.utc),
        window_seconds=300,
    )
    detector.process.return_value = [mock_alert]

    payload = b'{"schema_version":1,"symbol":"BTCUSDT","price":64260.0,"currency":"USDT","timestamp":"2026-10-04T12:00:00Z","source":"binance"}'
    should_commit = handle_message(payload, detector, dispatcher)

    assert should_commit is True
    dispatcher.send.assert_called_once_with(mock_alert)


def test_handle_message_malformed_json(caplog):
    detector = MagicMock(spec=Detector)
    dispatcher = MagicMock()

    with caplog.at_level(logging.WARNING):
        should_commit = handle_message(b'{"bad_json": true', detector, dispatcher)

    assert should_commit is True
    assert "Malformed message received" in caplog.text
    assert detector.process.call_count == 0


def test_handle_message_none_value(caplog):
    detector = MagicMock(spec=Detector)
    dispatcher = MagicMock()

    with caplog.at_level(logging.WARNING):
        should_commit = handle_message(None, detector, dispatcher)

    assert should_commit is True
    assert "Received message with None value" in caplog.text
    assert detector.process.call_count == 0


def test_handle_message_dispatcher_exception_still_commits(caplog):
    detector = MagicMock(spec=Detector)
    dispatcher = MagicMock()
    mock_alert = Alert(
        symbol="BTCUSDT",
        direction="DROP",
        change_pct=-6.0,
        window_high=68000.0,
        window_low=63920.0,
        current_price=63920.0,
        timestamp=datetime(2026, 10, 4, 12, 0, 0, tzinfo=timezone.utc),
        window_seconds=300,
    )
    detector.process.return_value = [mock_alert]
    dispatcher.send.side_effect = IOError("Disk full")

    payload = b'{"schema_version":1,"symbol":"BTCUSDT","price":63920.0,"currency":"USDT","timestamp":"2026-10-04T12:00:00Z","source":"binance"}'

    with caplog.at_level(logging.ERROR):
        should_commit = handle_message(payload, detector, dispatcher)

    # Must still return True to commit and not stall stream
    assert should_commit is True
    assert "Failed to dispatch alert for BTCUSDT" in caplog.text
