"""Graph query service - reads from canonical WorldState."""
from app.core.world_engine import get_state

def _s():
    return get_state()

def get_graph_context(character_name):
    state = _s()
    c = state.get_character(character_name)
    if not c: return "[Character not found]"
    lines = [f"Description: {c.description or 'Unknown'}"]
    if c.faction:
        f = state.get_faction(c.faction)
        if f: lines.append(f"Faction: {f.name} (Leader: {f.leader})")
    rels = state.get_relations_for(character_name)
    if rels:
        lines.append("Relationships:")
        for r in rels:
            if r.source == character_name: lines.append(f"  - {r.type} -> {r.target}")
            else: lines.append(f"  - {r.source} -> {r.type} (you)")
    evs = state.get_events_for(character_name)
    if evs:
        lines.append("Events:")
        for e in evs:
            ch = f" (Ch. {e.chapter})" if e.chapter else ""
            lines.append(f"  - {e.name}{ch}")
    return "\n".join(lines)

def search_entities(query):
    q = query.lower(); s = _s()
    r = [{"name":c.name,"type":"Character","faction":c.faction} for c in s.characters.values() if q in c.name.lower()]
    r += [{"name":e.name,"type":"Event","chapter":e.chapter} for e in s.events if q in e.name.lower()]
    r += [{"name":f.name,"type":"Faction","leader":f.leader} for f in s.factions.values() if q in f.name.lower()]
    return r

def list_nodes(label):
    s = _s()
    if label == "Character": return [{"name":c.name,"faction":c.faction,"description":c.description,"power_level":c.power_level,"morale":c.morale,"status":c.status} for c in s.characters.values()]
    if label == "Event": return [{"name":e.name,"description":e.description,"chapter":e.chapter,"participants":e.participants} for e in s.events]
    if label == "Faction": return [{"name":f.name,"leader":f.leader,"description":f.description} for f in s.factions.values()]
    if label == "Location": return [{"name":l.name,"location_type":l.location_type,"parent_location":l.parent_location,"description":l.description} for l in s.locations.values()]
    if label == "Lore": return [{"name":le.name,"category":le.category,"tags":le.tags,"content":le.content[:200] if le.content else ""} for le in s.lore_entries]
    if label == "Timeline": return [{"name":f"tick_{te.tick}","tick_number":te.tick,"event_references":te.event_names} for te in s.timeline]
    return []

def search_nodes(label, keyword):
    q = keyword.lower()
    return [n for n in list_nodes(label) if q in n.get("name","").lower()]

def get_entity_relations(entity_name):
    s = _s()
    return [{"source":r.source,"target":r.target,"type":r.type,"context":r.context} for r in s.relationships if r.source == entity_name or r.target == entity_name]

def get_faction_structure(faction_name):
    s = _s()
    f = s.get_faction(faction_name)
    if not f: return {"error": f"Faction '{faction_name}' not found"}
    members = [c.name for c in s.characters.values() if c.faction == faction_name]
    events = [{"name":e.name,"chapter":e.chapter} for e in s.events if faction_name in e.participants or any(m in e.participants for m in members)]
    rivals = {}
    for r in s.relationships:
        if r.type == "FIGHTS":
            for m in members:
                if r.source == m:
                    tc = s.get_character(r.target)
                    if tc and tc.faction and tc.faction != faction_name: rivals[tc.faction] = rivals.get(tc.faction,0)+1
                elif r.target == m:
                    sc = s.get_character(r.source)
                    if sc and sc.faction and sc.faction != faction_name: rivals[sc.faction] = rivals.get(sc.faction,0)+1
    return {"faction":{"name":f.name,"leader":f.leader,"description":f.description},"members":members,"related_events":events,"rivals":[{"faction":k,"conflicts":v} for k,v in sorted(rivals.items(),key=lambda x:-x[1])]}

def get_event_chain(event_name="", all_events=False):
    s = _s()
    matched = s.events if all_events else [e for e in s.events if event_name.lower() in e.name.lower()]
    chain = []
    for e in matched:
        chars = [r.source for r in s.relationships if r.type == "APPEARS_IN" and r.target == e.name]
        facs = set()
        for cn in chars:
            c = s.get_character(cn)
            if c and c.faction: facs.add(c.faction)
        chain.append({"name":e.name,"chapter":e.chapter,"description":e.description,"characters":chars,"factions":list(facs)})
    return {"events":chain,"total":len(chain)}

def graphrag_query(keyword):
    q = keyword.lower(); s = _s()
    chars = [{"name":c.name,"faction":c.faction,"description":c.description} for c in s.characters.values() if q in c.name.lower()]
    events = [{"name":e.name,"chapter":e.chapter,"description":e.description} for e in s.events if q in e.name.lower()]
    factions = [{"name":f.name,"leader":f.leader,"description":f.description} for f in s.factions.values() if q in f.name.lower()]
    names = set()
    for c in chars: names.add(c["name"])
    for e in events: names.add(e["name"])
    for f in factions: names.add(f["name"])
    rels = [{"source":r.source,"target":r.target,"type":r.type} for r in s.relationships if r.source in names or r.target in names]
    return {"query":keyword,"characters":chars,"events":events,"factions":factions,"relations":rels}




def _save_and_import():
    """Helper to reduce inline import duplication in import functions."""
    from app.core.world_engine import get_state, set_state
    from app.core.world_state_store import save_state
    from app.core.world_sync import sync_to_neo4j
    state = get_state().clone()
    state.version += 1
    return state, save_state, sync_to_neo4j, set_state


def import_character(name, faction="", description=""):
    state, save_state, sync_to_neo4j, set_state = _save_and_import()
    state.add_character(name=name, faction=faction, description=description)
    save_state(state); sync_to_neo4j(state); set_state(state)
    return {"name": name, "type": "Character", "faction": faction}

def import_event(name, chapter="", description=""):
    state, save_state, sync_to_neo4j, set_state = _save_and_import()
    state.add_event(name=name, chapter=chapter, description=description)
    save_state(state); sync_to_neo4j(state); set_state(state)
    return {"name": name, "type": "Event", "chapter": chapter}

def import_faction(name, leader="", description=""):
    state, save_state, sync_to_neo4j, set_state = _save_and_import()
    state.add_faction(name=name, leader=leader, description=description)
    save_state(state); sync_to_neo4j(state); set_state(state)
    return {"name": name, "type": "Faction", "leader": leader}

def create_belongs_to(character_name, faction_name):
    state, save_state, sync_to_neo4j, set_state = _save_and_import()
    state.add_relation(source=character_name, target=faction_name, type="BELONGS_TO")
    save_state(state); sync_to_neo4j(state); set_state(state)
    return {"source": character_name, "target": faction_name, "type": "BELONGS_TO"}

def create_fights(char1, char2, context=""):
    state, save_state, sync_to_neo4j, set_state = _save_and_import()
    state.add_relation(source=char1, target=char2, type="FIGHTS", context=context)
    save_state(state); sync_to_neo4j(state); set_state(state)
    return {"source": char1, "target": char2, "type": "FIGHTS", "context": context}

def create_appears_in(entity_name, event_name):
    state, save_state, sync_to_neo4j, set_state = _save_and_import()
    state.add_relation(source=entity_name, target=event_name, type="APPEARS_IN")
    save_state(state); sync_to_neo4j(state); set_state(state)
    return {"source": entity_name, "target": event_name, "type": "APPEARS_IN"}
