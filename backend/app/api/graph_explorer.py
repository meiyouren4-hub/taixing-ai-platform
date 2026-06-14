"""Graph Explorer API — returns network data for visual exploration.

Endpoints:
  GET /graph/explorer/network    — full network (nodes + edges) with optional filters
  GET /graph/explorer/expand/{entity}  — expand a single node with its subgraph
  GET /graph/explorer/timeline   — timeline for explorer view
"""
from fastapi import APIRouter, Query
from app.core.graph_service import (
    list_nodes,
    get_entity_relations,
    get_event_chain,
    search_entities,
)

router = APIRouter(prefix="/graph/explorer", tags=["graph_explorer"])

# Colour scheme for node types
NODE_COLORS = {
    "Character": "#3b82f6",
    "Faction": "#a855f7",
    "Event": "#22c55e",
    "Location": "#f59e0b",
    "Lore": "#ec4899",
    "Timeline": "#64748b",
}

EDGE_COLORS = {
    "BELONGS_TO": "#a855f7",
    "FIGHTS": "#ef4444",
    "APPEARS_IN": "#22c55e",
    "LOCATED_AT": "#f59e0b",
    "MENTIONS": "#64748b",
}


@router.get("/network")
def get_explorer_network(
    type_filter: str = Query("", description="Filter by node type: Character, Faction, Event, Location, Lore"),
    q: str = Query("", description="Search keyword"),
):
    """Return full network as nodes + edges for graph visualization.

    Supports filtering by entity type and keyword search.
    """
    from app.core.world_engine import get_state
    state = get_state()

    nodes = []
    edges = []
    node_ids = set()

    # Determine which types to include
    types = ["Character", "Faction", "Event", "Location", "Lore"]
    if type_filter:
        types = [t for t in types if t.lower() == type_filter.lower()]

    for label in types:
        for node in list_nodes(label):
            nid = node.get("name", "")
            if not nid:
                continue
            # Skip if doesn't match search
            if q and q.lower() not in nid.lower():
                continue
            node_ids.add(nid)
            extra = {}
            if label == "Character":
                extra["faction"] = node.get("faction", "")
                extra["power_level"] = node.get("power_level", 50)
                extra["morale"] = node.get("morale", 50)
            elif label == "Faction":
                extra["leader"] = node.get("leader", "")
            elif label == "Event":
                extra["chapter"] = node.get("chapter", "")
                extra["participants"] = node.get("participants", [])
            elif label == "Location":
                extra["location_type"] = node.get("location_type", "")
            nodes.append({
                "id": nid,
                "label": nid,
                "type": label,
                "color": NODE_COLORS.get(label, "#94a3b8"),
                "radius": 10 if label == "Character" else 8 if label == "Faction" else 7,
                "extra": extra,
            })

    # Build edges from WorldState relationships
    for r in state.relationships:
        if r.source in node_ids and r.target in node_ids:
            edges.append({
                "source": r.source,
                "target": r.target,
                "type": r.type,
                "color": EDGE_COLORS.get(r.type, "#94a3b8"),
                "context": r.context or "",
            })

    return {
        "nodes": nodes,
        "edges": edges,
        "total_nodes": len(nodes),
        "total_edges": len(edges),
    }


@router.get("/expand/{entity_name}")
def expand_entity(
    entity_name: str,
    depth: int = Query(1, description="How many hops to expand", ge=1, le=2),
):
    """Expand a single node, returning its subgraph (connected nodes + edges).

    Supports 1-hop (direct connections) and 2-hop (connections of connections).
    """
    from app.core.world_engine import get_state
    state = get_state()

    # Find the node
    entity_type = None
    for label in ["Character", "Faction", "Event", "Location", "Lore"]:
        for node in list_nodes(label):
            if node.get("name", "") == entity_name:
                entity_type = label
                break
        if entity_type:
            break

    if not entity_type:
        return {"error": f"Entity '{entity_name}' not found", "nodes": [], "edges": []}

    # Get 1-hop connections
    rels = state.relationships
    related_ids = set()

    # Find directly connected entities
    direct_ids = set()
    direct_edges = []
    for r in rels:
        if r.source == entity_name or r.target == entity_name:
            other = r.target if r.source == entity_name else r.source
            direct_ids.add(other)
            direct_edges.append(r)

    related_ids.add(entity_name)
    related_ids.update(direct_ids)

    # 2-hop: find connections of connected entities
    if depth >= 2:
        two_hop_edges = []
        for r in rels:
            if r.source in direct_ids or r.target in direct_ids:
                other = r.target if r.source in direct_ids else r.source
                if other not in related_ids:
                    related_ids.add(other)
                two_hop_edges.append(r)
        all_edges = direct_edges + two_hop_edges
    else:
        all_edges = direct_edges

    # Build nodes
    nodes = []
    for nid in related_ids:
        ntype = None
        for label in ["Character", "Faction", "Event", "Location", "Lore"]:
            for node in list_nodes(label):
                if node.get("name", "") == nid:
                    ntype = label
                    break
            if ntype:
                break
        if not ntype:
            ntype = "Unknown"
        nodes.append({
            "id": nid,
            "label": nid,
            "type": ntype or "Unknown",
            "color": NODE_COLORS.get(ntype or "", "#94a3b8"),
            "is_center": nid == entity_name,
            "radius": 14 if nid == entity_name else 9,
        })

    # Build edges (deduplicate)
    seen_edges = set()
    edges = []
    for r in all_edges:
        if r.source in related_ids and r.target in related_ids:
            key = f"{r.source}-{r.target}-{r.type}"
            if key not in seen_edges:
                seen_edges.add(key)
                edges.append({
                    "source": r.source,
                    "target": r.target,
                    "type": r.type,
                    "color": EDGE_COLORS.get(r.type, "#94a3b8"),
                })

    return {
        "center": entity_name,
        "center_type": entity_type,
        "nodes": nodes,
        "edges": edges,
        "total_nodes": len(nodes),
        "total_edges": len(edges),
    }


@router.get("/timeline")
def get_explorer_timeline(
    q: str = Query("", description="Filter by event name keyword"),
):
    """Get timeline data for the explorer timeline view."""
    from app.core.world_engine import get_state
    state = get_state()

    entries = []
    for te in state.timeline:
        entry = {
            "tick": te.tick,
            "events": [],
        }
        for ename in te.event_names:
            # Find the event details
            ev = next((e for e in state.events if e.name == ename), None)
            if ev:
                if not q or q.lower() in ev.name.lower():
                    entry["events"].append({
                        "name": ev.name,
                        "description": ev.description,
                        "chapter": ev.chapter,
                        "participants": ev.participants,
                    })
        if entry["events"]:
            entries.append(entry)

    # Also add events that aren't in timeline yet
    timeline_event_names = set()
    for te in state.timeline:
        for en in te.event_names:
            timeline_event_names.add(en)

    untimed = []
    for e in state.events:
        if e.name not in timeline_event_names:
            if not q or q.lower() in e.name.lower():
                untimed.append({
                    "name": e.name,
                    "description": e.description,
                    "chapter": e.chapter,
                    "participants": e.participants,
                })

    return {
        "timeline": entries,
        "untimed_events": untimed,
        "total_entries": len(entries),
        "total_untimed": len(untimed),
    }
