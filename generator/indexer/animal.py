"""Animal-domain discovery and model construction (indexing phase only)."""

from __future__ import annotations

from ..cache.animal import AnimalCache
from . import animal_scanner


def index(assets_root, registry):
    cache = AnimalCache(assets_root)
    livestock = animal_scanner.discover_livestock(cache)
    breeds = animal_scanner.discover_horse_breeds(cache)
    tiers = animal_scanner.discover_horse_tiers(cache)
    traits = animal_scanner.discover_horse_traits(cache)
    quest_animals = animal_scanner.discover_quest_animals(cache)
    # Prime all source data required by rendering before the phase boundary.
    skills = cache.animal_skill_templates()
    equipment = cache.animal_equipment_templates()
    facilities = cache.husbandry_facilities()
    animal_paths = (
        *facilities,
        *cache.animal_templates(),
        *cache.horse_breeds(),
        *cache.horse_tiers(),
        *cache.horse_traits(),
        *cache.quest_animals(),
        *skills,
        *equipment,
    )
    for path in animal_paths:
        cache.objects(path)
        registry.register(path, "animal", path.stem, authoritative=True)
    return {
        "cache": cache,
        "livestock": livestock,
        "breeds": breeds,
        "tiers": tiers,
        "traits": traits,
        "quest_animals": quest_animals,
        "skills": skills,
        "equipment": equipment,
    }
