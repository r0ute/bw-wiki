import logging
from pathlib import Path
from time import perf_counter

from . import icon, renderer
from .animal import generator as animal_generator
from .character import generator as character_generator
from .item import generator as item_generator
from .logging_config import TIMING_LEVEL, configure_logging
from .merchant import generator as merchant_generator
from .quest import generator as quest_generator

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
ASSETS = ROOT / "assets"
ICON_OUT = DOCS / "assets" / "icons"

logger = logging.getLogger(__name__)


def main() -> None:
    configure_logging()

    icon_cache = icon.IconCache(ASSETS, ICON_OUT)

    icon.copy_site_assets(
        ASSETS,
        DOCS,
    )

    generators = (
        animal_generator.generate,
        character_generator.generate,
        item_generator.generate,
        merchant_generator.generate,
        quest_generator.generate,
    )

    tasks = [
        (
            generator.__module__,
            generator,
            (ASSETS, DOCS, ICON_OUT, icon_cache),
            True,
        )
        for generator in generators
    ]
    tasks.append(
        (
            "icon_cache.copy_pending",
            icon_cache.copy_pending,
            (),
            False,
        )
    )

    page_groups = []

    for name, task, args, collect_result in tasks:
        started = perf_counter()

        try:
            result = task(*args)
            if collect_result:
                page_groups.append(result)
        finally:
            elapsed = perf_counter() - started
            logger.log(TIMING_LEVEL, "%s: %.3fs", name, elapsed)

    renderer.write_index_page(
        DOCS / "index.md",
        page_groups,
        ASSETS / "T_Logo.webp",
    )
    renderer.add_page_navigation(DOCS)


if __name__ == "__main__":
    main()
