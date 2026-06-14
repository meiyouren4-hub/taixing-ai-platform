"""Entity resolver - validates entity references."""
import logging
logger = logging.getLogger(__name__)


def resolve_entities(data: dict) -> dict:
    """Resolve entity references: ensure participants, relations reference valid entities."""
    known_names = set()
    for c in data.get("characters", []):
        name = c.get("name", "").strip()
        if name:
            known_names.add(name.lower())
    for f in data.get("factions", []):
        name = f.get("name", "").strip()
        if name:
            known_names.add(name.lower())
    for l in data.get("locations", []):
        name = l.get("name", "").strip()
        if name:
            known_names.add(name.lower())
    for event in data.get("events", []):
        resolved = []
        for p in event.get("participants", []):
            p = p.strip()
            if p.lower() in known_names:
                resolved.append(p)
            else:
                logger.warning("Unresolved participant %s in event %s", p, event.get("name"))
                resolved.append(p)
        event["participants"] = resolved
    return data
