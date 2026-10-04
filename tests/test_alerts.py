"""Unit tests for AlertDispatcher and notification delivery."""

import logging
from datetime import datetime, timezone
import pytest

from crypto_tracker.consumer.alerts import Alert, AlertDispatcher


def test_alert_email_formatting():
    alert = Alert(
        symbol="BTCUSDT",
        direction="DROP",
        change_pct=-5.8,
        window_high=68000.0,
        window_low=64056.0,
        current_price=64056.0,
        timestamp=datetime(2026, 10, 4, 12, 30, 0, tzinfo=timezone.utc),
        window_seconds=300,
    )
    dispatcher = AlertDispatcher(email_to="alerts@example.com")
    to_addr, subject, body = dispatcher.format_email(alert)

    assert to_addr == "alerts@example.com"
    assert subject == "[ALERT] BTCUSDT DROP -5.8% in 5 min"
    assert "BTCUSDT" in body
    assert "DROP" in body
    assert "-5.80%" in body
    assert "64056.0000 USDT" in body


def test_dispatcher_send_and_file_append(tmp_path, caplog, capsys):
    log_file = tmp_path / "subdir" / "alerts.log"
    dispatcher = AlertDispatcher(log_path=log_file, email_to="crypto@example.com")

    alert = Alert(
        symbol="ETHUSDT",
        direction="SPIKE",
        change_pct=6.25,
        window_high=2600.0,
        window_low=2447.06,
        current_price=2600.0,
        timestamp=datetime(2026, 10, 4, 12, 35, 0, tzinfo=timezone.utc),
        window_seconds=120,
    )

    with caplog.at_level(logging.WARNING):
        dispatcher.send(alert)

    # Check warning log
    assert "ALERT [SPIKE] ETHUSDT +6.25%" in caplog.text

    # Check console print
    captured = capsys.readouterr()
    assert "MOCK EMAIL NOTIFICATION" in captured.out
    assert "[ALERT] ETHUSDT SPIKE +6.2% in 2 min" in captured.out

    # Check UTF-8 file append
    assert log_file.exists()
    file_content = log_file.read_text(encoding="utf-8")
    assert "To:      crypto@example.com" in file_content
    assert "[ALERT] ETHUSDT SPIKE +6.2% in 2 min" in file_content
    assert "ETHUSDT" in file_content
