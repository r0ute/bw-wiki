# Stores lightweight information about discovered entities.
#
# Uses the normalized asset path as the registry key:
#
# item_id = normalize_asset_path(
#     "/Game/Mist/Data/Items/Resources/Tier0/Raw/Sage.0"
# )
#
# Result:
# "/Game/Mist/Data/Items/Resources/Tier0/Raw/Sage"
#
# Example registry:
#
# ENTITIES = {
#     "/Game/Mist/Data/Items/Resources/Tier0/Raw/Sage": {
#         "type": "item",
#         "name": "Sage",
#         "destination": "items/sage.md",
#     },
#     "/Game/Mist/Data/Quests/Chapter1/CollectSage": {
#         "type": "quest",
#         "name": "Collect Sage",
#         "destination": "quests/collect-sage.md",
#     },
#     "/Game/Mist/Data/Animals/Deer/Deer": {
#         "type": "animal",
#         "name": "Deer",
#         "destination": "animals/deer.md",
#     },
# }
#
# Responsibilities:
#
# - Register entities discovered during indexing.
# - Identify entities using their normalized asset paths.
# - Store entity type, canonical display name, and destination.
# - Allow modules to resolve entity names and destinations.
# - Calculate relative links at render time using the source page.
#
# Registration rules:
#
# - Every entity is identified by its normalized asset path.
# - The item module is authoritative for item display names and destinations.
# - Other modules may register fallback information for items.
# - Fallback registrations must never overwrite authoritative item data.
# - Registering the same entity multiple times must not create duplicates.
#
# Lifecycle:
#
# 1. clear() resets the registry before indexing.
# 2. register() adds or updates discovered entities during indexing.
# 3. resolve() retrieves entity information during rendering.
# 4. resolve_link() calculates a relative link from the source page.
#
# The registry must not:
#
# - Import domain modules.
# - Import domain caches.
# - Depend on indexing execution order.
# - Store complete domain-specific entity data.
