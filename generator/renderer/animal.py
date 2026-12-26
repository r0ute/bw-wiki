from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from ..cache import icon
from ..cache.animal import AnimalCache, display_reference, text_value
from ..indexer.animal_model import (
    HorseBreed,
    HorseTier,
    HorseTrait,
    Livestock,
    QuestAnimal,
)
from .common import page_front_matter


def _cell(value: Any) -> str:
    if value is None:
        return ""

    return str(value).replace("|", r"\|").replace("\n", "<br>")


def _table(headers: list[str], rows: list[dict[str, Any]]) -> list[str]:
    if not rows:
        return []

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]

    lines.extend(
        "| " + " | ".join(_cell(row.get(header, "")) for header in headers) + " |"
        for row in rows
    )
    lines.append("")

    return lines


def _write_page(
    path: Path,
    title: str,
    description: str,
    sections: list[str],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        *page_front_matter(title, description),
        f"# {title}",
        '{: data-pagefind-meta="title"}',
        "",
        *sections,
    ]

    path.write_text(
        "\n".join(lines).rstrip() + "\n",
        encoding="utf-8",
    )


def _icon_cell(
    properties: dict[str, Any],
    icon_index: icon.IconCache,
    icon_out: Path,
    prefix: str,
    alt: str,
) -> str:
    source = icon.find_icon(properties, icon_index)

    if source is None:
        return ""

    copied = icon_index.queue_copy(source, icon_out)

    return f"![{alt}]({prefix}assets/icons/{copied.name})"


def write_livestock_page(
    output: Path,
    animals: list[Livestock],
    cache: AnimalCache,
    icon_index: icon.IconCache,
    icon_out: Path,
) -> None:
    rows = []

    for animal in animals:
        icon_html = _icon_cell(
            animal.properties,
            icon_index,
            icon_out,
            "../",
            animal.name,
        )

        rows.append(
            {
                "Icon": icon_html,
                "Animal": animal.name,
                "Price": animal.price,
                "Lifespan (days)": animal.lifespan,
                "Young stage (days)": animal.cub_stage,
                "Male": animal.male,
                "Female": animal.female,
                "Young": animal.cub,
                "Manure amount": animal.manure_amount,
                "Manure interval": animal.manure_interval,
                "Housing wander distance": animal.wandering_distance,
            }
        )

    sections = [
        "## Livestock",
        "",
    ]

    sections.extend(
        _table(
            [
                "Icon",
                "Animal",
                "Price",
                "Lifespan (days)",
                "Young stage (days)",
                "Male",
                "Female",
                "Young",
                "Manure amount",
                "Manure interval",
                "Housing wander distance",
            ],
            rows,
        )
    )

    facilities = []

    for path in cache.husbandry_facilities():
        if path.stem == "HorseBreedingHusbandryFacility":
            continue

        props = cache.properties(path)
        name = text_value(props.get("FacilityName")) or path.stem
        consumed = display_reference(props.get("ConsumedItem"))
        outputs = props.get("PossibleOutputs")
        output_text = []

        if isinstance(outputs, list):
            for entry in outputs:
                if isinstance(entry, dict):
                    item = display_reference(entry.get("Key"))
                    amount = entry.get("Value")

                    if item:
                        output_text.append(
                            f"{item} × {amount}" if amount is not None else item
                        )

        facilities.append(
            {
                "Facility": name,
                "Consumed item": consumed,
                "Configured possible outputs": ", ".join(output_text),
                "Investment cost": props.get("InvestmentCost", ""),
                "Construction points": props.get("ConstructionPointsCost", ""),
            }
        )

    sections.extend(
        [
            "## Husbandry Facilities",
            "",
        ]
    )

    sections.extend(
        _table(
            [
                "Facility",
                "Consumed item",
                "Configured possible outputs",
                "Investment cost",
                "Construction points",
            ],
            facilities,
        )
    )

    _write_page(
        output,
        "Livestock",
        "Livestock prices, lifecycle stages, breeding names, manure production, "
        "and husbandry facilities.",
        sections,
    )


def write_horses_page(
    output: Path,
    breeds: list[HorseBreed],
    tiers: list[HorseTier],
    traits: list[HorseTrait],
    cache: AnimalCache,
    icon_index: icon.IconCache,
    icon_out: Path,
) -> None:
    stat_names = list(dict.fromkeys(name for breed in breeds for name in breed.stats))

    breed_rows = []

    for breed in breeds:
        breed_rows.append(
            {
                "Breed": breed.name,
                "Price": breed.price,
                **{name: breed.stats.get(name, "") for name in stat_names},
                "Default traits": "\n".join(breed.default_traits),
            }
        )

    sections = [
        "## Breeds",
        "",
    ]

    sections.extend(
        _table(
            ["Breed", "Price", *stat_names, "Default traits"],
            breed_rows,
        )
    )

    tier_rows = list(
        {
            (
                tier.tier,
                tier.skills,
                tier.equipment,
            ): {
                "Tier": tier.tier,
                "Skill template": tier.skills,
                "Starting equipment": tier.equipment,
            }
            for tier in tiers
        }.values()
    )

    sections.extend(
        [
            "## Horse Tiers",
            "",
        ]
    )

    sections.extend(
        _table(
            [
                "Tier",
                "Skill template",
                "Starting equipment",
            ],
            tier_rows,
        )
    )

    horse_facilities = []

    for path in cache.husbandry_facilities():
        if path.stem != "HorseBreedingHusbandryFacility":
            continue

        props = cache.properties(path)
        outputs = props.get("PossibleOutputs")
        output_text = []

        if isinstance(outputs, list):
            for entry in outputs:
                if isinstance(entry, dict):
                    item = display_reference(entry.get("Key"))
                    amount = entry.get("Value")

                    if item:
                        output_text.append(
                            f"{item} × {amount}" if amount is not None else item
                        )

        horse_facilities.append(
            {
                "Facility": text_value(props.get("FacilityName")) or path.stem,
                "Consumed item": display_reference(props.get("ConsumedItem")),
                "Configured possible outputs": ", ".join(output_text),
                "Investment cost": props.get("InvestmentCost", ""),
                "Construction points": props.get("ConstructionPointsCost", ""),
            }
        )

    if horse_facilities:
        sections.extend(
            [
                "## Horse Husbandry",
                "",
            ]
        )

        sections.extend(
            _table(
                [
                    "Facility",
                    "Consumed item",
                    "Configured possible outputs",
                    "Investment cost",
                    "Construction points",
                ],
                horse_facilities,
            )
        )

    trait_rows = []

    for trait in traits:
        icon_html = _icon_cell(
            trait.properties,
            icon_index,
            icon_out,
            "../",
            trait.name,
        )

        incompatible = trait.properties.get("IncompatibleTraits")
        incompatible_names = []

        if isinstance(incompatible, list):
            for reference in incompatible:
                name = display_reference(reference)

                if name and name not in incompatible_names:
                    incompatible_names.append(name)

        polarity = str(trait.properties.get("Polarity", "")).rsplit("::", 1)[-1]

        if polarity not in ("Positive", "Negative"):
            polarity = "Not specified"

        trait_rows.append(
            {
                "Icon": icon_html,
                "Trait": trait.name,
                "Polarity": polarity,
                "Description": trait.description,
                "Effects": "\n".join(trait.effects),
                "Incompatible traits": "\n".join(incompatible_names),
            }
        )

    sections.extend(
        [
            "## Traits",
            "",
        ]
    )

    sections.extend(
        _table(
            [
                "Icon",
                "Trait",
                "Polarity",
                "Description",
                "Effects",
                "Incompatible traits",
            ],
            trait_rows,
        )
    )

    _write_page(
        output,
        "Horses",
        "Horse breed prices and stats, tier templates, breeding facilities, "
        "and traits.",
        sections,
    )


def _skill_template_name(path: Path) -> str:
    return path.stem


def _skill_range(value: Any) -> str:
    if not isinstance(value, dict):
        return ""

    minimum = value.get("Min")
    maximum = value.get("Max")

    if minimum is None or maximum is None:
        return ""

    return f"{minimum}–{maximum}"


def write_animal_skills_page(
    output: Path,
    cache: AnimalCache,
    icon_index: icon.IconCache,
    icon_out: Path,
) -> int:
    rows = []
    template_count = 0

    for path in cache.animal_skill_templates():
        props = cache.properties(path)
        skill_levels = props.get("SkillLevels")
        potential_levels = props.get("PotentialMaxSkillLevels")

        if not isinstance(skill_levels, list):
            continue

        potential_by_skill = {}

        if isinstance(potential_levels, list):
            for entry in potential_levels:
                if not isinstance(entry, dict):
                    continue

                key = entry.get("Key")

                if isinstance(key, str):
                    potential_by_skill[key] = entry.get("Value", "")

        template_count += 1
        animal = path.parent.name
        template = _skill_template_name(path)

        animal_path = cache.animals_root / f"{animal}Template.json"
        animal_properties = cache.properties(animal_path)
        icon_html = _icon_cell(
            animal_properties,
            icon_index,
            icon_out,
            "../",
            animal,
        )

        skills = []

        for entry in skill_levels:
            if not isinstance(entry, dict):
                continue

            key = entry.get("Key")

            if not isinstance(key, str):
                continue

            skill = key.rsplit("::", 1)[-1]
            starting_range = _skill_range(entry.get("Value"))
            potential = potential_by_skill.get(key, "")

            details = [f"{skill}: {starting_range}"]

            if potential != "":
                details.append(f"max {potential}")

            skills.append(" ".join(details))

        rows.append(
            {
                "Icon": icon_html,
                "Animal": animal,
                "Skill template": template,
                "Skills": "\n".join(skills),
            }
        )

    sections = []

    sections.extend(
        _table(
            [
                "Icon",
                "Animal",
                "Skill template",
                "Skills",
            ],
            rows,
        )
    )

    _write_page(
        output,
        "Animal Skills",
        "Animal skill templates with starting skill ranges "
        "and potential maximum levels.",
        sections,
    )

    return template_count


def _equipment_template_name(path: Path) -> str:
    return path.stem


def _equipment_probability(value: Any) -> str:
    if not isinstance(value, (int, float)):
        return ""

    return f"{value:.0%}"


def _equipment_amount(value: Any) -> str:
    if not isinstance(value, dict):
        return ""

    minimum = value.get("Min")
    maximum = value.get("Max")

    if minimum is None or maximum is None:
        return ""

    if minimum == maximum:
        return str(minimum)

    return f"{minimum}–{maximum}"


def write_animal_equipment_page(
    output: Path,
    cache: AnimalCache,
) -> int:
    horse_rows = []
    inventory_rows = []
    template_count = 0

    for path in cache.animal_equipment_templates():
        props = cache.properties(path)

        if not props:
            continue

        template = _equipment_template_name(path)
        horse_items = []

        for entries in props.values():
            if not isinstance(entries, list):
                continue

            for entry in entries:
                if not isinstance(entry, dict):
                    continue

                if "ItemTemplate" not in entry or "Probability" not in entry:
                    continue

                item = display_reference(entry.get("ItemTemplate"))

                if not item:
                    continue

                probability = _equipment_probability(entry.get("Probability"))
                horse_items.append(f"{item}: {probability}")

        if horse_items:
            template_count += 1
            horse_rows.append(
                {
                    "Equipment template": template,
                    "Item (Probability)": "<br>".join(horse_items),
                }
            )
            continue

        inventory_items = props.get("InventoryItems")

        if isinstance(inventory_items, list):
            template_count += 1

            for entry in inventory_items:
                if not isinstance(entry, dict):
                    continue

                item = display_reference(entry.get("ItemTemplate"))

                if not item:
                    continue

                inventory_rows.append(
                    {
                        "Equipment template": template,
                        "Item": item,
                        "Chance": _equipment_probability(entry.get("Chance")),
                        "Amount": _equipment_amount(entry.get("AmountRange")),
                    }
                )

    sections = []

    if horse_rows:
        sections.extend(
            [
                "## Horse Starting Gear",
                "",
            ]
        )

        sections.extend(
            _table(
                [
                    "Equipment template",
                    "Item (Probability)",
                ],
                horse_rows,
            )
        )

    if inventory_rows:
        sections.extend(
            [
                "## Animal Starting Equipment",
                "",
            ]
        )

        sections.extend(
            _table(
                [
                    "Equipment template",
                    "Item",
                    "Chance",
                    "Amount",
                ],
                inventory_rows,
            )
        )

    _write_page(
        output,
        "Animal Equipment",
        "Horse starting gear and animal starting equipment templates, "
        "including items, probabilities, and quantities.",
        sections,
    )

    return template_count


def write_quest_animals_page(
    output: Path,
    animals: list[QuestAnimal],
) -> None:
    rows = [
        {
            "Animal": animal.name,
            "Species": animal.species,
            "Breed": animal.breed,
            "Life stage": animal.life_stage,
            "Gender": animal.gender,
            "Skill template": animal.skills,
            "Starting equipment": animal.equipment,
            "Special properties": "\n".join(animal.special),
        }
        for animal in animals
    ]

    sections = []

    sections.extend(
        _table(
            [
                "Animal",
                "Species",
                "Breed",
                "Life stage",
                "Gender",
                "Skill template",
                "Starting equipment",
                "Special properties",
            ],
            rows,
        )
    )

    _write_page(
        output,
        "Quest Animals",
        "Named quest animals, including species, breed, life stage, "
        "skills, equipment, and special properties.",
        sections,
    )


def render(
    indexed, docs: Path, icon_out: Path, icon_index: icon.IconCache, registry
) -> dict:
    """Render all animal pages from the indexed animal cache and models."""
    cache = indexed["cache"]
    output = docs / "animals"
    output.mkdir(parents=True, exist_ok=True)
    write_livestock_page(
        output / "livestock.md",
        indexed["livestock"],
        cache,
        icon_index,
        icon_out,
    )
    write_horses_page(
        output / "horses.md",
        indexed["breeds"],
        indexed["tiers"],
        indexed["traits"],
        cache,
        icon_index,
        icon_out,
    )
    skills_count = write_animal_skills_page(
        output / "skills.md", cache, icon_index, icon_out
    )
    equipment_count = write_animal_equipment_page(output / "equipment.md", cache)
    write_quest_animals_page(output / "quest-animals.md", indexed["quest_animals"])
    logging.getLogger(__name__).info(
        "Animals: livestock=%s, breeds=%s, tiers=%s, traits=%s, "
        "skill templates=%s, equipment templates=%s, quest=%s",
        len(indexed["livestock"]),
        len(indexed["breeds"]),
        len(indexed["tiers"]),
        len(indexed["traits"]),
        skills_count,
        equipment_count,
        len(indexed["quest_animals"]),
    )
    return {
        "title": "Animals",
        "pages": [
            {"title": "Livestock", "slug": "animals/livestock"},
            {"title": "Horses", "slug": "animals/horses"},
            {"title": "Animal Skills", "slug": "animals/skills"},
            {"title": "Animal Equipment", "slug": "animals/equipment"},
            {"title": "Quest Animals", "slug": "animals/quest-animals"},
        ],
    }
