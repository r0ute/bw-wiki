"""Two-phase generator orchestration: index every domain, then render."""

from __future__ import annotations

import logging
import os
import sys
from copy import copy
from pathlib import Path
from time import perf_counter

from . import entity
from .cache.icon import IconCache, copy_site_assets
from .indexer import animal, character, item, merchant, quest
from .renderer import animal as animal_renderer
from .renderer import character as character_renderer
from .renderer import common
from .renderer import item as item_renderer
from .renderer import merchant as merchant_renderer
from .renderer import quest as quest_renderer

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
ASSETS = ROOT / "assets"
ICON_OUT = DOCS / "assets" / "icons"
TIMING_LEVEL = 25
logger = logging.getLogger(__name__)

_LEVEL_COLORS = {
    logging.DEBUG: "\033[36m",
    logging.INFO: "\033[32m",
    logging.WARNING: "\033[33m",
    logging.ERROR: "\033[31m",
    logging.CRITICAL: "\033[1;31m",
    TIMING_LEVEL: "\033[35m",
}


class _LevelColorFormatter(logging.Formatter):
    def __init__(self, use_colors: bool) -> None:
        super().__init__("%(levelname)s: [%(name)s] %(message)s")
        self.use_colors = use_colors

    def format(self, record: logging.LogRecord) -> str:
        if not self.use_colors:
            return super().format(record)
        record = copy(record)
        color = _LEVEL_COLORS.get(record.levelno)
        if color:
            record.levelname = f"{color}{record.levelname}\033[0m"
        return super().format(record)


def configure_logging() -> None:
    logging.addLevelName(TIMING_LEVEL, "TIMING")
    no_color = "NO_COLOR" in os.environ or os.environ.get("TERM", "").lower() == "dumb"
    use_color = not no_color and (
        bool(os.environ.get("FORCE_COLOR"))
        or os.environ.get("GITHUB_ACTIONS", "").lower() == "true"
        or sys.stdout.isatty()
    )
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(_LevelColorFormatter(use_color))
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)


def _timed(label, function, *args):
    started = perf_counter()
    try:
        return function(*args)
    finally:
        logger.log(TIMING_LEVEL, "%s: %.3fs", label, perf_counter() - started)


def main() -> None:
    configure_logging()
    entity.registry.clear()
    icon_cache = IconCache(ASSETS, ICON_OUT)

    # Phase 1: every domain completes discovery and indexing before rendering.
    indexers = (
        ("animals", animal.index),
        ("characters", character.index),
        ("items", item.index),
        ("merchants", merchant.index),
        ("quests", quest.index),
    )
    indexed = {}
    for name, indexer in indexers:
        indexed[name] = _timed(f"indexer.{name}", indexer, ASSETS, entity.registry)

    # Phase 2: renderers receive only the completed index results and shared services.
    renderers = (
        ("animals", animal_renderer.render),
        ("characters", character_renderer.render),
        ("items", item_renderer.render),
        ("merchants", merchant_renderer.render),
        ("quests", quest_renderer.render),
    )
    page_groups = []
    for name, renderer in renderers:
        result = _timed(
            f"renderer.{name}",
            renderer,
            indexed[name],
            DOCS,
            ICON_OUT,
            icon_cache,
            entity.registry,
        )
        page_groups.append(result)

    # Finalize generated Markdown before performing filesystem copies.
    _timed(
        "index-page",
        common.write_index_page,
        DOCS / "index.md",
        page_groups,
        ASSETS / "T_Logo.webp",
    )
    _timed("page-navigation", common.add_page_navigation, DOCS)

    # Copy assets only after all content-generation operations succeed.
    _timed("icons.copy_pending", icon_cache.copy_pending)
    copy_site_assets(ASSETS, DOCS)


if __name__ == "__main__":
    main()
