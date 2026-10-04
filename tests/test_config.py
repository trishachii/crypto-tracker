"""Unit tests for configuration loading and validation."""

import pathlib
import pytest

from crypto_tracker.config import Settings, load_settings


def test_default_settings():
    settings = load_settings({})
    assert settings.KAFKA_BOOTSTRAP_SERVERS == "localhost:9092"
    assert settings.KAFKA_TOPIC == "crypto-prices"
    assert settings.SYMBOLS == ("BTCUSDT", "ETHUSDT", "SOLUSDT")
    assert settings.POLL_INTERVAL_SECONDS == 5.0
    assert settings.BINANCE_BASE_URL == "https://api.binance.com"
    assert settings.HTTP_TIMEOUT_SECONDS == 5.0
    assert settings.SIMULATE is False
    assert settings.SIM_CRASH_AFTER_TICKS == 20
    assert settings.SIM_SPIKE_AFTER_TICKS == 60
    assert settings.CONSUMER_GROUP_ID == "crypto-alert-detector"
    assert settings.WINDOW_SECONDS == 300
    assert settings.DROP_THRESHOLD_PCT == 5.0
    assert settings.SPIKE_THRESHOLD_PCT == 5.0
    assert settings.ALERT_COOLDOWN_SECONDS == 300
    assert settings.ALERT_LOG_PATH == pathlib.Path("alerts.log")
    assert settings.ALERT_EMAIL_TO == "alerts@example.com"
    assert settings.LOG_LEVEL == "INFO"


def test_custom_environment_settings():
    env = {
        "KAFKA_BOOTSTRAP_SERVERS": "kafka-prod:9092",
        "KAFKA_TOPIC": "live-crypto",
        "SYMBOLS": "bnbusdt, btcusdt , ETHUSDT ",
        "POLL_INTERVAL_SECONDS": "2.5",
        "BINANCE_BASE_URL": "https://data-api.binance.vision",
        "HTTP_TIMEOUT_SECONDS": "10",
        "SIMULATE": "yes",
        "SIM_CRASH_AFTER_TICKS": "15",
        "SIM_SPIKE_AFTER_TICKS": "45",
        "CONSUMER_GROUP_ID": "custom-group",
        "WINDOW_SECONDS": "120",
        "DROP_THRESHOLD_PCT": "3.5",
        "SPIKE_THRESHOLD_PCT": "4.0",
        "ALERT_COOLDOWN_SECONDS": "60",
        "ALERT_LOG_PATH": "custom_alerts.log",
        "ALERT_EMAIL_TO": "trading-desk@firm.com",
        "LOG_LEVEL": "debug",
    }
    settings = load_settings(env)
    assert settings.KAFKA_BOOTSTRAP_SERVERS == "kafka-prod:9092"
    assert settings.KAFKA_TOPIC == "live-crypto"
    assert settings.SYMBOLS == ("BNBUSDT", "BTCUSDT", "ETHUSDT")
    assert settings.POLL_INTERVAL_SECONDS == 2.5
    assert settings.BINANCE_BASE_URL == "https://data-api.binance.vision"
    assert settings.HTTP_TIMEOUT_SECONDS == 10.0
    assert settings.SIMULATE is True
    assert settings.SIM_CRASH_AFTER_TICKS == 15
    assert settings.SIM_SPIKE_AFTER_TICKS == 45
    assert settings.CONSUMER_GROUP_ID == "custom-group"
    assert settings.WINDOW_SECONDS == 120
    assert settings.DROP_THRESHOLD_PCT == 3.5
    assert settings.SPIKE_THRESHOLD_PCT == 4.0
    assert settings.ALERT_COOLDOWN_SECONDS == 60
    assert settings.ALERT_LOG_PATH == pathlib.Path("custom_alerts.log")
    assert settings.ALERT_EMAIL_TO == "trading-desk@firm.com"
    assert settings.LOG_LEVEL == "DEBUG"


@pytest.mark.parametrize("val,expected", [
    ("true", True),
    ("TRUE", True),
    ("1", True),
    ("yes", True),
    ("YES", True),
    ("on", True),
    ("ON", True),
    ("false", False),
    ("FALSE", False),
    ("0", False),
    ("no", False),
    ("NO", False),
    ("off", False),
    ("OFF", False),
])
def test_simulate_boolean_parsing(val, expected):
    settings = load_settings({"SIMULATE": val})
    assert settings.SIMULATE is expected


def test_simulate_invalid_value():
    with pytest.raises(ValueError, match="Invalid boolean value for SIMULATE: 'maybe'"):
        load_settings({"SIMULATE": "maybe"})


def test_symbols_parsing_deduplication_and_ordering():
    settings = load_settings({"SYMBOLS": "  btcUSDT , ETHusdt, btcusdt, solusdt , , ethusdt  "})
    assert settings.SYMBOLS == ("BTCUSDT", "ETHUSDT", "SOLUSDT")


def test_symbols_empty_rejected():
    with pytest.raises(ValueError, match="SYMBOLS cannot be empty"):
        load_settings({"SYMBOLS": " , , "})


@pytest.mark.parametrize("env_key,bad_val", [
    ("POLL_INTERVAL_SECONDS", "0"),
    ("POLL_INTERVAL_SECONDS", "-1"),
    ("HTTP_TIMEOUT_SECONDS", "0"),
    ("WINDOW_SECONDS", "0"),
    ("DROP_THRESHOLD_PCT", "0"),
    ("DROP_THRESHOLD_PCT", "-2.5"),
    ("SPIKE_THRESHOLD_PCT", "0"),
    ("SPIKE_THRESHOLD_PCT", "-1"),
    ("ALERT_COOLDOWN_SECONDS", "-1"),
    ("SIM_CRASH_AFTER_TICKS", "0"),
    ("SIM_SPIKE_AFTER_TICKS", "-5"),
    ("ALERT_EMAIL_TO", "  "),
    ("LOG_LEVEL", "TRACE"),
    ("KAFKA_BOOTSTRAP_SERVERS", "   "),
    ("KAFKA_TOPIC", ""),
    ("CONSUMER_GROUP_ID", "   "),
    ("BINANCE_BASE_URL", ""),
])
def test_invalid_settings_values_rejected(env_key, bad_val):
    with pytest.raises(ValueError):
        load_settings({env_key: bad_val})
