from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime
from urllib.parse import urljoin

from ..browser import page_for
from ..config import Config
from ..models import Source
from .base import BaseSource, ItemDTO

logger = logging.getLogger(__name__)


class HeadlessSource(BaseSource):
    """Playwright-driven scraper. Two modes:
    - selector mode: config_json defines item/title/link selectors
    - adapter mode: config_json sets site_key, hand off to sites/<site_key>.py
    """

    kind = "headless"

    def fetch(self, source: Source) -> list[ItemDTO]:
        cfg = Config.from_env()
        config = json.loads(source.config_json or "{}")
        site_key = config.get("site_key")
        profile = config.get("profile")

        if site_key:
            from .sites import get_adapter

            adapter = get_adapter(site_key)
            with page_for(cfg, profile=profile) as page:
                return adapter.fetch(page, source, config)

        return self._fetch_selectors(cfg, source, config)

    def _fetch_selectors(
        self, cfg: Config, source: Source, config: dict
    ) -> list[ItemDTO]:
        url = config.get("url") or source.url_or_id
        item_selector = config.get("item_selector")
        title_selector = config.get("title_selector", "a")
        link_selector = config.get("link_selector", "a")
        wait_for = config.get("wait_for", item_selector)
        profile = config.get("profile")

        if not item_selector:
            raise ValueError("headless source requires 'item_selector' in config_json")

        items: list[ItemDTO] = []
        with page_for(cfg, profile=profile) as page:
            page.goto(url, wait_until="domcontentloaded")
            if wait_for:
                page.wait_for_selector(wait_for, state="visible")

            elements = page.query_selector_all(item_selector)
            seen: set[str] = set()
            for element in elements:
                title_el = element.query_selector(title_selector)
                link_el = element.query_selector(link_selector)
                if title_el is None or link_el is None:
                    continue
                title = (title_el.inner_text() or "").strip()
                href = link_el.get_attribute("href") or ""
                if not title or not href:
                    continue
                full_url = urljoin(url, href)
                if full_url in seen:
                    continue
                seen.add(full_url)
                guid = hashlib.sha256(full_url.encode("utf-8")).hexdigest()[:32]
                items.append(
                    ItemDTO(
                        guid=guid,
                        title=title,
                        url=full_url,
                        published_at=datetime.utcnow(),
                    )
                )
        return items
