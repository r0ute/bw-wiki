# Each domain module populates the shared registry through its own index() function.
#
# def index():
#     for asset in discover_items():
#         item = parse_item(asset)

#         cache.item.add(item)

#         entity.register(
#             asset_path=item.asset_path,
#             entity_type="item",
#             name=item.name,
#             destination=item.destination,
#         )
