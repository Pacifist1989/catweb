from __future__ import annotations

from ..models import Source
from .rss import RssSource


class YouTubeSource(RssSource):
    kind = "youtube"

    def feed_url(self, source: Source) -> str:
        channel_id = source.url_or_id.strip()
        return f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
