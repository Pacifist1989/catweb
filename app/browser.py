from __future__ import annotations

import logging
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterator, Optional

if TYPE_CHECKING:
    from playwright.sync_api import Browser, Page

from .config import Config

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_playwright: Any = None
_browser: Any = None


def _ensure_browser() -> "Browser":
    global _playwright, _browser
    with _lock:
        if _browser is None or not _browser.is_connected():
            from playwright.sync_api import sync_playwright

            logger.info("Starting Playwright + Chromium")
            _playwright = sync_playwright().start()
            _browser = _playwright.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-blink-features=AutomationControlled",
                ],
            )
        return _browser


def shutdown_browser() -> None:
    global _playwright, _browser
    with _lock:
        if _browser is not None:
            try:
                _browser.close()
            except Exception:
                pass
            _browser = None
        if _playwright is not None:
            try:
                _playwright.stop()
            except Exception:
                pass
            _playwright = None


@contextmanager
def page_for(cfg: Config, profile: Optional[str] = None) -> "Iterator[Page]":
    """Yield a fresh Page in a fresh BrowserContext, optionally with a logged-in profile."""
    browser = _ensure_browser()
    context_kwargs: dict = {"user_agent": cfg.user_agent}
    if profile:
        state_path = Path(cfg.profiles_dir) / profile / "state.json"
        if state_path.exists():
            context_kwargs["storage_state"] = str(state_path)
        else:
            raise FileNotFoundError(
                f"Cookie profile '{profile}' not found at {state_path}. "
                f"Run scripts/login.py to create it."
            )
    context = browser.new_context(**context_kwargs)
    context.set_default_timeout(cfg.headless_timeout_seconds * 1000)
    try:
        from playwright_stealth import stealth_sync  # type: ignore
    except Exception:
        stealth_sync = None  # type: ignore

    page = context.new_page()
    if stealth_sync is not None:
        try:
            stealth_sync(page)
        except Exception as exc:
            logger.debug("playwright-stealth failed: %s", exc)
    try:
        yield page
    finally:
        try:
            context.close()
        except Exception:
            pass
