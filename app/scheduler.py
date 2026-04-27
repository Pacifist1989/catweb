from __future__ import annotations

import logging
import random

from apscheduler.schedulers.background import BackgroundScheduler

from .config import Config
from .fetcher import fetch_all

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def init_scheduler(cfg: Config) -> BackgroundScheduler:
    global _scheduler
    if _scheduler is not None:
        return _scheduler

    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(
        lambda: fetch_all(cfg),
        "interval",
        minutes=cfg.fetch_interval_minutes,
        jitter=min(60, cfg.fetch_interval_minutes * 6),
        id="fetch_all",
        max_instances=1,
        coalesce=True,
        next_run_time=None,
    )
    scheduler.start()
    _scheduler = scheduler
    logger.info(
        "Scheduler started: fetch_all every %d min (jittered)",
        cfg.fetch_interval_minutes,
    )
    return scheduler


def trigger_now(cfg: Config) -> dict[str, int]:
    return fetch_all(cfg)
