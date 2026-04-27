from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlmodel import Session, SQLModel, create_engine
from sqlalchemy import Engine

from . import models  # noqa: F401  ensures tables are registered
from .config import Config


_engine: Engine | None = None


def init_db(cfg: Config) -> Engine:
    global _engine
    url = f"sqlite:///{cfg.db_path}"
    _engine = create_engine(
        url,
        echo=False,
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(_engine)
    return _engine


def get_engine() -> Engine:
    if _engine is None:
        raise RuntimeError("DB not initialised. Call init_db() first.")
    return _engine


@contextmanager
def session_scope() -> Iterator[Session]:
    with Session(get_engine()) as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
