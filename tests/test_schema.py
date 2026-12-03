"""Unit tests for PriceEvent schema serialization, deserialization, and validation."""

import math
from datetime import datetime, timezone, timedelta
import pytest

from crypto_tracker.schema import PriceEvent


def test_valid_round_trip():
    ts = datetime(2026, 10, 4, 12, 30, 5, 123000, tzinfo=timezone.utc)
    event = PriceEvent(
        schema_version=1,
        symbol="BTCUSDT",
        price=67250.12,
        currency="USDT",
        timestamp=ts,
        source="binance",
    )
    json_str = event.to_json()
    assert json_str == '{"schema_version":1,"symbol":"BTCUSDT","price":67250.12,"currency":"USDT","timestamp":"2026-10-04T12:30:05.123Z","source":"binance"}'

    parsed = PriceEvent.from_json(json_str)
    assert parsed == event
    assert parsed.timestamp.tzinfo == timezone.utc


def test_from_json_bytes_input():
    payload = b'{"schema_version":1,"symbol":"ETHUSDT","price":2450.5,"currency":"USDT","timestamp":"2026-10-04T12:30:05.000Z","source":"binance"}'
    parsed = PriceEvent.from_json(payload)
    assert parsed.symbol == "ETHUSDT"
    assert parsed.price == 2450.5
    assert parsed.source == "binance"


def test_extra_fields_ignored():
    payload = '{"schema_version":1,"symbol":"SOLUSDT","price":145.2,"currency":"USDT","timestamp":"2026-10-04T12:30:05Z","source":"simulator","extra_meta":"extra_value","id":12345}'
    parsed = PriceEvent.from_json(payload)
    assert parsed.symbol == "SOLUSDT"
    assert parsed.price == 145.2
    assert parsed.source == "simulator"


def test_timezone_offset_normalized_to_utc():
    # +05:30 offset corresponds to 07:00:05 UTC
    payload = '{"schema_version":1,"symbol":"BTCUSDT","price":60000.0,"currency":"USDT","timestamp":"2026-10-04T12:30:05+05:30","source":"binance"}'
    parsed = PriceEvent.from_json(payload)
    assert parsed.timestamp == datetime(2026, 10, 4, 7, 0, 5, tzinfo=timezone.utc)
    assert parsed.timestamp.tzinfo == timezone.utc


def test_naive_timestamp_rejected():
    payload = '{"schema_version":1,"symbol":"BTCUSDT","price":60000.0,"currency":"USDT","timestamp":"2026-10-04T12:30:05","source":"binance"}'
    with pytest.raises(ValueError, match="naive"):
        PriceEvent.from_json(payload)


def test_invalid_timestamp_string_rejected():
    payload = '{"schema_version":1,"symbol":"BTCUSDT","price":60000.0,"currency":"USDT","timestamp":"not-a-timestamp","source":"binance"}'
    with pytest.raises(ValueError, match="Failed to parse timestamp"):
        PriceEvent.from_json(payload)


@pytest.mark.parametrize("bad_price", [
    "123.45",       # string
    True,           # bool
    False,          # bool
    0,              # zero
    -10.5,          # negative
    float("nan"),   # NaN
    float("inf"),   # infinity
    float("-inf"),  # negative infinity
])
def test_invalid_prices_rejected(bad_price):
    ts = datetime(2026, 10, 4, 12, 0, 0, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="price"):
        PriceEvent(
            schema_version=1,
            symbol="BTCUSDT",
            price=bad_price,
            currency="USDT",
            timestamp=ts,
            source="binance",
        )


@pytest.mark.parametrize("bad_price_json", [
    '"123.45"',
    'true',
    'false',
    '0',
    '-50.0',
    'NaN',
    'Infinity',
    '-Infinity',
])
def test_invalid_prices_rejected_in_from_json(bad_price_json):
    payload = f'{{"schema_version":1,"symbol":"BTCUSDT","price":{bad_price_json},"currency":"USDT","timestamp":"2026-10-04T12:00:00Z","source":"binance"}}'
    with pytest.raises(ValueError):
        PriceEvent.from_json(payload)


def test_missing_fields_rejected():
    payload = '{"schema_version":1,"symbol":"BTCUSDT","price":50000.0,"currency":"USDT"}'
    with pytest.raises(ValueError, match="Missing required fields"):
        PriceEvent.from_json(payload)


def test_unsupported_schema_version_rejected():
    payload = '{"schema_version":2,"symbol":"BTCUSDT","price":50000.0,"currency":"USDT","timestamp":"2026-10-04T12:00:00Z","source":"binance"}'
    with pytest.raises(ValueError, match="Unsupported schema_version: 2"):
        PriceEvent.from_json(payload)


def test_invalid_json_payload():
    with pytest.raises(ValueError, match="Invalid JSON payload"):
        PriceEvent.from_json("{not valid json")

    with pytest.raises(ValueError, match="JSON payload must be an object"):
        PriceEvent.from_json('["an", "array"]')


def test_empty_string_fields_rejected():
    ts = datetime(2026, 10, 4, 12, 0, 0, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="symbol"):
        PriceEvent(schema_version=1, symbol="   ", price=100.0, currency="USDT", timestamp=ts, source="binance")

    with pytest.raises(ValueError, match="currency"):
        PriceEvent(schema_version=1, symbol="BTCUSDT", price=100.0, currency="", timestamp=ts, source="binance")

    with pytest.raises(ValueError, match="source"):
        PriceEvent(schema_version=1, symbol="BTCUSDT", price=100.0, currency="USDT", timestamp=ts, source="")
