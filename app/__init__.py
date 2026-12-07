"""MedBook — система онлайн-запису до лікаря.

Application Factory: ``create_app()`` збирає Flask-застосунок з потрібною
конфігурацією (робочою або тестовою).
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional

from flask import Flask, abort, send_from_directory

from app.config import Config
from app.container import build_container
from app.domain.clock import Clock
from app.infrastructure.database import Database


def create_app(config_class: type = Config, clock: Optional[Clock] = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config_class)
    app.json.ensure_ascii = False  # кирилиця у JSON без \u-екранування
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    container = build_container(app.config, clock)
    app.extensions["container"] = container

    from app.api import register_api
    from app.cli import register_cli
    register_api(app)
    register_cli(app)
    _register_frontend(app)

    @app.teardown_appcontext
    def close_db(_exc: Optional[BaseException]) -> None:
        Database().close()

    _maybe_start_scheduler(app)
    return app


def _register_frontend(app: Flask) -> None:
    """Віддає односторінковий веб-інтерфейс (SPA) з папки frontend/."""
    root = Path(app.config["FRONTEND_DIR"])

    @app.get("/")
    def index():
        return send_from_directory(root, "index.html")

    @app.get("/<path:path>")
    def frontend_files(path: str):
        if path.startswith("api/"):
            abort(404)
        if (root / path).is_file():
            return send_from_directory(root, path)
        return send_from_directory(root, "index.html")


def _maybe_start_scheduler(app: Flask) -> None:
    interval = app.config.get("REMINDER_INTERVAL_SECONDS", 0)
    # У debug-режимі Flask запускає два процеси; планувальник потрібен лише в робочому
    is_reloader_parent = app.debug and os.environ.get("WERKZEUG_RUN_MAIN") != "true"
    if interval and not app.config.get("TESTING") and not is_reloader_parent:
        from app.services.reminders import ReminderScheduler
        scheduler = ReminderScheduler(app.extensions["container"].reminders, interval,
                                      on_tick_end=Database().close)
        scheduler.start()
        app.extensions["reminder_scheduler"] = scheduler
