"""Shared JSON loading and normalization cache."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

_MISSING = object()
_FAILED = object()


class JsonCache:
    def __init__(self) -> None:
        self._values: dict[Path, Any] = {}

    def load(self, path: Path) -> Any:
        key = path.resolve()
        cached = self._values.get(key, _MISSING)
        if cached is not _MISSING:
            return None if cached is _FAILED else cached
        try:
            value = json.loads(key.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            self._values[key] = _FAILED
            return None
        self._values[key] = value
        return value

    def normalize(
        self, path: Path, *, unwrap_objects: bool = True
    ) -> list[dict[str, Any]]:
        value = self.load(path)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
        if isinstance(value, dict):
            objects = value.get("Objects")
            if unwrap_objects and isinstance(objects, list):
                return [item for item in objects if isinstance(item, dict)]
            return [value]
        return []


def discover_json(root: Path) -> Iterator[Path]:
    if root.is_dir():
        yield from sorted(
            (
                path
                for path in root.rglob("*")
                if path.is_file() and path.suffix.casefold() == ".json"
            ),
            key=lambda path: path.as_posix().casefold(),
        )


class AssetPathIndex:
    """Resolve game asset references through one shared filesystem index."""

    def __init__(self, content_root: Path) -> None:
        self.content_root = content_root
        self.paths = tuple(discover_json(content_root))
        self._exact = {
            path.relative_to(content_root).as_posix(): path for path in self.paths
        }
        self._casefold: dict[str, Path | None] = {}
        for relative, path in self._exact.items():
            key = relative.casefold()
            if key in self._casefold:
                self._casefold[key] = None
            else:
                self._casefold[key] = path

    def resolve(self, relative: str) -> Path | None:
        return self._exact.get(relative) or self._casefold.get(relative.casefold())


_asset_path_indexes: dict[Path, AssetPathIndex] = {}


def asset_path_index(content_root: Path) -> AssetPathIndex:
    """Return the process-wide path index for an extracted Content directory."""
    root = content_root.resolve()
    index = _asset_path_indexes.get(root)
    if index is None:
        index = AssetPathIndex(root)
        _asset_path_indexes[root] = index
    return index


def first_object_with_properties(objects: list[dict[str, Any]]) -> dict[str, Any]:
    return next((obj for obj in objects if isinstance(obj.get("Properties"), dict)), {})


def first_properties(objects: list[dict[str, Any]]) -> dict[str, Any]:
    return first_object_with_properties(objects).get("Properties", {})


_shared_json_cache = JsonCache()


def load_json(path: Path) -> Any:
    return _shared_json_cache.load(path)


def normalize_objects(
    value: Any, *, unwrap_objects: bool = True
) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    if isinstance(value, dict):
        objects = value.get("Objects")
        if unwrap_objects and isinstance(objects, list):
            return [item for item in objects if isinstance(item, dict)]
        return [value]
    return []
