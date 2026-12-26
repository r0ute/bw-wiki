# entity.py:
#   Entity model, registry, registration, lookup and link resolution.
#
# cache/:
#   Specialized domain data caches.
#
# indexer/:
#   Asset discovery, indexing, cache population and entity registration.
#
# renderer/:
#   Markdown rendering using cached data and the shared entity registry.
#
# main.py:
#   Orchestrates the two-phase lifecycle:
#     1. Clear entity registry.
#     2. Run all indexers.
#     3. Run all renderers.
#     4. Copy pending icons.
