"""Unit tests for the FastAPI web server routes."""

import asyncio
import pytest

from crypto_tracker.config import Settings
from crypto_tracker.web.server import ConfigUpdateRequest, create_app


@pytest.fixture
def app_state():
    settings = Settings(
        KAFKA_BOOTSTRAP_SERVERS="localhost:9092",
        KAFKA_TOPIC="crypto-prices-test",
        SYMBOLS=("BTCUSDT", "ETHUSDT", "SOLUSDT"),
        WEB_PORT=5000,
    )
    app = create_app(settings)
    return app.state.dashboard


def test_index_file_exists():
    import pathlib
    static_dir = pathlib.Path("src/crypto_tracker/web/static")
    index_file = static_dir / "index.html"
    assert index_file.exists()
    content = index_file.read_text(encoding="utf-8")
    assert "Crypto Tracker Pro" in content


def test_api_status_logic(app_state):
    detector = app_state.detector
    assert detector.drop_pct == 5.0
    assert detector.spike_pct == 5.0


def test_api_config_update_logic(app_state):
    app_state.detector.update_thresholds(drop_pct=2.5, spike_pct=3.0, window_seconds=600)
    assert app_state.detector.drop_pct == 2.5
    assert app_state.detector.spike_pct == 3.0
    assert app_state.detector.window_seconds == 600
