from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, current_app, render_template, request
from sqlmodel import select

from ..db import session_scope
from ..models import Item, Source

bp = Blueprint("feed", __name__)


CATEGORIES = ("ai", "world", "all")


def _humanize(dt: datetime | None) -> str:
    if dt is None:
        return "—"
    now = datetime.utcnow()
    delta = now - dt
    secs = int(delta.total_seconds())
    if secs < 60:
        return f"{secs}s"
    if secs < 3600:
        return f"{secs // 60}m"
    if secs < 86400:
        return f"{secs // 3600}h"
    return f"{secs // 86400}d"


@bp.app_template_filter("humantime")
def humantime_filter(dt: datetime | None) -> str:
    return _humanize(dt)


def _query_items(category: str, unread_only: bool, search: str | None, limit: int = 200):
    with session_scope() as session:
        stmt = select(Item, Source).join(Source, Source.id == Item.source_id)
        if category != "all":
            stmt = stmt.where(Source.category == category)
        if unread_only:
            stmt = stmt.where(Item.read_at.is_(None))  # type: ignore[union-attr]
        if search:
            like = f"%{search}%"
            stmt = stmt.where(Item.title.ilike(like))  # type: ignore[union-attr]
        stmt = stmt.order_by(Item.published_at.desc().nulls_last(), Item.fetched_at.desc()).limit(limit)
        rows = session.exec(stmt).all()
        # Detach into plain dicts so we can use after session closes.
        return [
            {
                "id": item.id,
                "title": item.title,
                "url": item.url,
                "summary": item.summary,
                "author": item.author,
                "published_at": item.published_at,
                "fetched_at": item.fetched_at,
                "read_at": item.read_at,
                "source_name": source.name,
                "source_category": source.category,
                "source_kind": source.kind,
            }
            for item, source in rows
        ]


@bp.get("/")
@bp.get("/feed")
def feed():
    category = request.args.get("category", "ai")
    if category not in CATEGORIES:
        category = "ai"
    unread_only = request.args.get("unread", "1") == "1"
    search = (request.args.get("q") or "").strip() or None

    items = _query_items(category, unread_only, search)
    template = "_items.html" if request.headers.get("HX-Request") else "feed.html"
    return render_template(
        template,
        items=items,
        category=category,
        unread_only=unread_only,
        search=search or "",
        categories=CATEGORIES,
    )


@bp.post("/refresh")
def refresh():
    cfg = current_app.config["catweb"]
    from ..scheduler import trigger_now

    summary = trigger_now(cfg)
    return render_template("_refresh_status.html", summary=summary, ts=datetime.now(timezone.utc))
