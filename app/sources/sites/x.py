"""Logged-in X (Twitter) timeline scraper.

Reads the home or list timeline of the logged-in user via cookie profile 'x'.
config_json keys:
  url: starting URL (e.g. https://x.com/home or https://x.com/i/lists/<id>)
  max_items: cap, default 30
"""
from __future__ import annotations

import hashlib
import logging
from datetime import datetime
from typing import TYPE_CHECKING
from urllib.parse import urljoin

from ..base import ItemDTO

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from ...models import Source

logger = logging.getLogger(__name__)


def fetch(page: "Page", source: "Source", config: dict) -> list[ItemDTO]:
    url = config.get("url") or source.url_or_id or "https://x.com/home"
    max_items = int(config.get("max_items", 30))

    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_selector("article", state="visible")

    seen: set[str] = set()
    items: list[ItemDTO] = []

    for _ in range(max_items // 5 + 2):
        articles = page.query_selector_all("article")
        for article in articles:
            link_el = article.query_selector('a[href*="/status/"]')
            if link_el is None:
                continue
            href = link_el.get_attribute("href") or ""
            if not href or "/status/" not in href:
                continue
            full = urljoin(url, href.split("?")[0])
            if full in seen:
                continue
            seen.add(full)

            text_el = article.query_selector('[data-testid="tweetText"]')
            text = (text_el.inner_text() if text_el else "").strip()
            if not text:
                continue

            author_el = article.query_selector('[data-testid="User-Name"]')
            author = (author_el.inner_text().splitlines()[0] if author_el else None)

            title = text.splitlines()[0][:140]
            guid = hashlib.sha256(full.encode("utf-8")).hexdigest()[:32]
            items.append(
                ItemDTO(
                    guid=guid,
                    title=title,
                    url=full,
                    author=author,
                    summary=text,
                    published_at=datetime.utcnow(),
                )
            )
            if len(items) >= max_items:
                return items

        page.mouse.wheel(0, 4000)
        page.wait_for_timeout(800)

    return items
