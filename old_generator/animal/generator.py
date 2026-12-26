import logging
from pathlib import Path

from .. import icon
from .cache import AnimalCache
from .markdown import (
    write_animal_equipment_page,
    write_animal_skills_page,
    write_horses_page,
    write_livestock_page,
    write_quest_animals_page,
)
from .scanner import (
    discover_horse_breeds,
    discover_horse_tiers,
    discover_horse_traits,
    discover_livestock,
    discover_quest_animals,
)

TITLE = "Animals"
logger = logging.getLogger(__name__)


def generate(
    assets: Path,
    docs: Path,
    icon_out: Path,
    icon_index: "icon.IconCache",
) -> dict:
    """Generate the livestock, horse, and quest-animal reference pages."""
    cache = AnimalCache(assets)
    animal_docs = docs / "animals"
    animal_docs.mkdir(parents=True, exist_ok=True)

    livestock = discover_livestock(cache)
    breeds = discover_horse_breeds(cache)
    tiers = discover_horse_tiers(cache)
    traits = discover_horse_traits(cache)
    quest_animals = discover_quest_animals(cache)

    write_livestock_page(
        animal_docs / "livestock.md",
        livestock,
        cache,
        icon_index,
        icon_out,
    )
    write_horses_page(
        animal_docs / "horses.md",
        breeds,
        tiers,
        traits,
        cache,
        icon_index,
        icon_out,
    )

    skill_template_count = write_animal_skills_page(
        animal_docs / "skills.md",
        cache,
        icon_index,
        icon_out,
    )
    equipment_template_count = write_animal_equipment_page(
        animal_docs / "equipment.md",
        cache,
    )

    write_quest_animals_page(
        animal_docs / "quest-animals.md",
        quest_animals,
    )

    logger.info(
        "Animals: "
        "livestock=%s, "
        "breeds=%s, "
        "tiers=%s, "
        "traits=%s, "
        "skill templates=%s, "
        "equipment templates=%s, "
        "quest=%s",
        len(livestock),
        len(breeds),
        len(tiers),
        len(traits),
        skill_template_count,
        equipment_template_count,
        len(quest_animals),
    )

    return {
        "title": TITLE,
        "pages": [
            {"title": "Livestock", "slug": "animals/livestock"},
            {"title": "Horses", "slug": "animals/horses"},
            {"title": "Animal Skills", "slug": "animals/skills"},
            {"title": "Animal Equipment", "slug": "animals/equipment"},
            {"title": "Quest Animals", "slug": "animals/quest-animals"},
        ],
    }
