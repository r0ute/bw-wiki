from __future__ import annotations

import logging
from importlib import import_module
from importlib.util import find_spec
from pkgutil import iter_modules
from typing import Any

_SCHEMA_PACKAGE = "generator.renderer.item_category_schema"
_SCHEMA_EXCLUDED = frozenset({"common", "default", "mapping"})
_DEFAULT_SCHEMA = f"{_SCHEMA_PACKAGE}.default"

_WARNED_DEFAULTS: set[str] = set()

logger = logging.getLogger(__name__)


def _normalize(value: str) -> str:
    return "".join(character for character in value.casefold() if character.isalnum())


def _schema_names() -> tuple[str, ...]:
    spec = find_spec(_SCHEMA_PACKAGE)

    if spec is None or not spec.submodule_search_locations:
        return ()

    names = {
        module.name
        for module in iter_modules(spec.submodule_search_locations)
        if module.name not in _SCHEMA_EXCLUDED
    }

    return tuple(
        sorted(
            names,
            key=lambda name: (-len(_normalize(name)), name),
        )
    )


_SCHEMA_NAMES = _schema_names()


def _find_schema(names: tuple[str, ...]) -> str | None:
    for schema_name in _SCHEMA_NAMES:
        normalized_schema = _normalize(schema_name)

        if any(normalized_schema in name for name in names):
            return schema_name

    return None


def _category_names(category_node: Any) -> tuple[str, ...]:
    names = (
        str(getattr(category_node, "class_name", "") or ""),
        str(getattr(category_node, "title", "") or ""),
    )

    return tuple(normalized for name in names if (normalized := _normalize(name)))


def _group_names(index: Any, category_node: Any) -> tuple[tuple[str, ...], ...]:
    groups = []
    nodes = getattr(index, "nodes", {})

    for group_key in reversed(getattr(category_node, "group_ancestors", ())):
        group = nodes.get(group_key)

        if group is None:
            continue

        names = (
            str(getattr(group, "class_name", "") or ""),
            str(getattr(group, "title", "") or ""),
        )

        normalized = tuple(value for name in names if (value := _normalize(name)))

        if normalized:
            groups.append(normalized)

    return tuple(groups)


def _autodiscovered_schema(
    index: Any,
    category_node: Any,
) -> str | None:
    schema = _find_schema(_category_names(category_node))

    if schema is not None:
        return schema

    for names in _group_names(index, category_node):
        schema = _find_schema(names)

        if schema is not None:
            return schema

    return None


def _warn_default(category_node: Any) -> None:
    category = (
        str(getattr(category_node, "title", "") or "")
        or str(getattr(category_node, "class_name", "") or "")
        or "<unknown>"
    )

    if category in _WARNED_DEFAULTS:
        return

    _WARNED_DEFAULTS.add(category)
    logger.warning("using default item schema for category '%s'", category)


def schema_module(index: Any, category_node: Any):
    module_name = _autodiscovered_schema(index, category_node)

    if module_name is not None:
        module_path = f"{_SCHEMA_PACKAGE}.{module_name}"

        if find_spec(module_path) is not None:
            return import_module(module_path)

    _warn_default(category_node)
    return import_module(_DEFAULT_SCHEMA)
