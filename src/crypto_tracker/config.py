"""Configuration management and environment settings."""

from __future__ import annotations

import functools
import logging
import os
import pathlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Sequence

from dotenv import load_dotenv

VALID_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
TRUE_VALUES = {"true", "1", "yes", "on"}
FALSE_VALUES = {"false", "0", "no", "off"}


def _parse_bool(name: str, value: str) -> bool:
    v = value.strip().lower()
    if v in TRUE_VALUES:
        return True
    if v in FALSE_VALUES:
        return False
    raise ValueError(
        f"Invalid boolean value for {name}: '{value}'. Expected one of {TRUE_VALUES | FALSE_VALUES}"
    )


def _parse_symbols(value: str) -> list[str]:
    raw_symbols = [s.strip().upper() for s in value.split(",")]
    # Deduplicate preserving order and strip empty
    symbols: list[str] = []
    for s in raw_symbols:
        if s and s not in symbols:
            symbols.append(s)
    if not symbols:
        raise ValueError("SYMBOLS cannot be empty")
    return symbols


@dataclass(frozen=True)
class Settings:
    """Application configuration settings."""

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_TOPIC: str = "crypto-prices"

    # Producer
    SYMBOLS: tuple[str, ...] = ("BTCUSDT", "ETHUSDT", "SOLUSDT")
    POLL_INTERVAL_SECONDS: float = 5.0
    BINANCE_BASE_URL: str = "https://api.binance.com"
    HTTP_TIMEOUT_SECONDS: float = 5.0
    USE_WEBSOCKET: bool = True
    WEB_PORT: int = 5000

    # Simulation
    SIMULATE: bool = False
    SIM_CRASH_AFTER_TICKS: int = 20
    SIM_SPIKE_AFTER_TICKS: int = 60

    # Consumer & Detector
    CONSUMER_GROUP_ID: str = "crypto-alert-detector"
    WINDOW_SECONDS: int = 300
    DROP_THRESHOLD_PCT: float = 5.0
    SPIKE_THRESHOLD_PCT: float = 5.0
    ALERT_COOLDOWN_SECONDS: int = 300
    ALERT_LOG_PATH: pathlib.Path = pathlib.Path("alerts.log")
    ALERT_EMAIL_TO: str = "alerts@example.com"

    # Logging
    LOG_LEVEL: str = "INFO"

    def __post_init__(self) -> None:
        if not self.KAFKA_BOOTSTRAP_SERVERS.strip():
            raise ValueError("KAFKA_BOOTSTRAP_SERVERS cannot be empty")
        if not self.KAFKA_TOPIC.strip():
            raise ValueError("KAFKA_TOPIC cannot be empty")
        if not self.SYMBOLS:
            raise ValueError("SYMBOLS cannot be empty")
        if self.POLL_INTERVAL_SECONDS <= 0:
            raise ValueError("POLL_INTERVAL_SECONDS must be > 0")
        if not self.BINANCE_BASE_URL.strip():
            raise ValueError("BINANCE_BASE_URL cannot be empty")
        if self.HTTP_TIMEOUT_SECONDS <= 0:
            raise ValueError("HTTP_TIMEOUT_SECONDS must be > 0")
        if not (1 <= self.WEB_PORT <= 65535):
            raise ValueError(f"WEB_PORT must be between 1 and 65535, got {self.WEB_PORT}")
        if self.SIM_CRASH_AFTER_TICKS < 1:
            raise ValueError("SIM_CRASH_AFTER_TICKS must be >= 1")
        if self.SIM_SPIKE_AFTER_TICKS < 1:
            raise ValueError("SIM_SPIKE_AFTER_TICKS must be >= 1")
        if not self.CONSUMER_GROUP_ID.strip():
            raise ValueError("CONSUMER_GROUP_ID cannot be empty")
        if self.WINDOW_SECONDS <= 0:
            raise ValueError("WINDOW_SECONDS must be > 0")
        if self.DROP_THRESHOLD_PCT <= 0:
            raise ValueError("DROP_THRESHOLD_PCT must be > 0")
        if self.SPIKE_THRESHOLD_PCT <= 0:
            raise ValueError("SPIKE_THRESHOLD_PCT must be > 0")
        if self.ALERT_COOLDOWN_SECONDS < 0:
            raise ValueError("ALERT_COOLDOWN_SECONDS must be >= 0")
        if not self.ALERT_EMAIL_TO.strip():
            raise ValueError("ALERT_EMAIL_TO cannot be empty")
        if self.LOG_LEVEL.upper() not in VALID_LOG_LEVELS:
            raise ValueError(
                f"Invalid LOG_LEVEL: '{self.LOG_LEVEL}'. Must be one of {VALID_LOG_LEVELS}"
            )


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    """Pure loader that parses and validates Settings from an environment mapping."""
    env = os.environ if environ is None else environ

    # Start with default Settings instances to populate defaults
    defaults = Settings()

    bootstrap_servers = env.get("KAFKA_BOOTSTRAP_SERVERS", defaults.KAFKA_BOOTSTRAP_SERVERS)
    topic = env.get("KAFKA_TOPIC", defaults.KAFKA_TOPIC)

    if "SYMBOLS" in env:
        symbols = tuple(_parse_symbols(env["SYMBOLS"]))
    else:
        symbols = defaults.SYMBOLS

    try:
        poll_interval = float(env.get("POLL_INTERVAL_SECONDS", str(defaults.POLL_INTERVAL_SECONDS)))
    except ValueError as e:
        raise ValueError(f"Invalid POLL_INTERVAL_SECONDS: {e}") from e

    binance_base_url = env.get("BINANCE_BASE_URL", defaults.BINANCE_BASE_URL)

    try:
        http_timeout = float(env.get("HTTP_TIMEOUT_SECONDS", str(defaults.HTTP_TIMEOUT_SECONDS)))
    except ValueError as e:
        raise ValueError(f"Invalid HTTP_TIMEOUT_SECONDS: {e}") from e

    if "USE_WEBSOCKET" in env:
        use_websocket = _parse_bool("USE_WEBSOCKET", env["USE_WEBSOCKET"])
    else:
        use_websocket = defaults.USE_WEBSOCKET

    try:
        web_port = int(env.get("WEB_PORT", str(defaults.WEB_PORT)))
    except ValueError as e:
        raise ValueError(f"Invalid WEB_PORT: {e}") from e

    if "SIMULATE" in env:
        simulate = _parse_bool("SIMULATE", env["SIMULATE"])
    else:
        simulate = defaults.SIMULATE

    try:
        sim_crash_ticks = int(env.get("SIM_CRASH_AFTER_TICKS", str(defaults.SIM_CRASH_AFTER_TICKS)))
    except ValueError as e:
        raise ValueError(f"Invalid SIM_CRASH_AFTER_TICKS: {e}") from e

    try:
        sim_spike_ticks = int(env.get("SIM_SPIKE_AFTER_TICKS", str(defaults.SIM_SPIKE_AFTER_TICKS)))
    except ValueError as e:
        raise ValueError(f"Invalid SIM_SPIKE_AFTER_TICKS: {e}") from e

    consumer_group = env.get("CONSUMER_GROUP_ID", defaults.CONSUMER_GROUP_ID)

    try:
        window_seconds = int(env.get("WINDOW_SECONDS", str(defaults.WINDOW_SECONDS)))
    except ValueError as e:
        raise ValueError(f"Invalid WINDOW_SECONDS: {e}") from e

    try:
        drop_threshold = float(env.get("DROP_THRESHOLD_PCT", str(defaults.DROP_THRESHOLD_PCT)))
    except ValueError as e:
        raise ValueError(f"Invalid DROP_THRESHOLD_PCT: {e}") from e

    try:
        spike_threshold = float(env.get("SPIKE_THRESHOLD_PCT", str(defaults.SPIKE_THRESHOLD_PCT)))
    except ValueError as e:
        raise ValueError(f"Invalid SPIKE_THRESHOLD_PCT: {e}") from e

    try:
        cooldown_seconds = int(env.get("ALERT_COOLDOWN_SECONDS", str(defaults.ALERT_COOLDOWN_SECONDS)))
    except ValueError as e:
        raise ValueError(f"Invalid ALERT_COOLDOWN_SECONDS: {e}") from e

    alert_log_path = pathlib.Path(env.get("ALERT_LOG_PATH", str(defaults.ALERT_LOG_PATH)))
    alert_email_to = env.get("ALERT_EMAIL_TO", defaults.ALERT_EMAIL_TO)
    log_level = env.get("LOG_LEVEL", defaults.LOG_LEVEL).upper()

    return Settings(
        KAFKA_BOOTSTRAP_SERVERS=bootstrap_servers,
        KAFKA_TOPIC=topic,
        SYMBOLS=symbols,
        POLL_INTERVAL_SECONDS=poll_interval,
        BINANCE_BASE_URL=binance_base_url,
        HTTP_TIMEOUT_SECONDS=http_timeout,
        USE_WEBSOCKET=use_websocket,
        WEB_PORT=web_port,
        SIMULATE=simulate,
        SIM_CRASH_AFTER_TICKS=sim_crash_ticks,
        SIM_SPIKE_AFTER_TICKS=sim_spike_ticks,
        CONSUMER_GROUP_ID=consumer_group,
        WINDOW_SECONDS=window_seconds,
        DROP_THRESHOLD_PCT=drop_threshold,
        SPIKE_THRESHOLD_PCT=spike_threshold,
        ALERT_COOLDOWN_SECONDS=cooldown_seconds,
        ALERT_LOG_PATH=alert_log_path,
        ALERT_EMAIL_TO=alert_email_to,
        LOG_LEVEL=log_level,
    )


@functools.lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached wrapper that loads .env (override=False) and loads settings from os.environ."""
    load_dotenv(override=False)
    return load_settings(os.environ)
