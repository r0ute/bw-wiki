
# Bellwright Wiki

![GitHub Actions Workflow Status](https://img.shields.io/github/actions/workflow/status/r0ute/bw-wiki/pages.yml)
![GitHub last commit](https://img.shields.io/github/last-commit/r0ute/bw-wiki)

A searchable, automatically generated wiki built from extracted **Bellwright** game data.

## Repository contents

- `assets/` — Extracted game assets, provided as a Git submodule.
- `docs/` — Generated Bellwright wiki documentation and site assets.
- `generator/` — Python package responsible for indexing game data and generating documentation.

Generated documentation covers items, item categories, quests, merchants, animals, characters, resources, equipment, and related game data.

## Generator architecture

The generator follows a two-phase architecture:

1. **Indexing** discovers and parses game data, prepares domain-specific caches, and registers entities.
2. **Rendering** uses the indexed data and shared registry to generate Markdown documentation.

All indexers complete before rendering begins. This ensures that renderers have access to a complete entity registry, allowing cross-domain references to resolve consistently without depending on indexer execution order.

### Data flow

```mermaid
flowchart TD
    Assets["Extracted game assets"]

    subgraph Indexing["Phase 1 — Indexing"]
        Indexers["Domain indexers"]
        Caches["Domain-specific caches"]
        Results["Indexed results"]
    end

    subgraph Shared["Shared services"]
        Registry["Entity registry"]
        Icons["Icon cache"]
    end

    subgraph Rendering["Phase 2 — Rendering"]
        Renderers["Domain renderers"]
        Markdown["Markdown documentation"]
    end

    Output["docs/ — Generated documentation and assets"]

    Assets --> Indexers
    Indexers --> Caches
    Caches --> Results
    Indexers --> Registry

    Results --> Renderers
    Registry --> Renderers
    Icons --> Renderers

    Renderers --> Markdown
    Markdown --> Output
    Icons --> Output
```

### Responsibilities

| Component | Responsibility |
|---|---|
| `generator/main.py` | Coordinates the indexing and rendering lifecycle. |
| `generator/entity.py` | Defines the shared entity model and registry used for canonical names and destinations. |
| `generator/cache/` | Provides shared JSON, icon, and domain-specific caching services. |
| `generator/indexer/` | Discovers and parses domain assets, prepares indexed results, and registers entities. |
| `generator/renderer/` | Generates Markdown documentation from indexed results. |
| `generator/renderer/common.py` | Provides shared documentation helpers, including page front matter, the documentation index, and navigation. |

### Indexing

Each domain indexer is responsible for discovering and parsing its domain's assets and preparing the data required by its renderer.

Indexers also register entities in the shared registry. Asset paths serve as canonical identifiers, allowing entities to be referenced consistently across domains.

The item indexer provides authoritative item names and output destinations. Other indexers may register fallback information when encountering item references, but cannot override authoritative records.

### Rendering

Renderers consume the completed results produced by their corresponding indexers.

The shared entity registry provides canonical names and destinations for cross-domain references. Relative links are calculated from the generated page location, supporting documentation pages at different directory depths.

Renderers are responsible for generating Markdown, not discovering domain assets.

### Shared services

- **Entity registry:** Maintains canonical entity information and resolves cross-domain references.
- **JSON caches:** Avoid repeatedly loading and decoding the same extracted data.
- **Icon cache:** Deduplicates icon lookups and defers file copying.
- **Documentation helpers:** Provide shared formatting and navigation functionality.

Documentation generation is completed before site assets are copied. This keeps filesystem operations toward the end of the generation process and helps detect content-generation failures before unnecessary asset writes.

## Running the generator

Run from the repository root:

```bash
python -m generator
```

The generator reads extracted game data from `assets/` and writes generated Markdown and site assets under `docs/`.

The GitHub Pages workflow runs the generator before building the Jekyll site and checks Python formatting with Ruff.

## Site

The wiki is deployed to two environments:

- **Stage:** [https://r0ute.github.io/bw-wiki/](https://r0ute.github.io/bw-wiki/)
- **Production:** [https://bellwright-wiki.github.io/](https://bellwright-wiki.github.io/)

The documentation covers Bellwright game data, including items, quests, NPCs, resources, crafting, and gameplay information.