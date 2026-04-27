from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from ...models import Source
    from ..base import ItemDTO


class SiteAdapter(Protocol):
    def fetch(self, page: "Page", source: "Source", config: dict) -> "list[ItemDTO]": ...


def get_adapter(site_key: str) -> Any:
    if site_key == "x":
        from . import x

        return x  # type: ignore[return-value]
    if site_key == "nyt":
        from . import nyt

        return nyt  # type: ignore[return-value]
    raise ValueError(f"Unknown site_key: {site_key}")
