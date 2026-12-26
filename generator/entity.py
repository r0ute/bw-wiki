"""Shared, order-independent registry for generated wiki entities."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def normalize_asset_path(value: str | Path) -> str:
    """Normalize an asset identifier independently of host path semantics."""
    raw = str(value).strip().replace("\\", "/")
    if "'" in raw:
        parts = raw.split("'")
        if len(parts) >= 3 and parts[1]:
            raw = parts[1]
    raw = raw.split(".", 1)[0]
    if "/Bellwright/Content/" in raw:
        raw = "Bellwright/Content/" + raw.split("/Bellwright/Content/", 1)[1]
    else:
        raw = raw.lstrip("/")
    if raw.startswith("Game/"):
        raw = "Bellwright/Content/" + raw[5:]
    elif raw.startswith("/Game/"):
        raw = "Bellwright/Content/" + raw[6:]
    path = Path(raw)
    if not raw or path.is_absolute() or ".." in path.parts:
        return ""
    return path.as_posix().casefold()


@dataclass(frozen=True, slots=True)
class Entity:
    asset_path: str
    entity_type: str
    display_name: str
    destination: Path | None
    authoritative: bool = False


class EntityRegistry:
    """Canonical entity metadata keyed only by normalized asset paths."""

    def __init__(self) -> None:
        self._entities: dict[str, Entity] = {}

    def clear(self) -> None:
        self._entities.clear()

    def register(
        self,
        asset_path: str | Path,
        entity_type: str,
        display_name: str,
        destination: str | Path | None = None,
        *,
        authoritative: bool = False,
    ) -> Entity | None:
        key = normalize_asset_path(asset_path)
        name = display_name.strip()
        if not key or not name:
            return None
        target = Path(destination) if destination is not None else None
        candidate = Entity(key, entity_type, name, target, authoritative)
        current = self._entities.get(key)
        if current is None:
            self._entities[key] = candidate
        elif candidate.authoritative and not current.authoritative:
            self._entities[key] = candidate
        elif current.authoritative and not candidate.authoritative:
            return current
        else:
            # Resolve competing fallback registrations deterministically, so
            # indexer execution order cannot affect the shared registry.
            def rank(value: Entity) -> tuple:
                return (
                    0 if value.destination is not None else 1,
                    value.display_name.casefold(),
                    value.entity_type.casefold(),
                    str(value.destination or "").casefold(),
                )

            if rank(candidate) < rank(current):
                self._entities[key] = candidate
        return self._entities[key]

    def get(self, asset_path: str | Path) -> Entity | None:
        return self._entities.get(normalize_asset_path(asset_path))

    def resolve_name(self, asset_path: str | Path, fallback: str = "") -> str:
        entity = self.get(asset_path)
        return entity.display_name if entity else fallback

    def resolve_link(
        self, asset_path: str | Path, source_page: Path, fallback: str = ""
    ) -> str:
        entity = self.get(asset_path)
        if entity is None or entity.destination is None:
            return fallback
        return Path(os.path.relpath(entity.destination, source_page.parent)).as_posix()

    def values(self) -> tuple[Entity, ...]:
        return tuple(self._entities.values())


registry = EntityRegistry()
