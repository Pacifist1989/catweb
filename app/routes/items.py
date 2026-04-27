from __future__ import annotations

from datetime import datetime

from flask import Blueprint, abort, render_template

from ..db import session_scope
from ..models import Item, Source

bp = Blueprint("items", __name__)


def _load(item_id: int):
    with session_scope() as session:
        item = session.get(Item, item_id)
        if item is None:
            return None
        source = session.get(Source, item.source_id)
        return {
            "id": item.id,
            "title": item.title,
            "url": item.url,
            "summary": item.summary,
            "author": item.author,
            "published_at": item.published_at,
            "fetched_at": item.fetched_at,
            "read_at": item.read_at,
            "source_name": source.name if source else "?",
            "source_category": source.category if source else "?",
            "source_kind": source.kind if source else "?",
        }


@bp.post("/<int:item_id>/read")
def mark_read(item_id: int):
    with session_scope() as session:
        item = session.get(Item, item_id)
        if item is None:
            abort(404)
        item.read_at = datetime.utcnow()
        session.add(item)
    data = _load(item_id)
    return render_template("_item.html", item=data)


@bp.post("/<int:item_id>/unread")
def mark_unread(item_id: int):
    with session_scope() as session:
        item = session.get(Item, item_id)
        if item is None:
            abort(404)
        item.read_at = None
        session.add(item)
    data = _load(item_id)
    return render_template("_item.html", item=data)
