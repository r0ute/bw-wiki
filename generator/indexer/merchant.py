"""Merchant-domain indexing."""

from ..cache.merchant import MerchantCache
from .merchant_scanner import discover_merchants


def index(assets_root, registry):
    cache = MerchantCache(assets_root)
    unresolved = []
    merchants = discover_merchants(cache, unresolved)
    for merchant in merchants:
        source = merchant.get("source")
        if source:
            display_name = merchant.get("name") or merchant.get(
                "profession", "Merchant"
            )
            registry.register(source, "merchant", display_name)
        for offer in merchant.get("offers", []):
            asset_path = offer.get("asset_path")
            if asset_path:
                registry.register(asset_path, "item", offer.get("item", "Item"))
    return {"cache": cache, "merchants": merchants, "unresolved": unresolved}
