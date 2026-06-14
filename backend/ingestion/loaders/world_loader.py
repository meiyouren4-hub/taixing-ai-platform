"""Loader: Import ingested entities into WorldState (single source of truth)."""
import logging
from app.core.world_engine import get_state, set_state
from app.core.world_state_store import save_state
from app.core.world_sync import sync_to_neo4j
logger = logging.getLogger(__name__)


def load_to_worldstate(data: dict) -> dict:
    """Load ingested entities into the canonical WorldState.

    This bridges the ingestion pipeline to GraphRAG, Chat, and World Engine.
    Each entity type is added to WorldState, version bumped, persisted, and synced to Neo4j.
    """
    state = get_state().clone()
    state.version += 1
    stats = {"characters": 0, "factions": 0, "events": 0,
             "relations": 0, "locations": 0, "lore": 0}

    for c in data.get("characters", []):
        state.add_character(
            name=c.get("name",""),
            faction=c.get("faction",""),
            description=c.get("description",""),
            power_level=c.get("power_level", 50),
            morale=c.get("morale", 50),
            status=c.get("status", "idle"),
        )
        stats["characters"] += 1

    for f in data.get("factions", []):
        state.add_faction(
            name=f.get("name",""),
            leader=f.get("leader",""),
            description=f.get("description",""),
        )
        stats["factions"] += 1

    for e in data.get("events", []):
        state.add_event(
            name=e.get("name",""),
            description=e.get("description",""),
            chapter=e.get("chapter",""),
            participants=e.get("participants", []),
        )
        stats["events"] += 1

    for loc in data.get("locations", []):
        state.add_location(
            name=loc.get("name",""),
            location_type=loc.get("location_type",""),
            parent_location=loc.get("parent_location",""),
            description=loc.get("description",""),
        )
        stats["locations"] += 1

    for le in data.get("lore", []):
        state.add_lore(
            name=le.get("name",""),
            content=le.get("content",""),
            category=le.get("category","general"),
        )
        stats["lore"] += 1

    for r in data.get("relations", []):
        state.add_relation(
            source=r.get("source",""),
            target=r.get("target",""),
            type=r.get("type","BELONGS_TO").upper(),
            context=r.get("context",""),
        )
        stats["relations"] += 1

    # Save to DB if available; always keep in-memory
    try:
        save_state(state)
    except Exception as exc:
        logger.warning("Could not persist WorldState to DB: %s", exc)
    try:
        sync_to_neo4j(state)
    except Exception as exc:
        logger.warning("Could not sync to Neo4j: %s", exc)
    set_state(state)
    logger.info("Loaded %s entities into WorldState (v%s)",
                 sum(stats.values()), state.version)
    return stats
