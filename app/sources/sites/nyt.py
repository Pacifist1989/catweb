"""NYT section scraper (logged-in cookie profile 'nyt').

config_json keys:
  url: section URL (e.g. https://www.nytimes.com/section/world)
"""
from __future__ import annotations

import hashlib
from datetime import datetime
from typing import TYPE_CHECKING
from urllib.parse import urljoin

from ..base import ItemDTO

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from ...models import Source


def fetch(page: "Page", source: "Source", config: dict) -> list[ItemDTO]:
    url = config.get("url") or source.url_or_id

    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_selector("article, section[data-testid]", state="visible")

    seen: set[str] = set()
    items: list[ItemDTO] = []

    anchors = page.query_selector_all("a[href*='/2024/'], a[href*='/2025/'], a[href*='/2026/']")
    for a in anchors:
        href = a.get_attribute("href") or ""
        if not href or "/video/" in href or "/interactive/" in href:
            continue
        full = urljoin(url, href.split("?")[0])
        if full in seen:
            continue
        title = (a.inner_text() or "").strip()
        if not title or len(title) < 12:
            continue
        seen.add(full)
        guid = hashlib.sha256(full.encode("utf-8")).hexdigest()[:32]
        items.append(
            ItemDTO(
                guid=guid,
                title=title.splitlines()[0],
                url=full,
                published_at=datetime.utcnow(),
            )
        )

    return items
