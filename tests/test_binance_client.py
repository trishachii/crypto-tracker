"""Unit tests for BinanceClient and calculate_backoff."""

from unittest.mock import MagicMock, patch
import pytest
import requests

from crypto_tracker.producer.binance_client import (
    BinanceClient,
    BinanceClientError,
    BinanceConnectionError,
    BinanceHTTPError,
    BinanceRateLimitError,
    BinanceResponseError,
    calculate_backoff,
)


def test_calculate_backoff_exponential_growth():
    # Attempt 0: ~1.0s (+- 10% jitter)
    b0 = calculate_backoff(0, base_delay=1.0, jitter=0.0)
    assert b0 == 1.0

    # Attempt 1: ~2.0s
    b1 = calculate_backoff(1, base_delay=1.0, jitter=0.0)
    assert b1 == 2.0

    # Attempt 3: ~8.0s
    b3 = calculate_backoff(3, base_delay=1.0, jitter=0.0)
    assert b3 == 8.0

    # Attempt 10: capped at 60s
    b10 = calculate_backoff(10, base_delay=1.0, max_delay=60.0, jitter=0.0)
    assert b10 == 60.0


def test_calculate_backoff_retry_after():
    # Explicit retry-after takes precedence
    b = calculate_backoff(5, retry_after=15.0)
    assert b == 15.0

    # Capped at max_retry_after (300s)
    b_large = calculate_backoff(5, retry_after=500.0, max_retry_after=300.0)
    assert b_large == 300.0


def test_calculate_backoff_jitter_bounds():
    # With jitter=0.1, delay should be within [0.9 * raw, 1.1 * raw]
    for _ in range(50):
        b = calculate_backoff(2, base_delay=1.0, jitter=0.1)  # raw is 4.0
        assert 3.6 <= b <= 4.4


def test_fetch_prices_success():
    mock_session = MagicMock()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = [
        {"symbol": "BTCUSDT", "price": "67250.12000000"},
        {"symbol": "ETHUSDT", "price": "2450.50000000"},
        {"symbol": "SOLUSDT", "price": "145.80000000"},
    ]
    mock_session.get.return_value = mock_response

    client = BinanceClient(base_url="https://api.binance.com", timeout=5.0, session=mock_session)
    prices = client.fetch_prices(["BTCUSDT", "ETHUSDT", "SOLUSDT"])

    assert prices == {
        "BTCUSDT": 67250.12,
        "ETHUSDT": 2450.5,
        "SOLUSDT": 145.8,
    }

    # Verify query params formatting (no spaces)
    mock_session.get.assert_called_once_with(
        "https://api.binance.com/api/v3/ticker/price",
        params={"symbols": '["BTCUSDT","ETHUSDT","SOLUSDT"]'},
        timeout=5.0,
    )


def test_fetch_prices_empty_symbols():
    client = BinanceClient()
    prices = client.fetch_prices([])
    assert prices == {}


def test_fetch_prices_timeout():
    mock_session = MagicMock()
    mock_session.get.side_effect = requests.Timeout("Read timeout")

    client = BinanceClient(session=mock_session)
    with pytest.raises(BinanceConnectionError, match="timed out"):
        client.fetch_prices(["BTCUSDT"])


def test_fetch_prices_connection_error():
    mock_session = MagicMock()
    mock_session.get.side_effect = requests.ConnectionError("Failed to connect")

    client = BinanceClient(session=mock_session)
    with pytest.raises(BinanceConnectionError, match="Network error"):
        client.fetch_prices(["BTCUSDT"])


@pytest.mark.parametrize("status_code", [429, 418])
def test_fetch_prices_rate_limit_with_retry_after(status_code):
    mock_session = MagicMock()
    mock_response = MagicMock()
    mock_response.status_code = status_code
    mock_response.headers = {"Retry-After": "45"}
    mock_response.text = "Too many requests"
    mock_session.get.return_value = mock_response

    client = BinanceClient(session=mock_session)
    with pytest.raises(BinanceRateLimitError) as exc_info:
        client.fetch_prices(["BTCUSDT"])

    assert exc_info.value.retry_after == 45.0


def test_fetch_prices_http_500_error():
    mock_session = MagicMock()
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.text = "Internal Server Error"
    mock_session.get.return_value = mock_response

    client = BinanceClient(session=mock_session)
    with pytest.raises(BinanceHTTPError) as exc_info:
        client.fetch_prices(["BTCUSDT"])

    assert exc_info.value.status_code == 500


def test_fetch_prices_malformed_json():
    mock_session = MagicMock()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.side_effect = ValueError("Invalid JSON")
    mock_session.get.return_value = mock_response

    client = BinanceClient(session=mock_session)
    with pytest.raises(BinanceResponseError, match="Failed to decode Binance JSON"):
        client.fetch_prices(["BTCUSDT"])


def test_fetch_prices_missing_requested_symbol():
    mock_session = MagicMock()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = [
        {"symbol": "BTCUSDT", "price": "67250.12"},
    ]
    mock_session.get.return_value = mock_response

    client = BinanceClient(session=mock_session)
    with pytest.raises(BinanceResponseError, match="missing requested symbols"):
        client.fetch_prices(["BTCUSDT", "ETHUSDT"])


def test_fetch_prices_invalid_price_value():
    mock_session = MagicMock()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = [
        {"symbol": "BTCUSDT", "price": "not-a-number"},
    ]
    mock_session.get.return_value = mock_response

    client = BinanceClient(session=mock_session)
    with pytest.raises(BinanceResponseError, match="Invalid price value"):
        client.fetch_prices(["BTCUSDT"])
