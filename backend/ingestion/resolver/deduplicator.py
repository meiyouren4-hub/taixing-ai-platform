"""Deduplicator - removes duplicate entities by name."""
import logging
logger = logging.getLogger(__name__)


def deduplicate(data: dict) -> dict:
    """Remove duplicate entities based on name (case-insensitive)."""
    result = {}
    for etype in ("characters", "factions", "events", "relations", "locations", "lore"):
        entities = data.get(etype, [])
        seen = set()
        unique = []
        for e in entities:
            key = _dedup_key(e, etype)
            if key not in seen:
                seen.add(key)
                unique.append(e)
        result[etype] = unique
    return result


def _dedup_key(entity: dict, etype: str) -> str:
    name = entity.get("name", "").strip().lower() if entity.get("name") else ""
    if etype == "relations":
        src = entity.get("source", "").strip().lower()
        tgt = entity.get("target", "").strip().lower()
        rt = entity.get("type", "").strip().upper()
        return f"{src}|{rt}|{tgt}"
    return name
