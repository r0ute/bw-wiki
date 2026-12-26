from __future__ import annotations

from typing import Any

from ..cache.animal import AnimalCache, display_reference, reference_name, text_value
from .animal_model import HorseBreed, HorseTier, HorseTrait, Livestock, QuestAnimal


def discover_livestock(cache: AnimalCache) -> list[Livestock]:
    result = []

    for path in cache.animal_templates():
        props = cache.properties(path)

        result.append(
            Livestock(
                name=text_value(props.get("Name"))
                or path.stem.removesuffix("Template"),
                price=props.get("DefaultPrice", ""),
                lifespan=props.get("LifeSpanDaysPeriod", ""),
                cub_stage=props.get("CubStageDaysPeriod", ""),
                male=text_value(props.get("MaleName")),
                female=text_value(props.get("FemaleName")),
                cub=text_value(props.get("CubName")),
                manure_amount=props.get("ManureAmount", ""),
                manure_interval=props.get("ManureInterval", ""),
                wandering_distance=props.get("MaxHousingWanderingDistance", ""),
                properties=props,
            )
        )

    return result


def discover_horse_breeds(cache: AnimalCache) -> list[HorseBreed]:
    result = []

    for path in cache.horse_breeds():
        props = cache.properties(path)
        traits = props.get("Traits")
        standard = props.get("Standard")

        default_traits = (
            tuple(name for item in traits if (name := display_reference(item)))
            if isinstance(traits, list)
            else ()
        )

        stats = (
            {key: value for key, value in standard.items()}
            if isinstance(standard, dict)
            else {}
        )

        result.append(
            HorseBreed(
                name=text_value(props.get("Name")) or path.stem.removesuffix("Breed"),
                price=props.get("DefaultPrice", ""),
                stats=stats,
                default_traits=default_traits,
            )
        )

    return result


def discover_horse_tiers(cache: AnimalCache) -> list[HorseTier]:
    result = []

    for path in cache.horse_tiers():
        props = cache.properties(path)
        breed = display_reference(props.get("Breed")) or path.parent.name
        tier = path.stem.removesuffix("Template").split("Tier", 1)[0]

        skills = display_reference(props.get("AnimalSkillTemplate"))
        equipment = display_reference(props.get("AnimalStartingEquipmentTemplate"))

        result.append(
            HorseTier(
                breed=breed,
                tier=tier,
                skills=skills,
                equipment=equipment,
            )
        )

    return result


def _number_display(value: Any) -> str:
    if isinstance(value, (int, float)):
        return f"{value:g}"

    return str(value)


def _trait_effects(
    props: dict[str, Any],
    status_effects: dict[str, dict[str, Any]],
) -> tuple[str, ...]:
    effects = []

    modifiers = props.get("StatModifiers")

    if isinstance(modifiers, list):
        for modifier in modifiers:
            if not isinstance(modifier, dict):
                continue

            stat = str(modifier.get("Key", "")).rsplit("::", 1)[-1]
            value = modifier.get("Value")

            if not stat or not isinstance(value, dict):
                continue

            multiplier = value.get("Multiplier")
            additive = value.get("Additive")
            parts = []

            if isinstance(multiplier, (int, float)) and multiplier != 1:
                parts.append(f"×{multiplier:g}")

            if isinstance(additive, (int, float)) and additive:
                parts.append(f"{additive:+g}")

            if parts:
                effects.append(f"{stat}: {' '.join(parts)}")

    for key, label in (
        ("Heritability", "Heritability"),
        ("StressGainMultiplier", "Stress gain multiplier"),
        ("MutationWeight", "Mutation weight"),
    ):
        value = props.get(key)

        if isinstance(value, (int, float)):
            display = (
                f"{value * 100:g}%" if key == "Heritability" else _number_display(value)
            )
            effects.append(f"{label}: {display}")

    mutation_multiplier = props.get("MutationChanceMultiplier")

    if isinstance(mutation_multiplier, (int, float)):
        effects.append(f"Mutation chance multiplier: {mutation_multiplier:g}×")

    tier_line = text_value(props.get("TierLine"))

    if tier_line:
        effects.append(f"Trait line: {tier_line}")

    tier = props.get("Tier")

    if isinstance(tier, (int, float)):
        effects.append(f"Trait tier: {_number_display(tier)}")

    name_word = text_value(props.get("NameWord"))

    if name_word:
        effects.append(f"Naming word: {name_word}")

    raw_status_effects = props.get("StatusEffects")

    if isinstance(raw_status_effects, list):
        for reference in raw_status_effects:
            name = reference_name(reference)

            if not name:
                continue

            status = status_effects.get(name)

            if not status:
                effects.append(f"Status effect: {name}")
                continue

            action = str(status.get("ActionType", "")).rsplit("::", 1)[-1]
            modifier = str(status.get("ModifierType", "")).rsplit("::", 1)[-1]
            value = status.get("Value")

            details = []

            if action:
                details.append(action)

            if isinstance(value, (int, float)):
                if modifier == "AccumulativeMultiplier":
                    details.append(f"{value * 100:+g}%")
                else:
                    details.append(f"{value:+g}")
            elif value not in ("", None):
                details.append(str(value))

            if modifier:
                details.append(modifier)

            if status.get("bPermanent") is True:
                details.append("permanent")
            elif status.get("bPermanent") is False:
                details.append("temporary")

            effects.append(
                ": ".join(details[:2])
                + (f" ({'; '.join(details[2:])})" if len(details) > 2 else "")
            )

    return tuple(effects)


def _horse_status_effects(
    cache: AnimalCache,
) -> dict[str, dict[str, Any]]:
    root = cache.horse_traits_root / "StatusEffects"

    if not root.is_dir():
        return {}

    result = {}

    for path in sorted(root.glob("*.json"), key=lambda item: item.stem.casefold()):
        if not path.is_file():
            continue

        props = cache.properties(path)

        if props:
            result[path.stem] = props

    return result


def discover_horse_traits(cache: AnimalCache) -> list[HorseTrait]:
    result = []
    status_effects = _horse_status_effects(cache)

    for path in cache.horse_traits():
        props = cache.properties(path)

        result.append(
            HorseTrait(
                name=text_value(props.get("Name"))
                or path.stem.removesuffix("HorseTrait"),
                description=text_value(props.get("Description")),
                effects=_trait_effects(props, status_effects),
                properties=props,
            )
        )

    return result


def discover_quest_animals(cache: AnimalCache) -> list[QuestAnimal]:
    result = []

    for path in cache.quest_animals():
        cdo = cache.cdo(path)
        props = cache.properties(path)

        if not props or "NpcTemplate" not in str(cdo.get("Type", "")):
            continue

        name = text_value(props.get("Nickname")) or display_reference(
            {"ObjectPath": f"/{path.stem}"}
        )

        special = []

        if props.get("bIsImmortal") is True:
            special.append("Immortal")

        can_be_stolen = props.get("bCanBeStolen")

        if isinstance(can_be_stolen, bool):
            special.append("Can be stolen" if can_be_stolen else "Cannot be stolen")

        result.append(
            QuestAnimal(
                name=name,
                species=display_reference(props.get("AnimalTypeTemplate")),
                breed=display_reference(props.get("Breed")),
                life_stage=str(props.get("LifeStage", "")).rsplit("::", 1)[-1],
                gender=str(props.get("Gender", "")).rsplit("::", 1)[-1],
                skills=display_reference(props.get("AnimalSkillTemplate")),
                equipment=display_reference(
                    props.get("AnimalStartingEquipmentTemplate")
                ),
                special=tuple(special),
            )
        )

    return result
