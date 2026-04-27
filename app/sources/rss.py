from __future__ import annotations

import logging
from datetime import datetime
from time import struct_time, mktime

import feedparser
import httpx

from ..models import Source
from .base import BaseSource, ItemDTO

logger = logging.getLogger(__name__)


def _to_datetime(value) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, struct_time):
        return datetime.fromtimestamp(mktime(value))
    return None


class RssSource(BaseSource):
    kind = "rss"

    def fetch(self, source: Source) -> list[ItemDTO]:
        from ..config import Config

        cfg = Config.from_env()
        url = self.feed_url(source)
        headers = {"User-Agent": cfg.user_agent, "Accept-Encoding": "gzip"}

        with httpx.Client(timeout=10.0, follow_redirects=True, headers=headers) as client:
            resp = client.get(url)
            resp.raise_for_status()
            body = resp.content

        parsed = feedparser.parse(body)
        items: list[ItemDTO] = []
        for entry in parsed.entries:
            guid = entry.get("id") or entry.get("guid") or entry.get("link")
            link = entry.get("link") or ""
            title = entry.get("title") or "(untitled)"
            if not guid or not link:
                continue
            published = _to_datetime(entry.get("published_parsed")) or _to_datetime(
                entry.get("updated_parsed")
            )
            summary = entry.get("summary")
            content_html = None
            content = entry.get("content")
            if content and isinstance(content, list) and content:
                content_html = content[0].get("value")
            items.append(
                ItemDTO(
                    guid=str(guid),
                    title=str(title).strip(),
                    url=str(link),
                    author=entry.get("author"),
                    published_at=published,
                    summary=summary,
                    content_html=content_html,
                )
            )
        return items
