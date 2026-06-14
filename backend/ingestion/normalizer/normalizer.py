"""Entity normalizer - standardizes field names and formats."""
import re


def normalize(data: dict) -> dict:
    """Normalize entity data: clean names, standardize formats."""
    result = {}
    for etype in ("characters", "factions", "events", "relations", "locations", "lore"):
        entities = data.get(etype, [])
        result[etype] = [_normalize_entity(e, etype) for e in entities]
    return result


def _normalize_entity(entity: dict, etype: str) -> dict:
    e = {k.strip(): v for k, v in entity.items()}
    if "name" in e and e["name"]:
        e["name"] = _clean_name(e["name"])
    if "description" in e and e["description"]:
        e["description"] = e["description"].strip()
    if etype == "characters":
        e.setdefault("power_level", 50)
        e.setdefault("morale", 50)
        e.setdefault("status", "idle")
    elif etype == "factions":
        e.setdefault("faction_type", "unknown")
    elif etype == "events":
        e.setdefault("chapter", "")
        e.setdefault("participants", [])
    elif etype == "relations":
        if "type" in e:
            e["type"] = e["type"].upper().strip()
    elif etype == "locations":
        e.setdefault("location_type", "unknown")
    elif etype == "lore":
        e.setdefault("category", "general")
        e.setdefault("tags", [])
    return e


def _clean_name(name: str) -> str:
    name = name.strip()
    name = re.sub(r"\s+", " ", name)
    words = name.split()
    if words and words[0][0].islower():
        words[0] = words[0].capitalize()
    return ' '.join(words)
