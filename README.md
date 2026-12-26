# Bellwright Wiki

![GitHub Actions Workflow Status](https://img.shields.io/github/actions/workflow/status/r0ute/bw-wiki/pages.yml)
![GitHub last commit](https://img.shields.io/github/last-commit/r0ute/bw-wiki)

Extracted and generated data from the **Bellwright** game.

## Repository contents

- `assets/` — Extracted game assets, provided as a Git submodule.
- `docs/` — Generated Bellwright wiki documentation and site assets.
- `generator/` — Python package that indexes game data and renders the wiki.

Generated documentation covers items, item categories, quests, merchants, animals, characters, resources, equipment, and related game data.

## Generator architecture

The generator uses a strict two-phase lifecycle:

1. **Indexing** discovers and parses domain assets, prepares domain caches, and registers entities.
2. **Rendering** consumes the completed index results, resolves cross-domain references, and writes Markdown pages.

All domain indexers finish before any renderer starts. This ensures that renderers see a complete entity registry and do not depend on indexer execution order.

### Component diagram

```mermaid
flowchart TB
    Main[generator.main<br/>Lifecycle orchestration]

    subgraph Shared["Shared services"]
        Entity[Entity model and registry<br/>generator.entity]
        JSON[Shared JSON cache<br/>generator.cache.json]
        Icons[Icon cache and site assets<br/>generator.cache.icon]
    end

    subgraph Indexing["Phase 1 — Indexing"]
        AI[Animal indexer]
        CI[Character indexer]
        II[Item indexer]
        MI[Merchant indexer]
        QI[Quest indexer]
    end

    subgraph DomainCaches["Domain caches"]
        AC[Animal cache]
        CC[Character cache]
        IC[Item asset cache]
        MC[Merchant cache]
        QC[Quest cache]
    end

    subgraph Rendering["Phase 2 — Rendering"]
        AR[Animal renderer]
        CR[Character renderer]
        IR[Item renderer]
        MR[Merchant renderer]
        QR[Quest renderer]
        Common[Shared Markdown and navigation helpers]
    end

    Output[docs/ Markdown pages and site assets]

    Main --> Entity
    Main --> JSON
    Main --> Icons
    Main --> AI
    Main --> CI
    Main --> II
    Main --> MI
    Main --> QI

    AI --> AC
    CI --> CC
    II --> IC
    MI --> MC
    QI --> QC

    AC --> AR
    CC --> CR
    IC --> IR
    MC --> MR
    QC --> QR

    AI --> Entity
    CI --> Entity
    II --> Entity
    MI --> Entity
    QI --> Entity

    Main -. starts rendering after all indexers finish .-> AR
    Main -.-> CR
    Main -.-> IR
    Main -.-> MR
    Main -.-> QR

    Entity --> AR
    Entity --> CR
    Entity --> IR
    Entity --> MR
    Entity --> QR

    Icons --> AR
    Icons --> CR
    Icons --> IR
    Icons --> MR

    AR --> Common
    CR --> Common
    IR --> Common
    MR --> Common
    QR --> Common
    Common --> Output
    Icons --> Output
    Main --> Output
```

### Responsibilities

| Component | Responsibility |
|---|---|
| `generator/main.py` | Initializes shared resources, clears the registry, runs every indexer, then runs every renderer and performs final asset and navigation work. |
| `generator/entity.py` | Defines the shared entity model and registry. It normalizes asset paths, stores canonical names and destinations, and resolves relative links from the source page. It has no domain-cache dependencies. |
| `generator/cache/` | Provides shared JSON and icon services plus specialized caches for animal, character, item, merchant, and quest data. |
| `generator/indexer/` | Discovers and parses domain assets, prepares the data required by rendering, and registers entities. Indexers do not generate Markdown. |
| `generator/renderer/` | Converts indexed domain data into Markdown and writes documentation. Renderers use the completed registry for cross-domain names and links. |
| `generator/renderer/common.py` | Provides shared page front matter, index-page generation, breadcrumbs, and page navigation. |

### Phase 1: indexing

`generator.main` clears the shared entity registry, initializes the icon cache, copies site assets, and primes the shared JSON cache. It then runs the domain indexers:

- `generator.indexer.animal`
- `generator.indexer.character`
- `generator.indexer.item`
- `generator.indexer.merchant`
- `generator.indexer.quest`

Each indexer owns discovery and parsing for its domain. It populates its domain cache and registers entities using normalized asset paths rather than display names.

The item indexer is authoritative for item display names and output destinations. Other indexers may register fallback item information when they encounter item references, but those registrations cannot replace authoritative item records. Fallback registrations are resolved deterministically so registry results do not depend on indexer order.

### Phase 2: rendering

Only after all five indexers have returned does `generator.main` invoke the renderers:

- `generator.renderer.animal`
- `generator.renderer.character`
- `generator.renderer.item`
- `generator.renderer.merchant`
- `generator.renderer.quest`

Each renderer receives its corresponding indexed result, the documentation and icon output paths, the shared icon cache, and the shared entity registry. Renderers use the registry to resolve canonical entity names and destinations. Relative links are calculated from the page being generated, so links work from different documentation directory depths.

Renderers write Markdown but do not perform domain discovery or directory scans. After rendering, the orchestrator copies queued icons, writes the documentation index, and adds breadcrumbs and page navigation.

### Shared asset handling

- JSON files are loaded through the shared JSON cache to avoid repeatedly decoding the same exported asset.
- Domain caches retain parsed structures and discovery results needed by their renderers.
- Icon lookup is cached and icon copies are queued and deduplicated.
- Pending icons are copied after all renderers have completed.
- Favicon and logo copying is handled as shared site-asset setup.

## Running the generator

Run from the repository root with Python:

```bash
python -m generator
```

The generator reads extracted game data from `assets/` and writes generated Markdown and site assets under `docs/`.

The GitHub Pages workflow runs the generator before building the Jekyll site. It also checks Python formatting with Ruff.

## Site

[View the Bellwright Wiki](https://r0ute.github.io/bw-wiki/)

The documentation covers Bellwright game data, including items, quests, NPCs, resources, crafting, and gameplay information.
