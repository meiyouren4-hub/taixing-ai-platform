"""Loader: Save relations to Neo4j graph."""
import logging
from app.core.db import get_neo4j
logger = logging.getLogger(__name__)


def save_relations_to_neo4j(data: dict) -> dict:
    """Save entities as Neo4j nodes and relationships."""
    stats = {"nodes": 0, "rels": 0}
    with get_neo4j() as session:
        session.run("MATCH (n) DETACH DELETE n")
        for f in data.get("factions", []):
            session.run("CREATE (n:Faction {name: , leader: , description: })", name=f.get("name",""), leader=f.get("leader",""), desc=f.get("description",""))
            stats["nodes"] += 1
        for c in data.get("characters", []):
            session.run("CREATE (n:Character {name: , faction: , description: , power_level: , morale: , status: })", name=c.get("name",""), faction=c.get("faction",""), desc=c.get("description",""), pow=c.get("power_level",50), mor=c.get("morale",50), st=c.get("status","idle"))
            stats["nodes"] += 1
        for e in data.get("events", []):
            session.run("CREATE (n:Event {name: , description: , chapter: })", name=e.get("name",""), desc=e.get("description",""), ch=e.get("chapter",""))
            stats["nodes"] += 1
        for loc in data.get("locations", []):
            session.run("CREATE (n:Location {name: , location_type: , parent_location: , description: })", name=loc.get("name",""), lt=loc.get("location_type",""), pl=loc.get("parent_location",""), desc=loc.get("description",""))
            stats["nodes"] += 1
        for le in data.get("lore", []):
            session.run("CREATE (n:Lore {name: , content: , category: })", name=le.get("name",""), content=le.get("content",""), cat=le.get("category","general"))
            stats["nodes"] += 1
        for r in data.get("relations", []):
            _create_relationship(session, r)
            stats["rels"] += 1
    logger.info("Saved to Neo4j: %s nodes, %s rels", stats["nodes"], stats["rels"])
    return stats


def _create_relationship(session, r: dict):
    rtype = r.get("type", "").upper()
    source = r.get("source", "")
    target = r.get("target", "")
    ctx = r.get("context", "")
    if rtype == "BELONGS_TO":
        session.run("MATCH (c:Character {name: }) MATCH (f:Faction {name: }) MERGE (c)-[:BELONGS_TO]->(f)", s=source, t=target)
    elif rtype == "FIGHTS":
        session.run("MATCH (a {name: }) MATCH (b {name: }) MERGE (a)-[:FIGHTS {context: }]->(b)", s=source, t=target, ctx=ctx)
    elif rtype == "APPEARS_IN":
        session.run("MATCH (n {name: }) MATCH (e:Event {name: }) MERGE (n)-[:APPEARS_IN]->(e)", s=source, t=target)
    elif rtype == "LOCATED_AT":
        session.run("MATCH (n {name: }) MATCH (l:Location {name: }) MERGE (n)-[:LOCATED_AT]->(l)", s=source, t=target)
    elif rtype == "MENTIONS":
        session.run("MATCH (n {name: }) MATCH (l:Lore {name: }) MERGE (n)-[:MENTIONS]->(l)", s=source, t=target)
    elif rtype == "PART_OF":
        session.run("MATCH (n {name: }) MATCH (t:Timeline {name: }) MERGE (n)-[:PART_OF]->(t)", s=source, tn=target)
