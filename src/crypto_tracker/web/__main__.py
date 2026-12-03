"""Entrypoint for the web dashboard server."""

from __future__ import annotations

import logging
import sys
import uvicorn

from crypto_tracker.config import get_settings
from crypto_tracker.logging_setup import setup_logging
from crypto_tracker.web.server import create_app

logger = logging.getLogger("crypto_tracker.web")


def main() -> None:
    settings = get_settings()
    setup_logging(settings.LOG_LEVEL)

    app = create_app(settings)
    logger.info("Starting Web Dashboard on http://localhost:%d", settings.WEB_PORT)
    uvicorn.run(app, host="0.0.0.0", port=settings.WEB_PORT, log_level="warning")


if __name__ == "__main__":
    main()
