from __future__ import annotations

import logging
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import Any

from ..cache.icon import find_icon
from .common import page_front_matter

NON_SLUG = re.compile(r"[^a-z0-9]+")


def _cell(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, bool):
        return "Yes" if value else "No"

    if isinstance(value, float):
        value = format(Decimal(str(value)).normalize(), "f")

    return str(value).replace("|", r"\|").replace("\r\n", "\n").replace("\n", "<br>")


def _profession_slug(value: str) -> str:
    return NON_SLUG.sub("-", value.casefold()).strip("-") or "unknown"


def render_merchant_profession_page(
    profession: str,
    merchants: list[dict[str, Any]],
) -> str:
    """Render one profession page with one table per merchant."""
    title = merchants[0]["profession_title"] if merchants else f"{profession} Merchants"

    description = (
        f"Browse Bellwright {title.lower()} merchants, including "
        "trade offers, available items, quantities, prices, and locations."
    )

    lines = [
        *page_front_matter(title, description),
        f"# {title}",
        '{: data-pagefind-meta="title"}',
        "",
    ]

    entries = sorted(
        merchants,
        key=lambda merchant: (
            merchant["title"].casefold(),
            merchant["location"].casefold(),
            merchant["npc"].casefold(),
        ),
    )

    for merchant in entries:
        columns = [
            ("Icon", "icon"),
            ("Item", "item"),
        ]

        if merchant.get("is_animal_merchant", False):
            columns.append(("Breed", "breed"))

        columns.extend(
            [
                ("Action", "action"),
                ("Quantity", "quantity"),
                ("Price", "price"),
            ]
        )

        if not merchant.get("is_animal_merchant", False):
            columns.append(("Probability weight", "probability_weight"))

        lines.extend(
            [
                f"## {_cell(merchant['title'])}",
                "",
            ]
        )

        if merchant["npc"]:
            lines.append(f"**NPC:** {_cell(merchant['npc'])}")

        if merchant["location"]:
            lines.append(f"**Location:** {_cell(merchant['location'])}")

        lines.extend(
            [
                "",
                "| " + " | ".join(label for label, _ in columns) + " |",
                "| " + " | ".join("---" for _ in columns) + " |",
            ]
        )

        for offer in merchant["offers"]:
            lines.append(
                "| "
                + " | ".join(_cell(offer.get(key, "")) for _, key in columns)
                + " |"
            )

        lines.append("")

    if not entries:
        lines.extend(["*No merchants found.*", ""])

    return "\n".join(lines).rstrip() + "\n"


def write_merchant_pages(
    docs: Path,
    merchants: list[dict[str, Any]],
    registry=None,
) -> list[dict[str, str]]:
    """Write profession pages and return their index entries."""
    grouped: dict[str, list[dict[str, Any]]] = {}

    for merchant in merchants:
        grouped.setdefault(merchant["profession"], []).append(merchant)

    output = docs / "merchants"
    pages = []

    for profession in sorted(grouped, key=str.casefold):
        entries = grouped[profession]
        slug = _profession_slug(profession)
        page = output / f"{slug}.md"

        if registry is not None:
            for merchant in entries:
                for offer in merchant.get("offers", []):
                    asset_path = offer.get("asset_path")
                    entity = registry.get(asset_path) if asset_path else None
                    if entity is None:
                        continue
                    offer["item"] = entity.display_name
                    if entity.destination is not None:
                        href = registry.resolve_link(
                            asset_path, page
                        ).removesuffix(".md")
                        label = entity.display_name.replace(
                            "[", r"\["
                        ).replace("]", r"\]")
                        offer["item"] = f"[{label}]({href})"

        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(
            render_merchant_profession_page(profession, entries),
            encoding="utf-8",
        )

        pages.append(
            {
                "title": entries[0]["profession_title"],
                "slug": f"merchants/{slug}",
            }
        )

    return pages


def render(indexed, docs: Path, icon_out: Path, icon_index, registry) -> dict:
    merchants = indexed["merchants"]
    for merchant in merchants:
        for offer in merchant["offers"]:
            icon_path = find_icon(offer.get("icon_properties", {}), icon_index)
            if icon_path is None:
                offer["icon"] = ""
            else:
                destination = icon_index.queue_copy(icon_path, icon_out)
                offer["icon"] = (
                    f"![{offer['item']}](../assets/icons/{destination.name})"
                )
    if indexed["unresolved"]:
        logger = logging.getLogger(__name__)
        logger.warning(
            "Unresolved merchant profession references: %s",
            len(indexed["unresolved"]),
        )
        for reference in indexed["unresolved"]:
            logger.warning("  %s", reference)
    pages = write_merchant_pages(docs, merchants, registry)
    counts = Counter(merchant["profession"] for merchant in merchants)
    logger = logging.getLogger(__name__)
    logger.info(
        "Merchants indexed: %s across %s professions",
        len(merchants),
        len(pages),
    )
    for page in pages:
        logger.info(
            "Generated %s.md (%s merchants)",
            page["slug"],
            counts.get(page["title"], 0),
        )
    return {"title": "Merchants", "pages": pages}
