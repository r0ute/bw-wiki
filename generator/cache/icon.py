"""Deduplicated, deferred icon resolution and site asset copying."""

from __future__ import annotations

import logging
from pathlib import Path

ICON_EXTENSIONS = (".webp", ".ico")
ICON_PATH_KEYS = ("ObjectPath", "AssetPathName", "ObjectName")
logger = logging.getLogger(__name__)


class IconCache:
    def __init__(self, assets_root: Path, output_dir: Path) -> None:
        self.assets_root = assets_root
        self.content_root = assets_root / "Bellwright" / "Content"
        self.output_dir = output_dir
        self._resolved: dict[str, Path | None] = {}
        self._pending: dict[Path, Path] = {}

    @staticmethod
    def _normalize(value: str) -> str:
        value = value.strip()
        if "'" in value:
            parts = value.split("'")
            if len(parts) >= 3 and parts[1]:
                value = parts[1]
        value = value.replace("\\", "/").split(".", 1)[0].lstrip("/")
        if value.startswith("Game/"):
            value = value[5:]
        path = Path(value)
        if not value or path.is_absolute() or ".." in path.parts:
            return ""
        return path.as_posix()

    def get(self, asset_path: str) -> Path | None:
        relative = self._normalize(asset_path)
        if not relative:
            return None
        key = relative.casefold()
        if key not in self._resolved:
            candidate = self.content_root / relative
            candidates = (
                (candidate,)
                if candidate.suffix
                else tuple(candidate.with_suffix(ext) for ext in ICON_EXTENSIONS)
            )
            self._resolved[key] = next(
                (path for path in candidates if path.is_file()),
                None,
            )
        return self._resolved[key]

    def queue_copy(self, source: Path, output_dir: Path) -> Path:
        destination = output_dir / source.name
        self._pending.setdefault(source, destination)
        return destination

    def copy_pending(self) -> None:
        for source, destination in self._pending.items():
            destination.parent.mkdir(parents=True, exist_ok=True)
            if (
                not destination.exists()
                or destination.stat().st_size != source.stat().st_size
            ):
                destination.write_bytes(source.read_bytes())
        logger.info("Icons copied: %s", len(self._pending))


def find_icon(properties: dict, icon_index: IconCache) -> Path | None:
    icon_data = properties.get("Icon")
    if not isinstance(icon_data, dict):
        return None
    for key in ICON_PATH_KEYS:
        value = icon_data.get(key)
        if isinstance(value, str) and ("/" in value or "\\" in value):
            result = icon_index.get(value)
            if result is not None:
                return result
    return None


def copy_site_assets(assets_root: Path, docs_root: Path) -> None:
    for source, destination in (
        (assets_root / "favicon.ico", docs_root / "assets" / "icons"),
        (assets_root / "T_Logo.webp", docs_root / "assets"),
    ):
        destination.mkdir(parents=True, exist_ok=True)
        target = destination / source.name
        if source.is_file() and (
            not target.exists() or target.stat().st_size != source.stat().st_size
        ):
            target.write_bytes(source.read_bytes())
