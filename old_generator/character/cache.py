from __future__ import annotations

from pathlib import Path
from typing import Any

from ..json import first_properties, load_json, normalize_objects

DATA_ROOT = Path("Bellwright") / "Content" / "Mist" / "Data"
NPC_ROOT = DATA_ROOT / "Npcs"
MORALE_ROOT = NPC_ROOT / "Morale"
INJURIES_ROOT = NPC_ROOT / "Injuries"
STATUS_EFFECTS_ROOT = NPC_ROOT / "StatusEffects"
TRAITS_ROOT = DATA_ROOT / "Traits"
ITEMS_ROOT = DATA_ROOT / "Items"


class CharacterCache:
    """Discover and cache character-related asset exports."""

    def __init__(self, assets_root: Path) -> None:
        self.assets_root = assets_root
        self.morale_root = assets_root / MORALE_ROOT
        self.injuries_root = assets_root / INJURIES_ROOT
        self.status_effects_root = assets_root / STATUS_EFFECTS_ROOT
        self.traits_root = assets_root / TRAITS_ROOT
        self.items_root = assets_root / ITEMS_ROOT

        self._objects: dict[Path, list[dict[str, Any]]] = {}
        self._properties: dict[Path, dict[str, Any]] = {}
        self._file_lists: dict[tuple[Path, bool], tuple[Path, ...]] = {}

    def objects(self, path: Path) -> list[dict[str, Any]]:
        if path not in self._objects:
            self._objects[path] = normalize_objects(load_json(path))

        return self._objects[path]

    def properties(self, path: Path) -> dict[str, Any]:
        if path not in self._properties:
            self._properties[path] = first_properties(self.objects(path))

        return self._properties[path]

    def _json_files(self, root: Path, recursive: bool = True) -> tuple[Path, ...]:
        key = (root, recursive)
        if key not in self._file_lists:
            if not root.is_dir():
                self._file_lists[key] = ()
            else:
                iterator = root.rglob("*.json") if recursive else root.glob("*.json")
                self._file_lists[key] = tuple(
                    sorted(
                        (path for path in iterator if path.is_file()),
                        key=lambda path: path.as_posix().casefold(),
                    )
                )

        return self._file_lists[key]

    def morale_factors(self) -> tuple[Path, ...]:
        return tuple(
            path
            for path in self._json_files(self.morale_root)
            if path.parent.name != "Categories" and path.name != "MoraleFactors.json"
        )

    def morale_categories(self) -> tuple[Path, ...]:
        return self._json_files(self.morale_root / "Categories", recursive=False)

    def injuries(self) -> tuple[Path, ...]:
        return self._json_files(self.injuries_root, recursive=False)

    def status_effects(self) -> tuple[Path, ...]:
        return tuple(
            path
            for path in self._json_files(self.status_effects_root)
            if path.parent != self.status_effects_root
            or path.name != "MoraleStatusEffects.json"
        )

    def traits(self) -> tuple[Path, ...]:
        return self._json_files(self.traits_root, recursive=False)

    def food_items(self) -> tuple[Path, ...]:
        return tuple(
            path
            for path in self._json_files(self.items_root)
            if isinstance(self.properties(path).get("ActiveFoodStatusEffects"), list)
        )
