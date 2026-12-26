"""Item indexing, category construction, and authoritative entity registration."""

from __future__ import annotations

import logging
from collections import defaultdict
from pathlib import Path

from ..cache.item import AssetCache
from .item_category import CategoryIndex
from .item_scanner import discover_items, load_broken_relationships

logger = logging.getLogger(__name__)


def index(assets_root: Path, registry):
    cache = AssetCache(assets_root)

    category_index = CategoryIndex.from_assets(cache)
    unresolved: list[str] = []
    items = list(discover_items(cache, category_index, unresolved))
    relationships = load_broken_relationships(cache)
    by_parent: dict[str, str] = {}
    by_broken: dict[str, str] = {}
    for broken, (damaged, parent) in relationships.items():
        damaged = damaged or broken
        if parent:
            by_parent[parent] = damaged
        by_broken[damaged] = parent
    for item in items:
        item.damaged_item = by_parent.get(item.stem, "")
        item.unbroken_parent = by_broken.get(item.stem, "")
    by_category = defaultdict(list)
    for item in items:
        by_category[item.category_key].append(item)
    populated_categories = {
        node.key: tuple(
            category_index.nodes[key]
            for key in node.descendant_categories
            if by_category.get(key)
        )
        for node in category_index.nodes.values()
        if node.is_group
    }
    # The item renderer computes destinations from this complete, stable index.
    # Register every item as authoritative before any other renderer runs.
    from .item_paths import item_output_paths

    item_outputs = item_output_paths(
        category_index,
        by_category,
        populated_categories,
        assets_root.parent / "docs",
    )
    for item in items:
        registry.register(
            item.path,
            "item",
            item.name or item.stem,
            item_outputs.get(item.path),
            authoritative=True,
        )
    logger.info("Item definitions indexed: %s", len(items))
    if unresolved:
        logger.warning(
            "Skipped %s item definitions due to invalid or unresolved categories",
            len(unresolved),
        )
        for path in unresolved:
            logger.warning("  %s", path)
    return {
        "cache": cache,
        "category_index": category_index,
        "items": items,
        "by_category": by_category,
        "populated_categories": populated_categories,
        "item_outputs": item_outputs,
        "unresolved": unresolved,
    }
