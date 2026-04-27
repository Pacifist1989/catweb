from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel, UniqueConstraint


class Source(SQLModel, table=True):
    __tablename__ = "source"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    kind: str  # rss | youtube | reddit | headless
    url_or_id: str
    category: str  # ai | world
    enabled: bool = True
    config_json: str = "{}"  # selectors, profile, site_key for headless
    last_fetched_at: Optional[datetime] = None
    last_status: Optional[str] = None
    consecutive_failures: int = 0


class Item(SQLModel, table=True):
    __tablename__ = "item"
    __table_args__ = (
        UniqueConstraint("source_id", "guid", name="uq_item_source_guid"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    source_id: int = Field(foreign_key="source.id", index=True)
    guid: str
    title: str
    url: str
    author: Optional[str] = None
    published_at: Optional[datetime] = Field(default=None, index=True)
    summary: Optional[str] = None
    content_html: Optional[str] = None
    fetched_at: datetime = Field(default_factory=datetime.utcnow)
    read_at: Optional[datetime] = Field(default=None, index=True)
