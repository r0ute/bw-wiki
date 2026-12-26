from __future__ import annotations

from pathlib import Path
from typing import Any

from ..item.cache import game_path, reference_name
from ..json import (
    discover_json,
    first_properties,
    load_json,
    normalize_objects,
)

NPC_ROOT = Path("Bellwright") / "Content" / "Mist" / "Characters" / "NPC"
CONTENT_ROOT = Path("Bellwright") / "Content"


class MerchantCache:
    """Provide indexed and shared-cache access to merchant-related assets."""

    def __init__(self, assets_root: Path) -> None:
        self.assets_root = assets_root
        self.npc_root = assets_root / NPC_ROOT

        self._objects: dict[Path, list[dict[str, Any]]] = {}
        self._properties: dict[Path, dict[str, Any]] = {}
        self._table_rows: dict[Path, dict[str, Any]] = {}

        self._paths_by_exact: dict[str, Path] = {}
        self._paths_by_casefold: dict[str, Path | None] = {}

        npc_paths = []

        for path in discover_json(assets_root):
            exact_key = path.as_posix()
            folded_key = exact_key.casefold()

            self._paths_by_exact[exact_key] = path

            if folded_key in self._paths_by_casefold:
                self._paths_by_casefold[folded_key] = None
            else:
                self._paths_by_casefold[folded_key] = path

            try:
                path.relative_to(self.npc_root)
            except ValueError:
                continue

            npc_paths.append(path)

        self._npc_paths = tuple(
            sorted(
                npc_paths,
                key=lambda path: path.as_posix().casefold(),
            )
        )

    def objects(self, path: Path) -> list[dict[str, Any]]:
        if path not in self._objects:
            self._objects[path] = normalize_objects(
                load_json(path),
                unwrap_objects=False,
            )

        return self._objects[path]

    def properties(self, path: Path) -> dict[str, Any]:
        if path not in self._properties:
            self._properties[path] = first_properties(self.objects(path))

        return self._properties[path]

    def npc_templates(self) -> tuple[Path, ...]:
        """Return NPC assets that reference a merchant profile."""
        return tuple(
            path
            for path in self._npc_paths
            if self.properties(path).get("TraderProfileClass")
        )

    def referenced_asset(self, value: Any) -> Path | None:
        """Resolve a /Game reference using the discovered asset index."""
        object_path = game_path(value)

        if not object_path.startswith("/Game/"):
            return None

        relative = object_path.removeprefix("/Game/").split(".", 1)[0]
        expected = (self.assets_root / CONTENT_ROOT / f"{relative}.json").as_posix()

        exact_path = self._paths_by_exact.get(expected)

        if exact_path is not None:
            return exact_path

        return self._paths_by_casefold.get(expected.casefold())

    def table_rows(self, path: Path) -> dict[str, Any]:
        """Return cached rows from a merchant offer data table."""
        if path in self._table_rows:
            return self._table_rows[path]

        rows: dict[str, Any] = {}

        for obj in self.objects(path):
            if obj.get("Type") != "DataTable":
                continue

            properties = obj.get("Properties")

            if not isinstance(properties, dict):
                continue

            if reference_name(properties.get("RowStruct")) != (
                "MistTraderRandomOfferRow"
            ):
                continue

            value = obj.get("Rows")
            rows = value if isinstance(value, dict) else {}
            break

        self._table_rows[path] = rows
        return rows
