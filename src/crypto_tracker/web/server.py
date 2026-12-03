"""FastAPI backend server with WebSocket broadcast for the Crypto Trading Dashboard."""

from __future__ import annotations

import asyncio
import json
import logging
import pathlib
import threading
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any

import confluent_kafka
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from crypto_tracker.config import Settings, get_settings
from crypto_tracker.consumer.alerts import Alert
from crypto_tracker.consumer.detector import Detector
from crypto_tracker.schema import PriceEvent

logger = logging.getLogger("crypto_tracker.web")


class ConfigUpdateRequest(BaseModel):
    drop_pct: float | None = None
    spike_pct: float | None = None
    window_seconds: int | None = None


class DashboardState:
    """Central state store managing live price cache, detector, and connected WebSockets."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.detector = Detector(
            window_seconds=settings.WINDOW_SECONDS,
            drop_pct=settings.DROP_THRESHOLD_PCT,
            spike_pct=settings.SPIKE_THRESHOLD_PCT,
            cooldown_seconds=settings.ALERT_COOLDOWN_SECONDS,
            max_window_seconds=900,
        )
        self.recent_alerts: list[dict[str, Any]] = []
        self.active_connections: set[WebSocket] = set()
        self.lock = asyncio.Lock()
        self.consumer_thread: threading.Thread | None = None
        self.shutdown_event = threading.Event()
        self._loop: asyncio.AbstractEventLoop | None = None

    def record_alert(self, alert: Alert) -> dict[str, Any]:
        alert_dict = {
            "symbol": alert.symbol,
            "direction": alert.direction,
            "change_pct": alert.change_pct,
            "current_price": alert.current_price,
            "window_high": alert.window_high,
            "window_low": alert.window_low,
            "timestamp": alert.timestamp.isoformat(),
            "window_seconds": alert.window_seconds,
        }
        self.recent_alerts.insert(0, alert_dict)
        if len(self.recent_alerts) > 50:
            self.recent_alerts.pop()
        return alert_dict

    async def broadcast(self, message: dict[str, Any]) -> None:
        """Broadcast a JSON message to all connected WebSocket clients."""
        payload = json.dumps(message)
        dead_connections: set[WebSocket] = set()

        for ws in list(self.active_connections):
            try:
                await ws.send_text(payload)
            except Exception:
                dead_connections.add(ws)

        if dead_connections:
            self.active_connections.difference_update(dead_connections)

    def dispatch_from_thread(self, message: dict[str, Any]) -> None:
        """Thread-safe bridge to broadcast messages from the background Kafka consumer thread."""
        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(self.broadcast(message), self._loop)


def _run_kafka_listener(state: DashboardState) -> None:
    """Background thread polling Kafka messages for the web dashboard."""
    conf = {
        "bootstrap.servers": state.settings.KAFKA_BOOTSTRAP_SERVERS,
        "group.id": "crypto-web-dashboard",
        "enable.auto.commit": True,
        "auto.offset.reset": "latest",
    }
    logger.info("Web dashboard connecting Kafka consumer to %s...", state.settings.KAFKA_BOOTSTRAP_SERVERS)

    try:
        consumer = confluent_kafka.Consumer(conf)
        consumer.subscribe([state.settings.KAFKA_TOPIC])
    except Exception as e:
        logger.error("Failed to initialize Kafka consumer for dashboard: %s", e)
        return

    try:
        while not state.shutdown_event.is_set():
            msg = consumer.poll(timeout=0.5)
            if msg is None:
                continue
            if msg.error():
                continue

            try:
                event = PriceEvent.from_json(msg.value())
            except Exception as e:
                logger.debug("Web dashboard skipping unparseable message: %s", e)
                continue

            alerts = state.detector.process(event)
            stats = state.detector.get_symbol_stats(event.symbol)

            alert_payloads = [state.record_alert(a) for a in alerts]

            state.dispatch_from_thread({
                "type": "price_update",
                "symbol": event.symbol,
                "price": event.price,
                "timestamp": event.timestamp.isoformat(),
                "source": event.source,
                "stats": stats,
                "alerts": alert_payloads,
            })
    finally:
        try:
            consumer.close()
        except Exception:
            pass


def create_app(settings: Settings | None = None) -> FastAPI:
    """App factory for FastAPI dashboard server."""
    active_settings = settings or get_settings()
    state = DashboardState(active_settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        state._loop = asyncio.get_running_loop()
        state.consumer_thread = threading.Thread(
            target=_run_kafka_listener,
            args=(state,),
            name="DashboardKafkaListener",
            daemon=True,
        )
        state.consumer_thread.start()
        logger.info("Dashboard web server started on port %d", active_settings.WEB_PORT)
        yield
        state.shutdown_event.set()
        if state.consumer_thread:
            state.consumer_thread.join(timeout=2.0)
        logger.info("Dashboard web server stopped.")

    app = FastAPI(title="Crypto Tracker Pro Dashboard", lifespan=lifespan)
    app.state.dashboard = state

    static_dir = pathlib.Path(__file__).parent / "static"
    index_file = static_dir / "index.html"

    @app.get("/", response_class=HTMLResponse)
    async def get_index() -> HTMLResponse:
        if index_file.exists():
            return HTMLResponse(content=index_file.read_text(encoding="utf-8"))
        return HTMLResponse(content="<h1>Crypto Tracker Dashboard Loading...</h1>")

    @app.get("/api/status")
    async def get_status() -> dict[str, Any]:
        return {
            "status": "online",
            "symbols": list(active_settings.SYMBOLS),
            "drop_threshold_pct": state.detector.drop_pct,
            "spike_threshold_pct": state.detector.spike_pct,
            "window_seconds": state.detector.window_seconds,
            "active_clients": len(state.active_connections),
        }

    @app.get("/api/stats")
    async def get_all_stats() -> dict[str, Any]:
        result: dict[str, Any] = {}
        for s in active_settings.SYMBOLS:
            stats = state.detector.get_symbol_stats(s)
            if stats:
                result[s] = stats
        return result

    @app.get("/api/alerts")
    async def get_alerts() -> list[dict[str, Any]]:
        return state.recent_alerts

    @app.post("/api/config")
    async def update_config(body: ConfigUpdateRequest) -> dict[str, Any]:
        try:
            state.detector.update_thresholds(
                drop_pct=body.drop_pct,
                spike_pct=body.spike_pct,
                window_seconds=body.window_seconds,
            )
        except ValueError as e:
            return JSONResponse(status_code=400, content={"error": str(e)})

        config_data = {
            "drop_threshold_pct": state.detector.drop_pct,
            "spike_threshold_pct": state.detector.spike_pct,
            "window_seconds": state.detector.window_seconds,
        }

        await state.broadcast({
            "type": "config_update",
            "config": config_data,
        })
        return {"status": "ok", "config": config_data}

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await websocket.accept()
        state.active_connections.add(websocket)

        # Send initial snapshot
        initial_stats = {
            s: state.detector.get_symbol_stats(s)
            for s in active_settings.SYMBOLS
            if state.detector.get_symbol_stats(s) is not None
        }

        await websocket.send_text(json.dumps({
            "type": "initial_state",
            "symbols": list(active_settings.SYMBOLS),
            "stats": initial_stats,
            "recent_alerts": state.recent_alerts,
            "config": {
                "drop_threshold_pct": state.detector.drop_pct,
                "spike_threshold_pct": state.detector.spike_pct,
                "window_seconds": state.detector.window_seconds,
            },
        }))

        try:
            while True:
                # Keep alive and receive any client-side commands
                data = await websocket.receive_text()
                try:
                    cmd = json.loads(data)
                    if cmd.get("action") == "update_config":
                        state.detector.update_thresholds(
                            drop_pct=cmd.get("drop_pct"),
                            spike_pct=cmd.get("spike_pct"),
                            window_seconds=cmd.get("window_seconds"),
                        )
                        await state.broadcast({
                            "type": "config_update",
                            "config": {
                                "drop_threshold_pct": state.detector.drop_pct,
                                "spike_threshold_pct": state.detector.spike_pct,
                                "window_seconds": state.detector.window_seconds,
                            },
                        })
                except Exception:
                    pass
        except WebSocketDisconnect:
            state.active_connections.discard(websocket)
        except Exception:
            state.active_connections.discard(websocket)

    return app
