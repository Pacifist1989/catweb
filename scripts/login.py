"""Interactive login: opens a headed Chromium window so you can log into a site,
then saves the storage state (cookies + localStorage) for later headless reuse.

Usage:
  python scripts/login.py --profile nyt --start-url https://www.nytimes.com/

The browser stays open until you press Enter in the terminal — at that point
your cookies are saved to $PROFILES_DIR/<profile>/state.json.

Run inside Docker with:
  docker compose run --rm -it -e DISPLAY=$DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix \\
    app python scripts/login.py --profile nyt --start-url https://www.nytimes.com/
or simply on the host with Playwright installed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from app.config import Config  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", required=True, help="profile name (e.g. nyt, x, ft)")
    parser.add_argument("--start-url", required=True, help="URL to open for login")
    args = parser.parse_args()

    cfg = Config.from_env()
    profile_dir = Path(cfg.profiles_dir) / args.profile
    profile_dir.mkdir(parents=True, exist_ok=True)
    state_path = profile_dir / "state.json"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context_kwargs = {"user_agent": cfg.user_agent}
        if state_path.exists():
            context_kwargs["storage_state"] = str(state_path)
            print(f"existing state loaded from {state_path}")
        context = browser.new_context(**context_kwargs)
        page = context.new_page()
        page.goto(args.start_url)
        print(f"\nlog in inside the Chromium window. when done, press Enter here.")
        try:
            input()
        except (KeyboardInterrupt, EOFError):
            print("\naborted, not saving state.")
            browser.close()
            return 1
        context.storage_state(path=str(state_path))
        print(f"saved storage state -> {state_path}")
        browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
