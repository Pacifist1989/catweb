from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    secret_key: str
    data_dir: Path
    db_path: Path
    profiles_dir: Path
    fetch_interval_minutes: int
    headless_timeout_seconds: int
    max_consecutive_failures: int
    user_agent: str
    scheduler_enabled: bool

    @classmethod
    def from_env(cls) -> "Config":
        load_dotenv()
        data_dir = Path(os.getenv("DATA_DIR", "./data"))
        db_path = Path(os.getenv("DB_PATH", str(data_dir / "news.db")))
        profiles_dir = Path(os.getenv("PROFILES_DIR", str(data_dir / "profiles")))
        data_dir.mkdir(parents=True, exist_ok=True)
        profiles_dir.mkdir(parents=True, exist_ok=True)
        return cls(
            secret_key=os.getenv("SECRET_KEY", "dev-secret-change-me"),
            data_dir=data_dir,
            db_path=db_path,
            profiles_dir=profiles_dir,
            fetch_interval_minutes=int(os.getenv("FETCH_INTERVAL_MINUTES", "15")),
            headless_timeout_seconds=int(os.getenv("HEADLESS_TIMEOUT_SECONDS", "30")),
            max_consecutive_failures=int(os.getenv("MAX_CONSECUTIVE_FAILURES", "5")),
            user_agent=os.getenv("USER_AGENT", "catweb-news/0.1"),
            scheduler_enabled=os.getenv("SCHEDULER_ENABLED", "1") == "1",
        )
