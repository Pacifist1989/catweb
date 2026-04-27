from __future__ import annotations

import logging

from flask import Flask

from .config import Config
from .db import init_db
from .routes.feed import bp as feed_bp
from .routes.items import bp as items_bp
from .routes.sources import bp as sources_bp
from .scheduler import init_scheduler


def create_app(config: Config | None = None) -> Flask:
    cfg = config or Config.from_env()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    app = Flask(__name__, static_folder="../static", template_folder="templates")
    app.config["catweb"] = cfg
    app.secret_key = cfg.secret_key

    init_db(cfg)

    app.register_blueprint(feed_bp)
    app.register_blueprint(items_bp, url_prefix="/items")
    app.register_blueprint(sources_bp, url_prefix="/sources")

    if cfg.scheduler_enabled:
        init_scheduler(cfg)

    return app
