"""Quest-domain indexing."""
import logging

from ..cache.quest import QuestCache
from .quest_scanner import discover_quests


def index(assets_root, registry):
    cache = QuestCache(assets_root)
    quests = discover_quests(assets_root, cache=cache)
    _resolve_required_quests(quests)
    logging.getLogger(__name__).info(
        "Quests indexed: %s", sum(len(values) for values in quests.values())
    )
    for category, values in quests.items():
        for quest in values:
            registry.register(quest.source, "quest", quest.title)
    return {"cache": cache, "quests": quests}


def _resolve_required_quests(quests_by_category):
    from dataclasses import replace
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
                    titles.get(name.casefold(), name)
                    for name in quest.required_quests
                ),
            )
