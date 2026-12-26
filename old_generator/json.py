from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

_MISSING = object()
_FAILED = object()

_JSON_CACHE: dict[Path, Any] = {}


def load_json(path: Path) -> Any:
    """Load a JSON file once and cache its decoded value."""
    key = path.resolve()
    cached = _JSON_CACHE.get(key, _MISSING)

    if cached is not _MISSING:
        return None if cached is _FAILED else cached

    try:
        value = json.loads(key.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        _JSON_CACHE[key] = _FAILED
        return None

    _JSON_CACHE[key] = value
    return value


def normalize_objects(
    value: Any,
    *,
    unwrap_objects: bool = True,
) -> list[dict[str, Any]]:
    """Normalize an exported JSON value into a list of objects.

    When unwrap_objects is true, a top-level dictionary containing an
    Objects list is treated as an export wrapper. Otherwise, dictionaries
    are treated as individual objects.
    """
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]

    if isinstance(value, dict):
        objects = value.get("Objects")

        if unwrap_objects and isinstance(objects, list):
            return [item for item in objects if isinstance(item, dict)]

        return [value]

    return []


def first_object_with_properties(
    objects: list[dict[str, Any]],
) -> dict[str, Any]:
    """Return the first object with dictionary-valued Properties."""
    return next(
        (obj for obj in objects if isinstance(obj.get("Properties"), dict)),
        {},
    )


def first_properties(
    objects: list[dict[str, Any]],
) -> dict[str, Any]:
    """Return Properties from the first object that contains them."""
    return first_object_with_properties(objects).get("Properties", {})


def discover_json(root: Path) -> Iterator[Path]:
    """Recursively yield JSON files under a directory."""
    if not root.is_dir():
        return

    for path in root.rglob("*"):
        if path.is_file() and path.suffix.casefold() == ".json":
            yield path
