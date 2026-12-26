# Bellwright Wiki

![GitHub Actions Workflow Status](https://img.shields.io/github/actions/workflow/status/r0ute/bw-wiki/pages.yml)
![GitHub last commit](https://img.shields.io/github/last-commit/r0ute/bw-wiki)

A searchable, automatically generated wiki built from extracted **Bellwright** game data.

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

### Data flow

This diagram shows how extracted game data becomes generated documentation. Domain-specific indexers prepare their own cached results, while the shared registry makes canonical entity names and destinations available across domains.

```mermaid
flowchart TD
    Assets["Extracted game assets<br/>JSON and image files"]

    subgraph Setup["Shared setup"]
        Registry["Shared entity registry"]
        Icons["Icon cache"]
    end

    subgraph Indexing["Phase 1 — Indexing"]
        Indexers["Domain indexers"]
        DomainCaches["Domain-specific caches"]
        Results["Completed indexed results"]
    end

    subgraph Rendering["Phase 2 — Rendering"]
        Renderers["Domain renderers"]
        Markdown["Markdown page generation"]
    end

    subgraph Finalization["Finalization"]
        IndexPage["Documentation index"]
        Navigation["Page navigation"]
        PendingIcons["Queued icon copies"]
        SiteAssets["Favicon and logo copies"]
    end

    Output["docs/ — Markdown pages and site assets"]

    Assets --> Indexers
    Assets --> Icons
    Indexers --> DomainCaches
    DomainCaches --> Results
    Indexers --> Registry
    Results --> Renderers
    Registry --> Renderers
    Icons --> Renderers
    Renderers --> Markdown
    Markdown --> IndexPage
    IndexPage --> Navigation
    Navigation --> PendingIcons
    PendingIcons --> SiteAssets
    SiteAssets --> Output
    Markdown --> Output
```

### Execution sequence

The orchestrator runs each indexer to completion before it begins rendering. The renderers then consume the indexed results and shared services.

After rendering, the orchestrator:

1. Writes the documentation index.
2. Generates breadcrumbs, top anchors, and page navigation.
3. Copies queued icons.
4. Copies the favicon and logo.

Content-generation operations run before asset copying so that failures are detected before unnecessary filesystem writes.

```mermaid
sequenceDiagram
    autonumber
    participant Main as generator.main
    participant Indexer as Domain indexers
    participant Registry as Entity registry
    participant Renderer as Domain renderers
    participant Icons as Icon cache
    participant Output as docs/

    Main->>Registry: Clear registry
    Main->>Icons: Initialize icon cache

    Note over Main,Registry: Phase 1 — indexing
    loop For each domain
        Main->>Indexer: index(assets, registry)
        Indexer->>Registry: Register discovered entities
        Indexer-->>Main: Return indexed result
    end

    Note over Main,Renderer: Phase 2 — rendering
    loop For each domain
        Main->>Renderer: render(indexed result, paths, icon cache, registry)
        Renderer->>Registry: Resolve canonical names and destinations
        Renderer->>Icons: Resolve icons and queue copies
        Renderer->>Output: Write Markdown pages
        Renderer-->>Main: Return page group
    end

    Note over Main,Output: Finalization — content before asset copies
    Main->>Output: Write documentation index
    Main->>Output: Generate page navigation
    Main->>Icons: Copy queued icons
    Icons->>Output: Write icon files
    Main->>Output: Copy favicon and logo
```

### Component overview

The component view summarizes the major responsibilities without enumerating individual domain modules.

```mermaid
flowchart TB
    Main["generator.main<br/>Lifecycle orchestration"]

    subgraph Shared["Shared services"]
        Registry["Entity model and registry"]
        Icons["Icon cache and site assets"]
    end

    subgraph Indexing["Phase 1 — Indexing"]
        I1["Indexer 1"]
        IDots["..."]
        IN["Indexer N"]
    end

    subgraph Caches["Domain caches"]
        C1["Domain cache 1"]
        CDots["..."]
        CN["Domain cache N"]
    end

    subgraph Rendering["Phase 2 — Rendering"]
        R1["Renderer 1"]
        RDots["..."]
        RN["Renderer N"]
        Common["Shared Markdown and navigation helpers"]
    end

    Output["docs/ — Generated pages and assets"]

    Main --> Registry
    Main --> Icons
    Main --> I1
    Main --> IDots
    Main --> IN

    I1 --> C1
    IDots --> CDots
    IN --> CN

    C1 --> R1
    CDots --> RDots
    CN --> RN

    I1 --> Registry
    IDots --> Registry
    IN --> Registry

    Registry --> R1
    Registry --> RDots
    Registry --> RN
    Icons --> R1
    Icons --> RDots
    Icons --> RN

    R1 --> Common
    RDots --> Common
    RN --> Common
    Common --> Output
    Icons --> Output
    Main --> Output
```

### Responsibilities

| Component | Responsibility |
|---|---|
| `generator/main.py` | Initializes shared resources, clears the registry, runs every indexer, then runs every renderer and performs final documentation and asset work. |
| `generator/entity.py` | Defines the shared entity model and registry. It normalizes asset paths, stores canonical names and destinations, and resolves relative links from the source page. It has no domain-cache dependencies. |
| `generator/cache/` | Provides shared JSON and icon services plus specialized caches for domain data. |
| `generator/indexer/` | Discovers and parses domain assets, prepares the data required by rendering, and registers entities. Indexers do not generate Markdown. |
| `generator/renderer/` | Converts indexed domain data into Markdown and writes documentation. Renderers use the completed registry for cross-domain names and links. |
| `generator/renderer/common.py` | Provides shared page front matter, index-page generation, breadcrumbs, and page navigation. |

### Phase 1: indexing

`generator.main` clears the shared entity registry and initializes the icon cache. It then runs every domain indexer and collects each returned result.

Each domain indexer owns discovery and parsing for its domain. It populates its corresponding domain cache and registers entities using normalized asset paths rather than display names.

The item indexer is authoritative for item display names and output destinations. Other indexers may register fallback item information when they encounter item references, but those registrations cannot replace authoritative item records. Fallback registrations are resolved deterministically so registry results do not depend on indexer order.

### Phase 2: rendering

Only after every indexer has returned does `generator.main` invoke the corresponding domain renderers. Each renderer receives its corresponding indexed result, the documentation and icon output paths, the shared icon cache, and the shared entity registry.

Renderers use the registry to resolve canonical entity names and destinations. Relative links are calculated from the page being generated, so links work from different documentation directory depths.

Renderers write Markdown but do not perform domain discovery or directory scans.

### Finalization

After rendering, the orchestrator completes documentation generation before copying assets:

- The documentation index is written from the completed renderer results.
- Breadcrumbs, top anchors, and page navigation are generated for Markdown pages.
- Queued icon copies are performed after navigation succeeds.
- Favicon and logo copying is performed after pending icons have been copied.

### Shared asset handling

- JSON files are loaded through the shared JSON cache to avoid repeatedly decoding the same exported asset.
- Domain caches retain parsed structures and discovery results needed by their renderers.
- Icon lookup is cached and icon copies are queued and deduplicated.
- Pending icons are copied after all documentation-generation operations have completed.
- Favicon and logo copying is handled as the final asset-copying step.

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
