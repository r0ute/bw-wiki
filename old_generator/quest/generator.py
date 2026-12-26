"""Quest documentation generator orchestration."""

import logging
import re
from dataclasses import replace
from pathlib import Path

from .. import icon
from .markdown import write_category
from .model import Quest, QuestNode
from .scanner import discover_quests

TITLE = "Quests"
logger = logging.getLogger(__name__)


def _slugify(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower())
    return value.strip("-")


def _build_tree(category: str, quests: list[Quest]) -> QuestNode:
    root = QuestNode(name=category)

    for quest in quests:
        node = root

        for part in quest.relative_path:
            key = _slugify(part)

            if not key:
                continue

            node = node.children.setdefault(
                key,
                QuestNode(name=part),
            )

        node.quest = quest

    return root


def _resolve_required_quests(
    quests_by_category: dict[str, list],
) -> None:
    titles = {
        quest.name.casefold(): quest.title
        for quests in quests_by_category.values()
        for quest in quests
    }

    for quests in quests_by_category.values():
        for index, quest in enumerate(quests):
            quests[index] = replace(
                quest,
                required_quests=tuple(
                    titles.get(name.casefold(), name) for name in quest.required_quests
                ),
            )


def generate(
    assets: Path,
    docs: Path,
    icon_out: Path,
    icon_index: icon.IconCache,
) -> dict:
    """Generate all discovered quest categories."""
    quests_by_category = discover_quests(assets)
    _resolve_required_quests(quests_by_category)

    logger.info(
        "Quests indexed: %s",
        sum(len(quests) for quests in quests_by_category.values()),
    )

    quest_docs = docs / "quests"
    quest_docs.mkdir(
        parents=True,
        exist_ok=True,
    )

    pages = []

    for category in quests_by_category:
        slug = category.lower()
        quests = quests_by_category[category]
        tree = _build_tree(
            category,
            quests,
        )

        write_category(
            quest_docs,
            slug,
            tree,
        )

        logger.info("Generated quests/%s.md (%s quests)", slug, len(quests))

        pages.append(
            {
                "title": category,
                "slug": f"quests/{slug}",
            }
        )

    return {
        "title": TITLE,
        "pages": pages,
    }
