"""Load entities into PostgreSQL and Neo4j."""
from typing import Any

def load_to_postgres(entities: list[dict], entity_type: str, db_session) -> list[Any]:
    from app.core.models import Character, Event, Faction
    model_map = {"character": Character, "event": Event, "faction": Faction}
    model = model_map.get(entity_type.lower())
    if not model:
        raise ValueError(f"Unknown entity type: {entity_type}")
    created = []
    for e in entities:
        obj = model(**e)
        db_session.add(obj)
        created.append(obj)
    db_session.flush()
    return created

def load_to_neo4j(entities: list[dict], entity_type: str, driver=None) -> list[dict]:
    from app.core.graph_service import import_character, import_event, import_faction
    fn_map = {"character": import_character, "event": import_event, "faction": import_faction}
    fn = fn_map.get(entity_type.lower())
    if not fn:
        raise ValueError(f"Unknown entity type: {entity_type}")
    return [fn(**e) for e in entities]
