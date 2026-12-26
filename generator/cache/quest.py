"""Cached quest asset discovery and JSON parsing."""

from pathlib import Path

from ..indexer.quest_parser import ObjectIndex, quest_name_and_title
from .json import load_json, normalize_objects

QUEST_ROOT = Path("Bellwright/Content/Mist/Data/Quests")


class QuestCache:
    """Discover and cache quest JSON objects."""

    def __init__(self, assets: Path) -> None:
        self.assets = assets
        self.root = assets / QUEST_ROOT
        self._objects: dict[Path, list[dict]] = {}
        self._paths: tuple[Path, ...] | None = None
        self._directory_indexes: dict[Path, ObjectIndex] | None = None
        self._quest_titles: dict[str, str] | None = None

    def paths(self) -> tuple[Path, ...]:
        """Return all quest JSON paths."""
        if self._paths is None:
            if not self.root.is_dir():
                self._paths = ()
            else:
                self._paths = tuple(
                    path for path in self.root.rglob("*.json") if path.is_file()
                )

        return self._paths

    def objects(self, path: Path) -> list[dict]:
        """Return parsed objects for a quest JSON file."""
        objects = self._objects.get(path)

        if objects is None:
            objects = normalize_objects(load_json(path))
            self._objects[path] = objects

        return objects

    def directory_indexes(self) -> dict[Path, ObjectIndex]:
        """Build directory object indexes from cached JSON objects."""
        if self._directory_indexes is not None:
            return self._directory_indexes

        indexes: dict[Path, ObjectIndex] = {}
        quest_titles: dict[str, str] = {}

        for path in self.paths():
            objects = self.objects(path)

            quest_identity = quest_name_and_title(
                objects,
                path.stem,
            )

            if quest_identity is not None:
                name, title = quest_identity
                quest_titles[name.casefold()] = title

            for obj in objects:
                value = obj.get("Name")

                if not isinstance(value, str):
                    continue

                name = value.strip()

                if not name or name.startswith("Default__"):
                    continue

                if name.endswith("_C"):
                    name = name[:-2]

                name = name.strip()

                if not name:
                    continue

                indexes.setdefault(path.parent, {})[name] = (
                    path,
                    objects,
                )
                break

        self._directory_indexes = indexes
        self._quest_titles = quest_titles

        return indexes

    def quest_titles(self) -> dict[str, str]:
        """Return a case-insensitive root quest-name to title index."""
        if self._quest_titles is None:
            self.directory_indexes()

        return self._quest_titles
