"""Loader: Save canonical entities to PostgreSQL."""
import logging
from app.core.db import SessionLocal
from app.core.models import (
    CanonicalCharacter, CanonicalFaction, CanonicalEvent,
    CanonicalLocation, CanonicalLore, CanonicalRelation,
)
logger = logging.getLogger(__name__)


def save_to_postgres(data: dict) -> dict:
    """Save parsed entities to PostgreSQL canonical tables."""
    stats = {"characters": 0, "factions": 0, "events": 0,
             "locations": 0, "lore": 0, "relations": 0}
    db = SessionLocal()
    try:
        for c in data.get("characters", []):
            db.add(CanonicalCharacter(**{k: v for k, v in c.items() if k in (
                "name", "faction", "description", "power_level", "morale", "status", "aliases",
                "source_chapter_start", "source_chapter_end", "importance"
            )}))
            stats["characters"] += 1
        for f in data.get("factions", []):
            db.add(CanonicalFaction(**{k: v for k, v in f.items() if k in (
                "name", "leader", "description", "faction_type", "aliases",
                "source_chapter_start", "source_chapter_end"
            )}))
            stats["factions"] += 1
        for e in data.get("events", []):
            db.add(CanonicalEvent(**{k: v for k, v in e.items() if k in (
                "name", "description", "chapter", "aliases",
                "source_chapter_start", "source_chapter_end"
            )}))
            stats["events"] += 1
        for loc in data.get("locations", []):
            db.add(CanonicalLocation(**{k: v for k, v in loc.items() if k in (
                "name", "location_type", "parent_location", "description", "aliases",
                "source_chapter_start", "source_chapter_end"
            )}))
            stats["locations"] += 1
        for le in data.get("lore", []):
            db.add(CanonicalLore(**{k: v for k, v in le.items() if k in (
                "name", "content", "category", "tags", "aliases",
                "source_chapter_start", "source_chapter_end"
            )}))
            stats["lore"] += 1
        for r in data.get("relations", []):
            db.add(CanonicalRelation(**{k: v for k, v in r.items() if k in (
                "source_entity_type", "source_entity_name", "target_entity_type",
                "target_entity_name", "relationship_type", "strength", "context",
                "source_chapter_start", "source_chapter_end"
            )}))
            stats["relations"] += 1
        db.commit()
        logger.info("Saved to Postgres: %s", stats)
    except Exception as exc:
        db.rollback()
        logger.error("Postgres save failed: %s", exc)
        raise
    finally:
        db.close()
    return stats
