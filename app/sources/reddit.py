from __future__ import annotations

from ..models import Source
from .rss import RssSource


class RedditSource(RssSource):
    kind = "reddit"

    def feed_url(self, source: Source) -> str:
        sub = source.url_or_id.strip().lstrip("/").removeprefix("r/")
        return f"https://www.reddit.com/r/{sub}/.rss"
