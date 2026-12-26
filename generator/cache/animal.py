from __future__ import annotations

from pathlib import Path
from typing import Any

from .json import first_object_with_properties, load_json, normalize_objects

DATA_ROOT = Path("Bellwright") / "Content" / "Mist" / "Data"
ANIMALS_ROOT = DATA_ROOT / "Characters" / "Animals" / "Templates"
HORSE_TRAITS_ROOT = DATA_ROOT / "Traits" / "Horse"
ANIMAL_SKILLS_ROOT = DATA_ROOT / "Npcs" / "Templates" / "Skills" / "Animals"
ANIMAL_EQUIPMENT_ROOT = DATA_ROOT / "Npcs" / "Templates" / "AnimalEquipment"
HUSBANDRY_ROOT = DATA_ROOT / "Trading" / "ProductionFacilities" / "Husbandry"


class AnimalCache:
    """Discover and parse animal-related JSON exports."""

    def __init__(self, assets_root: Path) -> None:
        self.animals_root = assets_root / ANIMALS_ROOT
        self.horse_traits_root = assets_root / HORSE_TRAITS_ROOT
        self.animal_skills_root = assets_root / ANIMAL_SKILLS_ROOT
        self.animal_equipment_root = assets_root / ANIMAL_EQUIPMENT_ROOT
        self.husbandry_root = assets_root / HUSBANDRY_ROOT

        self._objects: dict[Path, list[dict[str, Any]]] = {}
        self._cdos: dict[Path, dict[str, Any]] = {}
        self._properties: dict[Path, dict[str, Any]] = {}
        self._husbandry_facilities: tuple[Path, ...] | None = None

    def objects(self, path: Path) -> list[dict[str, Any]]:
        if path not in self._objects:
            self._objects[path] = normalize_objects(load_json(path))

        return self._objects[path]

    def cdo(self, path: Path) -> dict[str, Any]:
        if path not in self._cdos:
            self._cdos[path] = first_object_with_properties(self.objects(path))

        return self._cdos[path]

    def properties(self, path: Path) -> dict[str, Any]:
        if path not in self._properties:
            self._properties[path] = self.cdo(path).get("Properties", {})

        return self._properties[path]

    def animal_templates(self) -> tuple[Path, ...]:
        if not self.animals_root.is_dir():
            return ()

        return tuple(
            sorted(
                (
                    path
                    for path in self.animals_root.glob("*Template.json")
                    if path.is_file()
                    and (props := self.properties(path)).get("ManureAmount") is not None
                    and props.get("ManureInterval") is not None
                    and "DefaultBreed" not in props
                ),
                key=lambda path: path.name.casefold(),
            )
        )

    def horse_breeds(self) -> tuple[Path, ...]:
        root = self.animals_root / "Horse" / "Breeds"

        if not root.is_dir():
            return ()

        return tuple(
            sorted(
                root.glob("*.json"),
                key=lambda path: path.stem.casefold(),
            )
        )

    def horse_tiers(self) -> tuple[Path, ...]:
        root = self.animals_root / "Horse"

        if not root.is_dir():
            return ()

        return tuple(
            sorted(
                (path for path in root.glob("*/*Tier*Template.json") if path.is_file()),
                key=lambda path: path.as_posix().casefold(),
            )
        )

    def horse_traits(self) -> tuple[Path, ...]:
        if not self.horse_traits_root.is_dir():
            return ()

        return tuple(
            sorted(
                (
                    path
                    for path in self.horse_traits_root.glob("*HorseTrait.json")
                    if path.is_file()
                ),
                key=lambda path: path.stem.casefold(),
            )
        )

    def animal_skill_templates(self) -> tuple[Path, ...]:
        """Discover animal skill templates grouped by species directory."""
        if not self.animal_skills_root.is_dir():
            return ()

        return tuple(
            sorted(
                (
                    path
                    for path in self.animal_skills_root.glob("*/*.json")
                    if path.is_file()
                ),
                key=lambda path: path.as_posix().casefold(),
            )
        )

    def animal_equipment_templates(self) -> tuple[Path, ...]:
        """Discover animal equipment templates recursively."""
        if not self.animal_equipment_root.is_dir():
            return ()

        return tuple(
            sorted(
                (
                    path
                    for path in self.animal_equipment_root.rglob("*.json")
                    if path.is_file()
                ),
                key=lambda path: path.as_posix().casefold(),
            )
        )

    def quest_animals(self) -> tuple[Path, ...]:
        root = self.animals_root / "QuestAnimals"

        if not root.is_dir():
            return ()

        return tuple(
            sorted(
                (
                    path
                    for path in root.glob("*.json")
                    if path.is_file() and "SaveReference" not in path.stem
                ),
                key=lambda path: path.stem.casefold(),
            )
        )

    def husbandry_facilities(self) -> tuple[Path, ...]:
        if self._husbandry_facilities is None:
            if not self.husbandry_root.is_dir():
                self._husbandry_facilities = ()
            else:
                self._husbandry_facilities = tuple(
                    sorted(
                        (
                            path
                            for path in self.husbandry_root.glob("*.json")
                            if path.is_file()
                        ),
                        key=lambda path: path.stem.casefold(),
                    )
                )

        return self._husbandry_facilities


def text_value(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()

    if isinstance(value, dict):
        for key in (
            "LocalizedString",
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
    if isinstance(value, str):
        raw = value
    elif isinstance(value, dict):
        raw = next(
            (
                value[key]
                for key in ("ObjectPath", "AssetPathName", "ObjectName")
                if isinstance(value.get(key), str)
            ),
            "",
        )
    else:
        return ""

    if not raw:
        return ""

    if raw.count("'") >= 2:
        raw = raw.split("'", 2)[1]

    raw = raw.rsplit("/", 1)[-1]
    raw = raw.split(".", 1)[0]

    return raw.removesuffix("_C")


def display_reference(value: Any) -> str:
    name = reference_name(value)

    if not name:
        return ""

    for suffix in (
        "QuestAnimalNpcTemplate",
        "AnimalNpcTemplate",
        "NpcTemplate",
        "HorseTrait",
        "Template",
        "Breed",
    ):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
            break

    return name


def _memoize_discovery(method):
    """Keep filesystem discovery on the indexing side of the phase boundary."""
    cache_name = f"_discovered_{method.__name__}"

    def wrapped(self):
        if not hasattr(self, cache_name):
            setattr(self, cache_name, method(self))
        return getattr(self, cache_name)

    return wrapped


for _method_name in (
    "animal_templates",
    "horse_breeds",
    "horse_tiers",
    "horse_traits",
    "animal_skill_templates",
    "animal_equipment_templates",
    "quest_animals",
    "husbandry_facilities",
):
    setattr(
        AnimalCache,
        _method_name,
        _memoize_discovery(getattr(AnimalCache, _method_name)),
    )
