from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..json import (
    discover_json,
    first_object_with_properties,
    load_json,
    normalize_objects,
)

ITEMS_ROOT = Path("Bellwright") / "Content" / "Mist" / "Data" / "Items"
CONTENT_ROOT = Path("Bellwright") / "Content"

IGNORED_ITEM_FOLDERS = frozenset({"BrokenItems"})


class AssetCache:
    """Discover item assets and lazily resolve referenced game assets."""

    def __init__(
        self,
        assets_root: Path,
        discovery_root: Path | None = None,
    ):
        self.assets_root = assets_root
        self.content_root = assets_root / CONTENT_ROOT
        self.items_root = assets_root / ITEMS_ROOT
        self.categories_root = self.items_root / "Categories"

        self.discovery_root = (
            discovery_root if discovery_root is not None else self.items_root
        )
        self.paths = tuple(
            sorted(
                discover_json(self.discovery_root),
                key=lambda path: path.as_posix().casefold(),
            )
        )

        self._objects: dict[Path, list[dict[str, Any]]] = {}
        self._cdos: dict[Path, dict[str, Any]] = {}
        self._properties: dict[Path, dict[str, Any]] = {}
        self._template_paths: dict[Path, Path | None] = {}
        self._game_objects: dict[str, Path | None] = {}

    def objects(self, path: Path) -> list[dict[str, Any]]:
        if path not in self._objects:
            self._objects[path] = normalize_objects(
                load_json(path),
                unwrap_objects=False,
            )

        return self._objects[path]

    def cdo(self, path: Path) -> dict[str, Any]:
        if path not in self._cdos:
            self._cdos[path] = first_object_with_properties(self.objects(path))

        return self._cdos[path]

    def properties(self, path: Path) -> dict[str, Any]:
        if path not in self._properties:
            value = self.cdo(path).get("Properties")
            self._properties[path] = value if isinstance(value, dict) else {}

        return self._properties[path]

    def _resolve_case_insensitive(self, expected: Path) -> Path | None:
        """Resolve a path by walking its components without indexing Content."""
        try:
            relative = expected.relative_to(self.content_root)
        except ValueError:
            return None

        if not relative.parts or any(part in {".", ".."} for part in relative.parts):
            return None

        current = self.content_root

        for index, part in enumerate(relative.parts):
            if not current.is_dir():
                return None

            try:
                matches = [
                    entry
                    for entry in current.iterdir()
                    if entry.name.casefold() == part.casefold()
                ]
            except OSError:
                return None

            if len(matches) != 1:
                return None

            current = matches[0]

            if index < len(relative.parts) - 1 and not current.is_dir():
                return None

        return current if current.is_file() else None

    def game_object(self, object_path: str) -> Path | None:
        if object_path not in self._game_objects:
            result: Path | None = None

            if object_path.startswith("/Game/"):
                relative = object_path.removeprefix("/Game/").split(".", 1)[0]
                expected = self.content_root / f"{relative}.json"

                if expected.is_file():
                    result = expected
                else:
                    result = self._resolve_case_insensitive(expected)

            self._game_objects[object_path] = result

        return self._game_objects[object_path]

    def template_path(self, path: Path) -> Path | None:
        if path not in self._template_paths:
            template = self.cdo(path).get("Template")
            object_path = game_path(template)
            self._template_paths[path] = (
                self.game_object(object_path) if object_path else None
            )

        return self._template_paths[path]

    def item_paths(self):
        for path in self.paths:
            try:
                relative = path.relative_to(self.items_root)
            except ValueError:
                continue

            if not relative.parts or relative.parts[0] in IGNORED_ITEM_FOLDERS:
                continue

            try:
                path.relative_to(self.categories_root)
            except ValueError:
                yield path

    def broken_item_paths(self):
        for path in self.paths:
            try:
                relative = path.relative_to(self.items_root)
            except ValueError:
                continue

            if relative.parts and relative.parts[0] == "BrokenItems":
                yield path


def game_path(value: Any) -> str:
    if isinstance(value, str):
        candidates = (value,)
    elif isinstance(value, dict):
        candidates = tuple(
            nested
            for key in ("ObjectPath", "AssetPathName", "ObjectName")
            if isinstance(nested := value.get(key), str) and nested
        )
    else:
        return ""

    for candidate in candidates:
        match = re.search(r"(/Game/[^']+)", candidate)

        if match:
            return match.group(1)

        match = re.search(r"'([^']+)'", candidate)

        if match:
            return match.group(1)

        if candidate.startswith("/Game/"):
            return candidate

    return ""


def string_value(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()

    if isinstance(value, dict):
        for key in (
            "LocalizedString",
            "CultureInvariantString",
            "SourceString",
            "Value",
            "ObjectName",
            "AssetPathName",
            "ObjectPath",
        ):
            nested = value.get(key)

            if isinstance(nested, str) and nested.strip():
                return nested.strip()

    return ""


def reference_name(value: Any) -> str:
    reference = game_path(value)

    if reference:
        return reference.rsplit("/", 1)[-1].split(".", 1)[0].removesuffix("_C")

    return ""
