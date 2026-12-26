"""Compatibility import surface for the single shared entity registry.

The registry itself lives in generator.entity; this module deliberately owns
no cache or registry state.
"""
from ..entity import Entity, EntityRegistry, registry

__all__ = ["Entity", "EntityRegistry", "registry"]
