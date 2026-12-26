import logging
from collections import Counter
from pathlib import Path
from typing import Any

from .. import icon
from .cache import MerchantCache
from .markdown import write_merchant_pages
from .scanner import discover_merchants

logger = logging.getLogger(__name__)


def generate(
    assets: Path,
    docs: Path,
    icon_out: Path,
    icon_index: icon.IconCache,
) -> dict[str, Any]:
    """Generate documentation pages for merchant professions."""
    unresolved_professions: list[str] = []

    merchants = discover_merchants(
        MerchantCache(assets),
        unresolved_professions,
    )

    for merchant in merchants:
        for offer in merchant["offers"]:
            properties = offer.get("icon_properties", {})
            icon_path = icon.find_icon(properties, icon_index)

            if icon_path is None:
                offer["icon"] = ""
                continue

            destination = icon_index.queue_copy(icon_path, icon_out)

            offer["icon"] = f"![{offer['item']}](../assets/icons/{destination.name})"

    if unresolved_professions:
        logger.warning(
            "Unresolved merchant profession references: %s",
            len(unresolved_professions),
        )

        for reference in unresolved_professions:
            logger.warning("  %s", reference)

    pages = write_merchant_pages(docs, merchants)
    merchant_counts = Counter(merchant["profession"] for merchant in merchants)

    logger.info(
        "Merchants indexed: %s across %s professions",
        len(merchants),
        len(pages),
    )

    for page in pages:
        profession = page["title"]
        count = merchant_counts.get(profession, 0)
        logger.info("Generated %s.md (%s merchants)", page["slug"], count)

    return {
        "title": "Merchants",
        "pages": pages,
    }
