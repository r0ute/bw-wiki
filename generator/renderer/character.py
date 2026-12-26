from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from ..cache import icon
from .common import page_front_matter


def _cell(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, bool):
        return "Yes" if value else "No"

    return str(value).replace("|", r"\|").replace("\n", "<br>")


def _format_duration(value: Any) -> Any:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return format(value, "g")

    return value


def _format_category_heading(category: str) -> str:
    """Convert CamelCase identifiers into readable headings."""
    category = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", category)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", category)


def _table(headers: list[str], rows: list[dict[str, Any]]) -> list[str]:
    if not rows:
        return ["*No entries found.*", ""]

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
    output: Path,
    title: str,
    description: str,
    sections: list[str],
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        *page_front_matter(title, description),
        f"# {title}",
        '{: data-pagefind-meta="title"}',
        "",
        *sections,
    ]

    output.write_text(
        "\n".join(lines).rstrip() + "\n",
        encoding="utf-8",
    )


def _icon_cell(
    properties: dict[str, Any],
    icon_index: icon.IconCache,
    icon_out: Path,
    alt: str,
) -> str:
    source = icon.find_icon(properties, icon_index)

    if source is None:
        return ""

    copied = icon_index.queue_copy(source, icon_out)

    return f"![{alt}](../assets/icons/{copied.name})"


def write_traits_page(
    output: Path,
    traits: list[dict[str, Any]],
    icon_index: icon.IconCache,
    icon_out: Path,
) -> None:
    rows = []

    for trait in traits:
        properties = trait.get("properties", {})

        icon_html = _icon_cell(
            properties,
            icon_index,
            icon_out,
            trait["name"],
        )

        skill_modifiers = "\n".join(
            modifier["display"] for modifier in trait["skill_modifiers"]
        )
        effects = "\n".join(effect["description"] for effect in trait["status_effects"])
        incompatible = "\n".join(trait["incompatible_traits"])

        rows.append(
            {
                "Icon": icon_html,
                "Trait": trait["name"],
                "Skill modifiers": skill_modifiers,
                "Status effects": effects,
                "Incompatible traits": incompatible,
            }
        )

    sections = _table(
        [
            "Icon",
            "Trait",
            "Skill modifiers",
            "Status effects",
            "Incompatible traits",
        ],
        rows,
    )

    _write_page(
        output,
        "Character Traits",
        "Character traits, skill modifiers, status effect modifiers, icons, "
        "and incompatible traits.",
        sections,
    )


def write_morale_page(output: Path, factors: list[dict[str, Any]]) -> None:
    rows = [
        {
            "Factor": factor["name"],
            "Category": factor["category"],
            "Morale value": factor["value"],
            "Description": factor["description"],
            "Duration (days)": _format_duration(factor["duration"]),
        }
        for factor in factors
    ]

    sections = _table(
        [
            "Factor",
            "Category",
            "Morale value",
            "Description",
            "Duration (days)",
        ],
        rows,
    )

    _write_page(
        output,
        "Morale",
        "Character morale factors, categories, values, descriptions, and durations.",
        sections,
    )


def write_injuries_page(
    output: Path,
    injuries: list[dict[str, Any]],
) -> None:
    rows = [
        {
            "Injury": injury["name"],
            "Description": injury["description"],
            "Status effects": "\n".join(
                effect["description"] for effect in injury["effects"]
            ),
        }
        for injury in injuries
    ]

    sections = _table(
        ["Injury", "Description", "Status effects"],
        rows,
    )

    _write_page(
        output,
        "Injuries",
        "Character injuries, descriptions, and the modifiers applied by "
        "their linked status effects.",
        sections,
    )


_STATUS_EFFECT_HEADERS = {
    "Alcohol": [
        "Effect",
        "Action",
        "Value",
        "Stacking",
        "Duration (seconds)",
    ],
    "AnimalStress": [
        "Effect",
        "Stress factor",
        "Stress value",
        "Stacking",
        "Duration (seconds)",
    ],
    "DeathChance": [
        "Effect",
        "Death chance",
    ],
    "Food": [
        "Effect",
        "Action",
        "Value",
        "Food items",
    ],
    "Happiness": [
        "Effect",
        "Action",
        "Value",
    ],
    "Hunger": [
        "Effect",
        "Action",
        "Value",
    ],
    "Injury": [
        "Effect",
        "Stat / damage type",
        "Value",
    ],
    "Morale": [
        "Effect",
        "Morale factor",
        "Stacking",
        "Duration (seconds)",
    ],
    "Sleep": [
        "Effect",
        "Action",
        "Value",
        "Duration (seconds)",
    ],
    "Traits": [
        "Effect",
        "Action",
        "Value",
    ],
    "Winter": [
        "Effect",
        "Action",
        "Value",
    ],
}


def _status_effect_headers(category: str) -> list[str]:
    return _STATUS_EFFECT_HEADERS.get(
        category,
        ["Effect", "Action", "Value", "Duration (seconds)"],
    ).copy()


def _status_effect_row(
    effect: dict[str, Any],
    category: str,
    food_usage: dict[str, list[str]],
) -> dict[str, Any]:
    value = effect["Value"]
    modifier = effect["ModifierType"]

    if modifier.rsplit("::", 1)[-1] == "AccumulativeMultiplier":
        try:
            value = f"{float(value) * 100:+g}%"
        except (TypeError, ValueError):
            value = str(value)
    else:
        value = str(value)

    row = {
        "Effect": effect["name"],
        "Action": effect["ActionType"],
        "Value": value,
        "Duration (seconds)": _format_duration(effect["Duration"]),
        "Stacking": effect["StackingMode"],
        "Stress factor": effect["StressFactorName"],
        "Stress value": effect["StressValue"],
        "Morale factor": effect["MoraleFactor"],
        "Stat / damage type": effect["StatType"] or effect["DamageTypeModified"],
        "Death chance": effect["DeathChance"],
    }

    if category == "Food":
        row["Food items"] = "\n".join(food_usage.get(effect["source"], []))

    return row


def write_status_effects_page(
    output: Path,
    effects: dict[str, dict[str, Any]],
    food_usage: dict[str, list[str]],
) -> None:
    grouped: dict[str, list[dict[str, Any]]] = {}

    for effect in effects.values():
        grouped.setdefault(effect["category"], []).append(effect)

    sections = []

    for category in sorted(grouped, key=str.casefold):
        rows = sorted(
            grouped[category],
            key=lambda effect: effect["name"].casefold(),
        )

        heading = _format_category_heading(category)
        sections.extend([f"## {heading}", ""])
        sections.extend(
            _table(
                _status_effect_headers(category),
                [_status_effect_row(effect, category, food_usage) for effect in rows],
            )
        )

    _write_page(
        output,
        "Status Effects",
        "Character status effects grouped by category, with category-specific "
        "properties and food item relationships.",
        sections,
    )


def render(
    indexed, docs: Path, icon_out: Path, icon_index: icon.IconCache, registry
) -> dict:
    data = indexed["data"]
    output = docs / "characters"
    output.mkdir(parents=True, exist_ok=True)
    write_morale_page(output / "morale.md", data["morale"])
    write_injuries_page(output / "injuries.md", data["injuries"])
    write_status_effects_page(
        output / "status-effects.md",
        data["status_effects"],
        data["food_usage"],
    )
    write_traits_page(output / "traits.md", data["traits"], icon_index, icon_out)
    logging.getLogger(__name__).info(
        "Characters: morale factors=%s, injuries=%s, status effects=%s, "
        "traits=%s, food effect links=%s",
        len(data["morale"]),
        len(data["injuries"]),
        len(data["status_effects"]),
        len(data["traits"]),
        sum(len(items) for items in data["food_usage"].values()),
    )
    return {
        "title": "Characters",
        "pages": [
            {"title": "Morale", "slug": "characters/morale"},
            {"title": "Injuries", "slug": "characters/injuries"},
            {"title": "Status Effects", "slug": "characters/status-effects"},
            {"title": "Traits", "slug": "characters/traits"},
        ],
    }
