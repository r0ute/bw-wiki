from __future__ import annotations

from pathlib import Path

from ..renderer import page_front_matter


def markdown_value(value):
    if value is None:
        return ""

    return str(value).replace("|", r"\|").replace("\r\n", "\n").replace("\n", "<br>")


def render_table(rows, headers):
    if not headers:
        return []

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]

    lines += [
        "| "
        + " | ".join(markdown_value(row.get(header, "")) for header in headers)
        + " |"
        for row in rows
    ]

    return lines


def _description(
    title: str,
    parent: str | None = None,
) -> str:
    if parent:
        return (
            f"Browse {title} in {parent} for Bellwright, including "
            "item stats, properties, and related game data."
        )

    return (
        f"Browse {title} items in Bellwright, including "
        "in-game stats, properties, and related data."
    )


def _group_description(title: str) -> str:
    return (
        f"Explore {title} item categories in Bellwright "
        "and browse their available game data."
    )


def render_page(
    title,
    *,
    rows=None,
    headers=None,
    links=None,
    parent=None,
):
    lines = [
        *page_front_matter(title, _description(title, parent)),
        f"# {title}",
        '{: data-pagefind-meta="title"}',
        "",
    ]

    if links:
        lines.extend(f"- [{link_title}]({url})" for link_title, url in links)
        lines.append("")

    if rows is not None and headers:
        lines.extend(render_table(rows, headers))
        lines.append("")

    return "\n".join(lines)


def write_page(
    output: Path,
    title: str,
    *,
    rows=None,
    headers=None,
    links=None,
    parent=None,
):
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        render_page(
            title,
            rows=rows,
            headers=headers,
            links=links,
            parent=parent,
        ),
        encoding="utf-8",
    )


def _render_crafting_recipes(recipes: list[dict]) -> list[str]:
    lines = [
        "## Crafting Recipe",
        "",
    ]

    multiple_recipes = len(recipes) > 1

    for index, recipe in enumerate(recipes, start=1):
        if multiple_recipes:
            lines.extend(
                [
                    f"### Recipe {index}",
                    "",
                ]
            )

        ingredients = recipe.get("ingredients", [])

        if ingredients:
            lines.extend(
                [
                    "**Ingredients**",
                    "",
                    *render_table(
                        [
                            {
                                "Ingredient": ingredient.get("name", ""),
                                "Quantity": ingredient.get("quantity", ""),
                            }
                            for ingredient in ingredients
                        ],
                        ["Ingredient", "Quantity"],
                    ),
                    "",
                ]
            )

        details = {
            "Category": recipe.get("category"),
            "Required Unlock": recipe.get("unlock"),
            "Required Skill": recipe.get("skill"),
            "Crafting Time (seconds)": recipe.get("crafting_time"),
            "Output": recipe.get("output"),
        }

        details = {
            key: value for key, value in details.items() if value not in (None, "")
        }

        if details:
            lines.extend(
                [
                    "**Recipe Details**",
                    "",
                    *render_table(
                        [details],
                        list(details),
                    ),
                    "",
                ]
            )

    return lines


def render_item_page(
    title: str,
    *,
    parent: str,
    parent_link: str | None = None,
    rows: list[dict],
    icon: str = "",
) -> str:
    description = (
        f"{title} in Bellwright: stats, properties, crafting details, "
        f"and other item information. Category: {parent}."
    )

    recipe_data = next(
        (row.get("Value") for row in rows if row.get("Property") == "Crafting Recipe"),
        None,
    )

    property_rows = [row for row in rows if row.get("Property") != "Crafting Recipe"]

    escaped_parent = parent.replace("\\", r"\\").replace("[", r"\[").replace("]", r"\]")

    lines = [
        *page_front_matter(title, description),
        f"# {title}",
        '{: #top data-pagefind-meta="title"}',
        "",
    ]

    if icon:
        lines.extend([f"{icon}{{: .item-icon }}", ""])

    lines.extend(
        [
            "## Properties",
            "",
            *render_table(property_rows, ["Property", "Value"]),
            "",
        ]
    )

    if isinstance(recipe_data, list) and recipe_data:
        lines.extend(_render_crafting_recipes(recipe_data))

    lines.extend(["---", ""])

    if parent_link:
        lines.append(f"[← {escaped_parent}]({parent_link})")
    else:
        lines.append(f"← {escaped_parent}")

    lines.append("")

    return "\n".join(lines)


def write_item_page(
    output: Path,
    title: str,
    *,
    parent: str,
    parent_link: str | None = None,
    rows: list[dict],
    icon: str = "",
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        render_item_page(
            title,
            parent=parent,
            parent_link=parent_link,
            rows=rows,
            icon=icon,
        ),
        encoding="utf-8",
    )


def _add_markdown_extension(line: str) -> str:
    """Add .md to a generated Markdown link target."""
    marker = "]("
    start = line.rfind(marker)

    if start == -1:
        return line

    end = line.find(")", start + len(marker))

    if end == -1:
        return line

    target = line[start + len(marker) : end]

    if target and not target.endswith(".md"):
        return f"{line[:end]}.md{line[end:]}"

    return line


def render_tree_page(
    title: str,
    tree: list[str],
) -> str:
    lines = [
        *page_front_matter(title, _group_description(title)),
        f"# {title}",
        '{: data-pagefind-meta="title"}',
        "",
        *(_add_markdown_extension(line) for line in tree),
        "",
    ]

    return "\n".join(lines)


def write_tree_page(
    output: Path,
    title: str,
    tree: list[str],
):
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_tree_page(title, tree), encoding="utf-8")
