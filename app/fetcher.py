from __future__ import annotations

import logging
from datetime import datetime
from typing import Iterable

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from .config import Config
from .db import session_scope
from .models import Item, Source
from .sources import ItemDTO, get_source

logger = logging.getLogger(__name__)


def upsert_items(session: Session, source_id: int, dtos: Iterable[ItemDTO]) -> int:
    inserted = 0
    for dto in dtos:
        existing = session.exec(
            select(Item).where(Item.source_id == source_id, Item.guid == dto.guid)
        ).first()
        if existing is not None:
            continue
        session.add(
            Item(
                source_id=source_id,
                guid=dto.guid,
                title=dto.title,
                url=dto.url,
                author=dto.author,
                published_at=dto.published_at,
                summary=dto.summary,
                content_html=dto.content_html,
            )
        )
        try:
            session.flush()
            inserted += 1
        except IntegrityError:
            session.rollback()
    return inserted


def fetch_source(cfg: Config, source: Source) -> tuple[bool, str, int]:
    """Fetch a single source. Returns (ok, status_message, inserted_count)."""
    try:
        plugin = get_source(source.kind)
        dtos = plugin.fetch(source)
    except Exception as exc:
        logger.warning("source %s (%s) failed: %s", source.name, source.kind, exc)
        return False, f"{type(exc).__name__}: {exc}"[:200], 0

    total = len(dtos)
    with session_scope() as session:
        inserted = upsert_items(session, source.id, dtos)  # type: ignore[arg-type]
    return True, f"ok ({inserted} new / {total} seen)", inserted


def fetch_all(cfg: Config) -> dict[str, int]:
    summary = {"ok": 0, "failed": 0, "skipped": 0, "inserted": 0}
    with session_scope() as session:
        sources = session.exec(select(Source).where(Source.enabled == True)).all()  # noqa: E712
        # Detach so we can use objects after session closes
        sources = [Source.model_validate(s.model_dump()) for s in sources]

    for source in sources:
        if source.consecutive_failures >= cfg.max_consecutive_failures:
            summary["skipped"] += 1
            continue

        ok, status, inserted = fetch_source(cfg, source)
        with session_scope() as session:
            db_source = session.get(Source, source.id)
            if db_source is None:
                continue
            db_source.last_fetched_at = datetime.utcnow()
            db_source.last_status = status
            if ok:
                db_source.consecutive_failures = 0
                summary["ok"] += 1
                summary["inserted"] += inserted
            else:
                db_source.consecutive_failures += 1
                summary["failed"] += 1
            session.add(db_source)

    logger.info("fetch_all done: %s", summary)
    return summary
