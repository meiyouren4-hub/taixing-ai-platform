"""Deduplicate and resolve entity conflicts."""
from typing import Any

def deduplicate(entities: list[dict], key: str = "name") -> list[dict]:
    seen = set()
    return [e for e in entities if e.get(key, "").lower().strip() not in seen and not seen.add(e.get(key, "").lower().strip())]

def resolve_aliases(entities: list[dict]) -> list[dict]:
    return entities
