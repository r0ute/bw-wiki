import json
import os
import re
from pathlib import Path

BREADCRUMB_MARKER = "<!-- BREADCRUMBS -->"


def page_front_matter(title: str, description: str | None = None) -> list[str]:
    """Return standard page frontmatter and a breadcrumb generation marker."""
    lines = [
        "---",
        "layout: default",
        f"title: {json.dumps(title)}",
    ]

    if description:
        lines.append(f"description: {json.dumps(description)}")

    lines.extend(
        [
            "---",
            "",
            BREADCRUMB_MARKER,
            "",
        ]
    )

    return lines


def _front_matter_value(lines: list[str], key: str) -> str | None:
    """Read a scalar value from generated YAML frontmatter."""
    if not lines or lines[0].strip() != "---":
        return None

    prefix = f"{key}:"

    for line in lines[1:]:
        if line.strip() == "---":
            break

        if line.startswith(prefix):
            value = line[len(prefix) :].strip()

            try:
                parsed = json.loads(value)
            except json.JSONDecodeError:
                parsed = value.strip("'\"")

            return str(parsed) if parsed else None

    return None


def _markdown_text(value: str) -> str:
    """Escape Markdown syntax in breadcrumb labels."""
    return re.sub(
        r"([\\`*_{}\[\]()#+.!|>~-])",
        r"\\\1",
        value,
    )


def _render_breadcrumbs(
    output: Path,
    docs: Path,
    title: str | None,
    page_titles: dict[Path, str | None],
) -> str:
    """Render breadcrumbs using cached page titles and standard Markdown."""
    path_parts = output.relative_to(docs).parts

    home = os.path.relpath(docs / "index.md", output.parent).replace(
        os.sep,
        "/",
    )
    breadcrumbs = [f"[Home]({home})"]

    for index, segment in enumerate(path_parts[:-1], start=1):
        ancestor = docs.joinpath(*path_parts[:index])
        ancestor = ancestor.with_name(f"{ancestor.name}.md")
        label = segment.replace("-", " ").capitalize()

        if ancestor in page_titles:
            ancestor_title = page_titles[ancestor] or label
            href = os.path.relpath(ancestor, output.parent).replace(
                os.sep,
                "/",
            )
            breadcrumbs.append(f"[{_markdown_text(ancestor_title)}]({href})")
        else:
            breadcrumbs.append(_markdown_text(label))

    breadcrumbs.append(_markdown_text(title or output.stem))

    return " › ".join(breadcrumbs)


def add_page_navigation(docs: Path) -> None:
    """Generate Markdown breadcrumbs, a stable top anchor, and Back to Top links."""
    back_to_top = "[↑ Back to Top](#top)"
    pages = sorted(
        docs.rglob("*.md"),
        key=lambda output: (
            len(output.relative_to(docs).parts),
            output.relative_to(docs).as_posix(),
        ),
    )
    page_titles: dict[Path, str | None] = {}

    for output in pages:
        original = output.read_text(encoding="utf-8")
        lines = original.splitlines()
        title = _front_matter_value(lines, "title")
        page_titles[output] = title

        if BREADCRUMB_MARKER in lines:
            marker_index = lines.index(BREADCRUMB_MARKER)
            lines[marker_index] = _render_breadcrumbs(
                output,
                docs,
                title,
                page_titles,
            )

        heading_index = next(
            (
                index
                for index, line in enumerate(lines)
                if line.startswith("# ") and not line.startswith("## ")
            ),
            None,
        )

        if heading_index is not None:
            attribute_index = heading_index + 1

            if attribute_index < len(lines) and lines[attribute_index].startswith("{:"):
                attributes = lines[attribute_index]

                if "#top" not in attributes:
                    lines[attribute_index] = attributes.replace(
                        "{:",
                        "{: #top",
                        1,
                    )
            else:
                lines.insert(attribute_index, "{: #top}")

            if back_to_top not in lines:
                while lines and not lines[-1].strip():
                    lines.pop()

                lines.extend(
                    [
                        "",
                        back_to_top,
                        "",
                    ]
                )

        updated = "\n".join(lines).rstrip() + "\n"

        if updated != original:
            output.write_text(updated, encoding="utf-8")


def _render_group(group: dict) -> list[str]:
    """Render one generator group."""
    lines = [
        '<div class="data-group" markdown="1">',
        "",
        f"## {group['title']}",
        "",
    ]

    lines.extend(
        f"- [{page['title']}]({page['slug']}.md)"
        for page in sorted(
            group["pages"],
            key=lambda page: page["title"].lower(),
        )
    )

    lines.extend(
        [
            "",
            "</div>",
            "",
        ]
    )

    return lines


def _render_data(page_groups: list[dict]) -> list[str]:
    """Render generator groups in a CSS grid."""
    lines = [
        '<div class="data-groups">',
        "",
    ]

    for group in page_groups:
        lines.extend(_render_group(group))

    lines.extend(
        [
            "</div>",
            "",
        ]
    )

    return lines


def write_index_page(
    output: Path,
    page_groups: list[dict],
    logo: Path,
) -> None:
    """Write the root documentation index."""
    output.parent.mkdir(parents=True, exist_ok=True)

    version = (
        (output.parent.parent / "assets" / "version")
        .read_text(encoding="utf-8")
        .strip()
    )

    description = (
        "Bellwright Wiki covering quests, items, characters, animals, "
        "and merchants, with game data for equipment, resources, NPCs, "
        "and quest details."
    )

    lines = [
        "---",
        "layout: default",
        "title: Bellwright Wiki",
        f"description: {description}",
        "---",
        '<div class="logo"></div>',
        "",
        "# Bellwright Wiki",
        "",
        "A searchable **Bellwright** wiki, built directly from the game's own data.",
        "",
        f"![Game Version](https://img.shields.io/badge/Game%20Version-{version}-black?logo=unrealengine)",
        "[![GitHub](https://img.shields.io/badge/Source%20Code-GitHub-black?logo=github)](https://github.com/r0ute/bw-wiki)",
        *_render_data(page_groups),
    ]

    output.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )
