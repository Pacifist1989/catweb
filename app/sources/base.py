from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from ..models import Source


@dataclass
class ItemDTO:
    guid: str
    title: str
    url: str
    author: Optional[str] = None
    published_at: Optional[datetime] = None
    summary: Optional[str] = None
    content_html: Optional[str] = None


class BaseSource:
    kind: str = "base"

    def feed_url(self, source: Source) -> str:
        return source.url_or_id

    def fetch(self, source: Source) -> list[ItemDTO]:
        raise NotImplementedError
