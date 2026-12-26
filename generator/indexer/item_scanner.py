from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from ..cache.item import (
    AssetCache,
    game_path,
    reference_name,
    string_value,
)
from .item_category import CategoryIndex
from .item_model import Item

BlueprintIndex = dict[Path, dict[str, dict[str, Any]]]
InheritanceCache = dict[tuple[Path, str], bool]


def template_name(
    cdo: dict[str, Any],
) -> str:
    value = cdo.get("Template")

    if isinstance(value, dict):
        value = (
            value.get("ObjectName")
            or value.get("ObjectPath")
            or value.get("AssetPathName")
        )

    if not isinstance(value, str):
        return ""

    match = re.search(r"'([^']+)'", value)
    value = match.group(1) if match else value

    return (
        value.rsplit("/", 1)[-1]
        .split(".", 1)[0]
        .removeprefix("Default__")
        .removesuffix("_C")
    )


def _object_class_name(value: Any) -> str:
    if not isinstance(value, dict):
        return ""

    raw = value.get("ObjectName")

    if not isinstance(raw, str):
        raw = value.get("ObjectPath")

    if not isinstance(raw, str):
        return ""

    match = re.search(r"'([^']+)'", raw)
    name = match.group(1) if match else raw

    return name.rsplit("/", 1)[-1].split(".", 1)[0]


def _blueprint_classes(
    path: Path,
    assets: AssetCache,
    cache: BlueprintIndex,
) -> dict[str, dict[str, Any]]:
    cached = cache.get(path)

    if cached is not None:
        return cached

    result: dict[str, dict[str, Any]] = {}

    for obj in assets.objects(path):
        name = obj.get("Name")

        if obj.get("Type") == "BlueprintGeneratedClass" and isinstance(name, str):
            result.setdefault(name, obj)

    cache[path] = result

    return result


def _blueprint_class(
    path: Path,
    assets: AssetCache,
    class_name: str | None = None,
    cache: BlueprintIndex | None = None,
) -> dict[str, Any] | None:
    if cache is None:
        cache = {}

    classes = _blueprint_classes(path, assets, cache)

    if class_name is not None:
        return classes.get(class_name)

    return next(iter(classes.values()), None)


def _inherits_item_template(
    path: Path,
    assets: AssetCache,
    class_name: str | None = None,
    seen: set[tuple[Path, str]] | None = None,
    blueprint_cache: BlueprintIndex | None = None,
    inheritance_cache: InheritanceCache | None = None,
) -> bool:
    if seen is None:
        seen = set()

    if blueprint_cache is None:
        blueprint_cache = {}

    if inheritance_cache is None:
        inheritance_cache = {}

    key = (path, class_name or "")

    cached = inheritance_cache.get(key)

    if cached is not None:
        return cached

    if key in seen:
        return False

    seen.add(key)

    class_obj = _blueprint_class(
        path,
        assets,
        class_name,
        blueprint_cache,
    )

    if class_obj is None:
        result = False
    else:
        base_name = _object_class_name(class_obj.get("SuperStruct"))

        if base_name.endswith("ItemTemplate"):
            result = True
        else:
            parent = class_obj.get("Super")
            parent_path = game_path(parent)

            if not parent_path:
                result = False
            else:
                resolved_parent = assets.game_object(parent_path)

                if resolved_parent is None:
                    result = False
                else:
                    parent_class = _object_class_name(parent)

                    result = _inherits_item_template(
                        resolved_parent,
                        assets,
                        parent_class or None,
                        seen,
                        blueprint_cache,
                        inheritance_cache,
                    )

    inheritance_cache[key] = result

    return result


def is_item_asset(
    path: Path,
    assets: AssetCache,
    blueprint_cache: BlueprintIndex | None = None,
    inheritance_cache: InheritanceCache | None = None,
) -> bool:
    if blueprint_cache is None:
        blueprint_cache = {}

    if inheritance_cache is None:
        inheritance_cache = {}

    class_obj = _blueprint_class(
        path,
        assets,
        cache=blueprint_cache,
    )

    if class_obj is None:
        return False

    if "CLASS_Abstract" in str(class_obj.get("ClassFlags", "")):
        return False

    return _inherits_item_template(
        path,
        assets,
        str(class_obj["Name"]),
        blueprint_cache=blueprint_cache,
        inheritance_cache=inheritance_cache,
    )


def discover_items(
    assets: AssetCache,
    index: CategoryIndex,
    unresolved: list[str],
) -> Iterator[Item]:
    blueprint_cache: BlueprintIndex = {}
    inheritance_cache: InheritanceCache = {}

    for path in assets.item_paths():
        if not is_item_asset(
            path,
            assets,
            blueprint_cache,
            inheritance_cache,
        ):
            continue

        cdo = assets.cdo(path)
        props = cdo.get("Properties")

        if not isinstance(props, dict):
            continue

        node = index.resolve_ref(props.get("Category"))

        if node is None:
            current = path
            seen: set[Path] = set()

            while current not in seen:
                seen.add(current)

                current_cdo = assets.cdo(current)
                current_props = current_cdo.get("Properties")

                if not isinstance(current_props, dict):
                    break

                node = index.resolve_ref(current_props.get("Category"))

                if node:
                    break

                current = assets.template_path(current)

                if current is None:
                    break

        if node is None:
            unresolved.append(path.relative_to(assets.assets_root).as_posix())
            continue

        if node.is_group:
            unresolved.append(path.relative_to(assets.assets_root).as_posix())
            continue

        group = index.group_for(node)

        yield Item(
            path=path,
            template=template_name(cdo),
            category_key=node.key,
            category=node.title,
            category_group_key=group.key if group else None,
            category_group=group.title if group else None,
            name=string_value(props.get("Name")),
            properties=props,
        )


def load_broken_relationships(
    assets: AssetCache,
) -> dict[str, tuple[str, str]]:
    result: dict[str, tuple[str, str]] = {}

    for path in assets.broken_item_paths():
        props = assets.properties(path)

        damaged = reference_name(props.get("DamagedItem"))
        parent = reference_name(props.get("UnbrokenParentItem"))

        if damaged or parent:
            result[path.stem] = (damaged, parent)

    return result
