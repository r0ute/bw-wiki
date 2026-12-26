from __future__ import annotations

import os
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

FieldExtractor = Callable[[dict[str, Any], dict[str, Any]], Any]

VALUE_KEYS = (
    "LocalizedString",
    "CultureInvariantString",
    "SourceString",
    "AssetPathName",
    "ObjectPath",
    "ObjectName",
    "Value",
)


def extract_value(properties, key):
    value = properties.get(key)

    if not isinstance(value, dict):
        return value

    for name in VALUE_KEYS:
        nested = value.get(name)
        if nested not in (None, ""):
            return nested

    return None


def nested_value(properties, keys, fallback=""):
    value = properties

    for key in keys:
        if not isinstance(value, dict):
            return fallback
        value = value.get(key)

    return fallback if value is None else value


def asset_reference_name(value):
    if isinstance(value, dict):
        value = next(
            (
                value.get(key)
                for key in ("ObjectPath", "AssetPathName", "ObjectName")
                if value.get(key)
            ),
            None,
        )

    if not isinstance(value, str) or not value:
        return ""

    if value.startswith("/Game/"):
        value = value.rsplit("/", 1)[-1].split(".", 1)[0]
    else:
        value = value.rsplit("'", 1)[-1]

    return value.removesuffix("_C")


def enum_value(value):
    return value.rsplit("::", 1)[-1] if isinstance(value, str) else ""


def required_skill_value(value):
    if not isinstance(value, list):
        return ""

    results = []

    for entry in value:
        if (
            isinstance(entry, dict)
            and entry.get("Key") is not None
            and entry.get("Value") is not None
        ):
            results.append(f"{str(entry['Key']).rsplit('::', 1)[-1]}: {entry['Value']}")

    return "\n".join(results)


def nonzero_value(value):
    if value in (None, "", 0, 0.0, "0"):
        return ""

    return value


def field(key, fallback="", transform=None):
    def extract(properties, _context):
        value = (
            transform(properties.get(key))
            if transform
            else extract_value(properties, key)
        )
        return fallback if value is None else value

    return extract


def nested_field(*keys, fallback=""):
    return lambda properties, _context: nested_value(
        properties,
        keys,
        fallback,
    )


def context_field(key):
    return lambda _properties, context: context.get(key, "")


def tier(key):
    def extract(properties, context):
        value = properties.get(key)

        if value is not None:
            return value

        for part in str(context.get("path", "")).replace("\\", "/").split("/"):
            if part.startswith("Tier") and part[4:].isdigit():
                return int(part[4:])

        return ""

    return extract


def inventory_size(key):
    def extract(properties, _context):
        volume = properties.get(key)

        if not isinstance(volume, dict):
            return ""

        width = volume.get("X")
        height = volume.get("Y")

        if width is None or height is None:
            return ""

        return f"{width} × {height}"

    return extract


def healing_status_effects(properties, reference_key, context):
    from ..cache.item import game_path

    references = properties.get(reference_key)
    asset_cache = context.get("asset_cache")

    if not isinstance(references, list) or asset_cache is None:
        return

    for reference in references:
        object_path = game_path(reference)
        if not object_path:
            continue

        effect_path = asset_cache.game_object(object_path)
        if effect_path is None:
            continue

        effect_properties = asset_cache.properties(effect_path)

        if "HealingValue" in effect_properties:
            yield effect_properties


def healing_status_effect_field(reference_key, key):
    def extract(properties, context):
        for effect in healing_status_effects(
            properties,
            reference_key,
            context,
        ):
            value = effect.get(key)

            if value is not None and value != "":
                return value

        return ""

    return extract


def knowledge_status_effect_field(reference_key, key, transform=None):
    """Extract a property from a referenced knowledge-book status effect."""

    from ..cache.item import game_path

    def extract(properties, context):
        reference = properties.get(reference_key)
        asset_cache = context.get("asset_cache")
        object_path = game_path(reference)

        if not object_path or asset_cache is None:
            return ""

        effect_path = asset_cache.game_object(object_path)
        if effect_path is None:
            return ""

        value = asset_cache.properties(effect_path).get(key)

        if value in (None, ""):
            return ""

        return transform(value) if transform else value

    return extract


def food_effects(key):
    """Format effects referenced by an item's food-status-effect property."""

    from ..cache.item import game_path

    def extract(properties, context):
        references = properties.get(key)
        asset_cache = context.get("asset_cache")

        if not isinstance(references, list) or asset_cache is None:
            return ""

        results = []

        for reference in references:
            object_path = game_path(reference)
            if not object_path:
                continue

            effect_path = asset_cache.game_object(object_path)
            if effect_path is None:
                continue

            effect = asset_cache.properties(effect_path)
            action = effect.get("ActionType", "")
            modifier = effect.get("ModifierType", "")
            value = effect.get("Value")

            if not action or value is None:
                continue

            action = action.rsplit("::", 1)[-1]
            action = re.sub(r"Modifier$", "", action)
            action = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", action)

            if (
                isinstance(modifier, str)
                and modifier.rsplit("::", 1)[-1] == "AccumulativeMultiplier"
            ):
                try:
                    display_value = f"{float(value) * 100:+g}%"
                except (TypeError, ValueError):
                    display_value = str(value)
            else:
                display_value = str(value)

            results.append(f"{action}: {display_value}")

        return "\n".join(results)

    return extract


def _recipe_item_name(reference, context):
    from ..cache.item import game_path, reference_name, string_value

    asset_cache = context.get("asset_cache")
    object_path = game_path(reference)

    item_path = (
        asset_cache.game_object(object_path)
        if object_path and asset_cache is not None
        else None
    )

    name = ""
    if item_path is not None:
        name = string_value(asset_cache.properties(item_path).get("Name"))

    if not name:
        name = reference_name(reference) or string_value(reference) or "Unknown item"

    item_outputs = context.get("item_outputs")
    source = context.get("output")

    if item_path is None or not isinstance(item_outputs, dict) or source is None:
        return name

    target = item_outputs.get(item_path)
    if target is None:
        return name

    link = Path(os.path.relpath(target, Path(source).parent)).as_posix()
    label = name.replace("\\", r"\\").replace("[", r"\[").replace("]", r"\]")

    return f"[{label}]({link})"


def crafting_recipes(value, context):
    if not isinstance(value, list):
        return None

    recipes = []

    for recipe in value:
        if not isinstance(recipe, dict):
            continue

        if recipe.get("bIsSystemRecipe") is True:
            continue

        inputs = recipe.get("Inputs")
        ingredients = []

        if isinstance(inputs, list):
            for ingredient in inputs:
                if not isinstance(ingredient, dict):
                    continue

                reference = ingredient.get("Key")
                quantity = ingredient.get("Value")

                if reference is None or quantity is None:
                    continue

                ingredients.append(
                    {
                        "name": _recipe_item_name(reference, context),
                        "quantity": quantity,
                    }
                )

        output = recipe.get("Quantity")
        crafting_time = recipe.get("CraftingTime")

        skill_type = enum_value(recipe.get("SkillRequiredTypeOverride"))
        skill_value = recipe.get("SkillRequiredValue")

        if skill_type and skill_value is not None:
            skill = f"{skill_type} {skill_value}"
        elif skill_value is not None:
            skill = str(skill_value)
        else:
            skill = ""

        category = recipe.get("Category")
        if category:
            from ..cache.item import reference_name

            category = reference_name(category) or (
                category if isinstance(category, str) else ""
            )
        else:
            category = ""

        required_unlockable = recipe.get("RequiredUnlockable")
        unlock = (
            _recipe_item_name(required_unlockable, context)
            if required_unlockable
            else ""
        )

        if not any(
            (
                ingredients,
                output is not None,
                crafting_time is not None,
                skill,
                category,
                unlock,
            )
        ):
            continue

        recipes.append(
            {
                "ingredients": ingredients,
                "output": output,
                "crafting_time": crafting_time,
                "skill": skill,
                "category": category,
                "unlock": unlock,
            }
        )

    return recipes or None


def crafting_recipe_field(key):
    def extract(properties, context):
        return crafting_recipes(properties.get(key), context)

    return extract


def tool_types(key):
    def extract(properties, _context):
        tool_properties = properties.get(key)
        types = (
            tool_properties.get("Types") if isinstance(tool_properties, dict) else None
        )

        if not isinstance(types, list):
            return ""

        results = []

        for entry in types:
            if not isinstance(entry, dict):
                continue

            tool_type = enum_value(entry.get("ToolType"))
            if not tool_type or tool_type == "LAST":
                continue

            label = tool_type.replace("_", " ")
            tool_tier = entry.get("Tier")

            if tool_tier is not None:
                label = f"{label} (Tier {tool_tier})"

            results.append(label)

        return ", ".join(results)

    return extract


def loot_contents(key):
    """Format possible item yields from an item's loot property."""

    from ..cache.item import game_path

    def extract(properties, context):
        loot = properties.get(key)
        outputs = loot.get("Outputs") if isinstance(loot, dict) else None

        if not isinstance(outputs, list):
            return ""

        results = []

        for output in outputs:
            if not isinstance(output, dict):
                continue

            reference = output.get("ItemClass")
            if not game_path(reference):
                continue

            name = _recipe_item_name(reference, context)

            minimum = output.get("LowerBoundMinQuantity")
            maximum = output.get("UpperBoundMaxQuantity")

            if minimum is None or maximum is None:
                continue

            try:
                quantity = f"{float(minimum):g}–{float(maximum):g}"
            except (TypeError, ValueError):
                continue

            results.append(f"{name}: {quantity}")

        return "\n".join(results)

    return extract


def spoilage_enabled(key):
    def extract(properties, _context):
        return "Yes" if properties.get(key) is True else ""

    return extract


def extract_fields(
    properties: dict[str, Any],
    context: dict[str, Any],
    fields: dict[str, FieldExtractor],
    *,
    include_empty: bool = True,
) -> dict[str, Any]:
    """Evaluate a schema consistently for category and item pages."""

    values = {
        name: extractor(properties, context) for name, extractor in fields.items()
    }

    if include_empty:
        return values

    return {name: value for name, value in values.items() if value not in (None, "")}
