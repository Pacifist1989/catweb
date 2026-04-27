from __future__ import annotations

import json

from flask import Blueprint, abort, redirect, render_template, request, url_for
from sqlmodel import select

from ..db import session_scope
from ..models import Source

bp = Blueprint("sources", __name__)


@bp.get("/")
def list_sources():
    with session_scope() as session:
        rows = session.exec(select(Source).order_by(Source.category, Source.name)).all()
        sources = [
            {
                "id": s.id,
                "name": s.name,
                "kind": s.kind,
                "url_or_id": s.url_or_id,
                "category": s.category,
                "enabled": s.enabled,
                "last_fetched_at": s.last_fetched_at,
                "last_status": s.last_status,
                "consecutive_failures": s.consecutive_failures,
                "config_json": s.config_json,
            }
            for s in rows
        ]
    return render_template("sources.html", sources=sources)


@bp.post("/")
def create_source():
    name = (request.form.get("name") or "").strip()
    kind = (request.form.get("kind") or "rss").strip()
    url_or_id = (request.form.get("url_or_id") or "").strip()
    category = (request.form.get("category") or "ai").strip()
    config_json = (request.form.get("config_json") or "{}").strip() or "{}"

    if not name or not url_or_id:
        abort(400, "name and url_or_id are required")
    try:
        json.loads(config_json)
    except json.JSONDecodeError:
        abort(400, "config_json must be valid JSON")

    with session_scope() as session:
        source = Source(
            name=name,
            kind=kind,
            url_or_id=url_or_id,
            category=category,
            config_json=config_json,
        )
        session.add(source)
    return redirect(url_for("sources.list_sources"))


@bp.post("/<int:source_id>/toggle")
def toggle(source_id: int):
    with session_scope() as session:
        source = session.get(Source, source_id)
        if source is None:
            abort(404)
        source.enabled = not source.enabled
        session.add(source)
    return redirect(url_for("sources.list_sources"))


@bp.post("/<int:source_id>/reset")
def reset_failures(source_id: int):
    with session_scope() as session:
        source = session.get(Source, source_id)
        if source is None:
            abort(404)
        source.consecutive_failures = 0
        session.add(source)
    return redirect(url_for("sources.list_sources"))


@bp.post("/<int:source_id>/delete")
def delete(source_id: int):
    with session_scope() as session:
        source = session.get(Source, source_id)
        if source is None:
            abort(404)
        session.delete(source)
    return redirect(url_for("sources.list_sources"))
