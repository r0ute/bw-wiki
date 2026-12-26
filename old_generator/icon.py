import logging
from pathlib import Path

ICON_EXTENSIONS = (".webp", ".ico")
ICON_PATH_KEYS = ("ObjectPath", "AssetPathName", "ObjectName")

logger = logging.getLogger(__name__)


class IconCache:
    """Resolve only requested Unreal icon paths and defer their copies."""

    def __init__(self, assets_root: Path, output_dir: Path) -> None:
        self.assets_root = assets_root
        self.content_root = assets_root / "Bellwright" / "Content"
        self.output_dir = output_dir
        self._resolved: dict[str, Path | None] = {}
        self._pending: dict[Path, Path] = {}

    @staticmethod
    def _normalise_asset_path(value: str) -> str:
        value = value.strip()

        if "'" in value:
            parts = value.split("'")
            if len(parts) >= 3 and parts[1]:
                value = parts[1]

        value = value.replace("\\", "/")
        value = value.split(".", 1)[0]
        value = value.lstrip("/")

        if value.startswith("Game/"):
            value = value[len("Game/") :]

        path = Path(value)
        if not value or path.is_absolute() or ".." in path.parts:
            return ""

        return path.as_posix()

    def get(self, asset_path: str) -> Path | None:
        """Resolve one requested reference without traversing the asset tree."""
        relative = self._normalise_asset_path(asset_path)
        if not relative:
            return None

        cached_key = relative.casefold()
        if cached_key in self._resolved:
            return self._resolved[cached_key]

        candidate = self.content_root / relative
        if candidate.suffix:
            candidates = (candidate,)
        else:
            candidates = tuple(
                candidate.with_suffix(extension) for extension in ICON_EXTENSIONS
            )

        result = next(
            (path for path in candidates if path.is_file()),
            None,
        )
        self._resolved[cached_key] = result
        return result

    def queue_copy(self, source: Path, output_dir: Path) -> Path:
        destination = output_dir / source.name
        self._pending.setdefault(source, destination)
        return destination

    def copy_pending(self) -> None:
        """Copy each requested icon once, after module generation."""
        for source, destination in self._pending.items():
            destination.parent.mkdir(parents=True, exist_ok=True)
            if (
                not destination.exists()
                or destination.stat().st_size != source.stat().st_size
            ):
                destination.write_bytes(source.read_bytes())

        logger.info("Icons copied: %s", len(self._pending))


def asset_path_stem(asset_path_name: str) -> str:
    """Return the final object name from an Unreal/FModel asset reference."""
    if not isinstance(asset_path_name, str) or not asset_path_name:
        return ""

    value = asset_path_name.strip()
    if "'" in value:
        parts = value.split("'")
        if len(parts) >= 3 and parts[1]:
            value = parts[1]

    return Path(value.replace("\\", "/").split(".", 1)[0]).name


def find_icon(
    properties: dict,
    icon_index: IconCache,
) -> Path | None:
    """Resolve Properties.Icon only when a generator requests it."""
    icon_data = properties.get("Icon")
    if not isinstance(icon_data, dict):
        return None

    for key in ICON_PATH_KEYS:
        value = icon_data.get(key)
        if not isinstance(value, str) or not value:
            continue

        # ObjectName is useful only when it contains a full asset path.
        if "/" not in value and "\\" not in value:
            continue

        result = icon_index.get(value)
        if result is not None:
            return result

    return None


def copy_icon_immediately(icon: Path, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / icon.name
    if not destination.exists() or destination.stat().st_size != icon.stat().st_size:
        destination.write_bytes(icon.read_bytes())
    return destination


def copy_site_assets(assets_root: Path, docs_root: Path) -> None:
    copy_icon_immediately(
        assets_root / "favicon.ico",
        docs_root / "assets" / "icons",
    )
    copy_icon_immediately(
        assets_root / "T_Logo.webp",
        docs_root / "assets",
    )
