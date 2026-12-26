
# Generator architecture

## General requirements

- Implement a two-phase lifecycle: indexing followed by rendering.
- Keep responsibilities separated between entity registry, caches,
  indexers, renderers and main orchestration.
- Preserve existing generator functionality and output behavior.
- Do not remove existing features merely to simplify the architecture.
- Use old_generator/ as the functional reference for the new implementation.
- Do not use old_generator/ as a runtime dependency.
- Adapt existing functionality to the new architecture rather than
  blindly copying the old implementation.

## Directory responsibilities

- generator/entity.py:
  Entity model, shared registry, registration, lookup and link resolution.
  Use normalized asset paths as unique entity identifiers.
  Store entity type, canonical display name and destination.
  Calculate relative links at render time.
  Must not import domain modules or domain caches.

- generator/cache/:
  Specialized caches for icons, JSON assets and parsed domain data.
  Caches must retain everything required by renderers.
  Avoid unnecessary duplicate storage and parsing.

- generator/indexer/:
  Independent domain asset discovery and indexing.
  Parse assets, populate the corresponding domain caches and register
  discovered entities in generator/entity.py.
  Must not generate Markdown or write documentation pages.

- generator/renderer/:
  Independent domain Markdown rendering.
  Consume previously populated caches and resolve entity references
  through generator/entity.py.
  Must not discover assets, scan directories or reparse source JSON.

- generator/main.py:
  Owns lifecycle orchestration and shared infrastructure.

## Phase 1: Indexing

The main orchestrator must:

1. Clear the entity registry.
2. Initialize shared caches and resources.
3. Run every domain indexer.
4. Ensure every indexer completes before rendering begins.

Each indexer must:

1. Discover its domain assets.
2. Parse and validate discovered assets.
3. Populate its own domain cache.
4. Register discovered entities in the shared registry.
5. Preserve relationships between entities using normalized asset paths.

Indexers must be independent of execution order.

The item indexer owns authoritative item names and destinations.
Other indexers may register fallback information for referenced items,
but must never overwrite authoritative item information.

## Phase 2: Rendering

Only after every indexer completes, run all domain renderers.

Each renderer must:

1. Read its domain cache.
2. Resolve entity names and destinations through generator/entity.py.
3. Generate Markdown using the existing formatting and page structures.
4. Write documentation to the appropriate output paths.

Renderers must not depend on which indexer ran first.

Relative links must be calculated using the destination page
as the reference point.

All references to items must use the canonical item display name
and destination registered by the item indexer.

## Shared resources

- Preserve shared icon caching and deduplication.
- Renderers may queue icons for copying.
- Copy pending icons after all rendering completes.
- Preserve existing site asset copying behavior.
- Avoid repeated loading and parsing of identical JSON assets.

## old_generator reference requirements

Before implementing each new module, inspect its corresponding
old_generator implementation.

Use old_generator as the reference for:

- Asset discovery and parsing.
- Existing data models and transformations.
- Domain-specific business logic.
- Markdown formatting and page structure.
- Icon handling.
- Category and hierarchy generation.
- Output paths and filenames.
- Logging and diagnostics.
- Existing relationships and cross-domain references.

Preserve existing behavior unless a change is explicitly required
by the new architecture.

Do not omit functionality simply because it is not represented
in the initial new architecture skeleton.

## Architecture restrictions

- No rendering during indexing.
- No indexing during rendering.
- No domain cache imports inside the entity registry.
- No renderer imports inside indexers.
- No dependency on indexer execution order.
- No cross-domain cache population.
- No duplicate entity registries.
- No display-name-based entity identification.
- No use of site.baseurl for locally resolved paths.

## Validation

- Verify that all existing domain functionality is preserved.
- Verify that all indexers finish before any renderer executes.
- Verify cross-domain entity resolution.
- Verify canonical item names and destinations.
- Verify relative links from pages at different directory depths.
- Verify icon copying and deduplication.
- Verify generated filenames and Markdown output.
- Run relevant tests, linting and builds.
