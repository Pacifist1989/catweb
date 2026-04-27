"""Seed the SQLite DB from seed_sources.yaml.

Usage:
  python scripts/seed_db.py            # add new sources, leave existing rows alone
  python scripts/seed_db.py --reset    # delete all sources first, then seed
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml
from sqlmodel import select

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import Config  # noqa: E402
from app.db import init_db, session_scope  # noqa: E402
from app.models import Source  # noqa: E402


def load_seed(path: Path) -> dict:
    with path.open("r") as fh:
        return yaml.safe_load(fh) or {}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="delete all sources first")
    parser.add_argument(
        "--file", default=str(ROOT / "seed_sources.yaml"), help="path to seed yaml"
    )
    args = parser.parse_args()

    cfg = Config.from_env()
    init_db(cfg)
    data = load_seed(Path(args.file))

    added = skipped = 0
    with session_scope() as session:
        if args.reset:
            for s in session.exec(select(Source)).all():
                session.delete(s)
            print("reset: deleted all existing sources")

        for category, items in data.items():
            for entry in items or []:
                name = entry["name"]
                existing = session.exec(
                    select(Source).where(Source.name == name)
                ).first()
                if existing:
                    skipped += 1
                    continue
                config_json = entry.get("config_json", {})
                if isinstance(config_json, dict):
                    config_json = json.dumps(config_json)
                session.add(
                    Source(
                        name=name,
                        kind=entry["kind"],
                        url_or_id=entry["url_or_id"],
                        category=category,
                        enabled=entry.get("enabled", True),
                        config_json=config_json,
                    )
                )
                added += 1

    print(f"seeded: added={added} skipped={skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
