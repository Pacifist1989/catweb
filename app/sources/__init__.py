from __future__ import annotations

from .base import BaseSource, ItemDTO
from .headless import HeadlessSource
from .reddit import RedditSource
from .rss import RssSource
from .youtube import YouTubeSource

REGISTRY: dict[str, type[BaseSource]] = {
    "rss": RssSource,
    "youtube": YouTubeSource,
    "reddit": RedditSource,
    "headless": HeadlessSource,
}


def get_source(kind: str) -> BaseSource:
    cls = REGISTRY.get(kind)
    if cls is None:
        raise ValueError(f"Unknown source kind: {kind}")
    return cls()


__all__ = ["BaseSource", "ItemDTO", "REGISTRY", "get_source"]
