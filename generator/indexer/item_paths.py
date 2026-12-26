"""Deterministic item output-path planning, completed during indexing."""

from pathlib import Path


def _group_ancestors(index, node):
    return [index.nodes[key] for key in node.group_ancestors]


def _category_path(index, node, populated_categories):
    ancestors = _group_ancestors(index, node)
    parts = [index.slug(group.title) for group in ancestors]
    singleton = next(
        (
            group
            for group in reversed(ancestors)
            if group.is_group and len(populated_categories[group.key]) == 1
        ),
        None,
    )
    if singleton is not None:
        groups = ancestors[: ancestors.index(singleton) + 1]
        return (
            "/".join(["items", *(index.slug(group.title) for group in groups)]) + ".md"
        )
    return "/".join(["items", *parts, index.slug(node.title) + ".md"])


def _item_slug(item, used):
    base = item.name or item.stem
    slug = index_slug(base)
    if slug in used:
        slug = f"{slug}-{index_slug(item.stem)}"
    suffix = 2
    while slug in used:
        slug = f"{index_slug(base)}-{suffix}"
        suffix += 1
    used.add(slug)
    return slug


def index_slug(value):
    import re

    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-") or "category"


def item_output_paths(index, by_category, populated_categories, docs):
    outputs = {}
    for node in index.nodes.values():
        items = by_category.get(node.key, [])
        if not items:
            continue
        category_output = docs / _category_path(index, node, populated_categories)
        directory = category_output.with_suffix("")
        used = set()
        for item in sorted(
            items,
            key=lambda value: (value.name.casefold(), value.stem.casefold()),
        ):
            outputs[item.path] = directory / f"{_item_slug(item, used)}.md"
    return outputs
