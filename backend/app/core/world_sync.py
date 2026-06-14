"""WorldState to Neo4j sync."""
from app.core.db import get_neo4j
from app.core.world_state import WorldState


def sync_to_neo4j(state):
    stats = {"nodes": 0, "rels": 0}
    with get_neo4j() as session:
        session.run("MATCH (n) DETACH DELETE n")
        for fn, f in state.factions.items():
            session.run("CREATE (n:Faction {name: $name, leader: $leader, description: $desc})", name=fn, leader=f.leader, desc=f.description)
            stats["nodes"] += 1
        for cn, c in state.characters.items():
            session.run("CREATE (n:Character {name: $name, faction: $faction, description: $desc, power_level: $pow, morale: $mor, status: $st})", name=cn, faction=c.faction, desc=c.description, pow=c.power_level, mor=c.morale, st=c.status)
            stats["nodes"] += 1
        for e in state.events:
            session.run("CREATE (n:Event {name: $name, description: $desc, chapter: $ch})", name=e.name, desc=e.description, ch=e.chapter)
            stats["nodes"] += 1
        for ln, l in state.locations.items():
            session.run("CREATE (n:Location {name: $name, location_type: $lt, parent_location: $pl, description: $desc})", name=ln, lt=l.location_type, pl=l.parent_location, desc=l.description)
            stats["nodes"] += 1
        for le in state.lore_entries:
            session.run("CREATE (n:Lore {name: $name, content: $content, category: $cat})", name=le.name, content=le.content, cat=le.category)
            stats["nodes"] += 1
        for te in state.timeline:
            session.run("CREATE (n:Timeline {name: $name, tick_number: $tick, description: $desc})", name="tick_" + str(te.tick), tick=te.tick, desc="")
            stats["nodes"] += 1
        for r in state.relationships:
            if r.type == "BELONGS_TO":
                session.run("MATCH (c:Character {name: $cn}) MATCH (f:Faction {name: $fn}) MERGE (c)-[:BELONGS_TO]->(f)", cn=r.source, fn=r.target)
            elif r.type == "FIGHTS":
                session.run("MATCH (a:Character {name: $an}) MATCH (b:Character {name: $bn}) MERGE (a)-[:FIGHTS {context: $ctx}]->(b)", an=r.source, bn=r.target, ctx=r.context)
            elif r.type == "APPEARS_IN":
                session.run("MATCH (n) WHERE n.name = $n AND (n:Character OR n:Faction) MATCH (e:Event {name: $e}) MERGE (n)-[:APPEARS_IN]->(e)", n=r.source, e=r.target)
            elif r.type == "LOCATED_AT":
                session.run("MATCH (n {name: $sn}) MATCH (l:Location {name: $tn}) MERGE (n)-[:LOCATED_AT]->(l)", sn=r.source, tn=r.target)
            elif r.type == "MENTIONS":
                session.run("MATCH (n {name: $sn}) MATCH (l:Lore {name: $tn}) MERGE (n)-[:MENTIONS]->(l)", sn=r.source, tn=r.target)
            elif r.type == "PART_OF":
                session.run("MATCH (n {name: $sn}) MATCH (t:Timeline {name: $tn}) MERGE (n)-[:PART_OF]->(t)", sn=r.source, tn=r.target)
            stats["rels"] += 1
    return stats


def sync_from_neo4j():
    state = WorldState()
    with get_neo4j() as session:
        for rec in session.run("MATCH (f:Faction) RETURN f"):
            d = dict(rec["f"]); state.add_faction(name=d.get("name",""), leader=d.get("leader",""), description=d.get("description",""))
        for rec in session.run("MATCH (c:Character) RETURN c"):
            d = dict(rec["c"]); state.add_character(name=d.get("name",""), faction=d.get("faction",""), description=d.get("description",""), power_level=d.get("power_level",50), morale=d.get("morale",50), status=d.get("status","idle"))
        for rec in session.run("MATCH (e:Event) RETURN e"):
            d = dict(rec["e"]); state.add_event(name=d.get("name",""), description=d.get("description",""), chapter=d.get("chapter",""))
        for rec in session.run("MATCH (c:Character)-[:BELONGS_TO]->(f:Faction) RETURN c.name AS s, f.name AS t"):
            state.add_relation(source=rec["s"], target=rec["t"], type="BELONGS_TO")
        for rec in session.run("MATCH (a:Character)-[r:FIGHTS]->(b:Character) RETURN a.name AS s, b.name AS t, r.context AS ctx"):
            state.add_relation(source=rec["s"], target=rec["t"], type="FIGHTS", context=rec.get("ctx",""))
        for rec in session.run("MATCH (n)-[:APPEARS_IN]->(e:Event) RETURN n.name AS s, e.name AS t"):
            state.add_relation(source=rec["s"], target=rec["t"], type="APPEARS_IN")
    return state
