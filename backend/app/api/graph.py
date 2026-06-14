"""
Graph API endpoints -- Neo4j knowledge graph queries.

Endpoints:
  GET  /graph/characters    -- list / search character nodes
  GET  /graph/events        -- list / search event nodes
  GET  /graph/relations     -- get all relationships of an entity
  POST /graph/query         -- GraphRAG hybrid retrieval (upgraded)
  POST /graph/refresh       -- Refresh embedding cache
"""
from fastapi import APIRouter, Query

from app.core.graph_service import (
    import_character,
    import_event,
    import_faction,
    list_nodes,
    search_nodes,
    create_belongs_to,
    create_fights,
    create_appears_in,
    get_entity_relations,
    get_faction_structure,
    get_event_chain,
    graphrag_query as simple_graphrag,
)
from app.core.graphrag import hybrid_retrieve, refresh_embeddings
from app.core.models import (
    NODE_LABEL_CHARACTER,
    NODE_LABEL_EVENT,
    NODE_LABEL_FACTION,
    NODE_LABEL_LOCATION,
    NODE_LABEL_LORE,
    NODE_LABEL_TIMELINE,
)
from app.core.graphrag_v2 import retrieve as graphrag_v2_retrieve

router = APIRouter(prefix="/graph", tags=["graph"])


# -- Characters --


@router.get("/characters")
def list_characters(q: str = Query("", description="Search keyword")):
    """List or search Character nodes."""
    if q:
        return search_nodes(NODE_LABEL_CHARACTER, q)
    return list_nodes(NODE_LABEL_CHARACTER)


@router.post("/characters")
def add_character(
    name: str, faction: str = "", description: str = ""
):
    return import_character(name, faction, description)


# -- Events --


@router.get("/events")
def list_events(q: str = Query("", description="Search keyword")):
    """List or search Event nodes."""
    if q:
        return search_nodes(NODE_LABEL_EVENT, q)
    return list_nodes(NODE_LABEL_EVENT)


@router.post("/events")
def add_event(name: str, chapter: str = "", description: str = ""):
    return import_event(name, chapter, description)


# -- Relations --


@router.get("/relations")
def relations(
    entity: str = Query(..., description="Entity name"),
):
    """Get all relationships for a named entity."""
    return get_entity_relations(entity)


@router.post("/relations/belongs-to")
def add_belongs_to(character_name: str, faction_name: str):
    return create_belongs_to(character_name, faction_name)


@router.post("/relations/fights")
def add_fights(char1: str, char2: str, context: str = ""):
    return create_fights(char1, char2, context)


@router.post("/relations/appears-in")
def add_appears_in(entity_name: str, event_name: str):
    return create_appears_in(entity_name, event_name)


# -- Faction structure --


@router.get("/factions")
def list_factions(q: str = Query("", description="Search keyword")):
    """List or search Faction nodes."""
    if q:
        return search_nodes(NODE_LABEL_FACTION, q)
    return list_nodes(NODE_LABEL_FACTION)


@router.get("/factions/{faction_name}")
def faction_structure(faction_name: str):
    """Get full faction structure: members, events, rivals."""
    return get_faction_structure(faction_name)


# -- Event chain --


@router.get("/events/chain")
def event_chain(
    q: str = Query("", description="Filter by keyword"),
    all: bool = Query(False, alias="all", description="Return all events"),
):
    """Get event timeline with participants and factions."""
    if all:
        return get_event_chain(all_events=True)
    return get_event_chain(event_name=q)


# -- Locations --


@router.get("/locations")
def list_locations(q: str = Query("", description="Search keyword")):
    """List or search Location nodes."""
    if q:
        return search_nodes(NODE_LABEL_LOCATION, q)
    return list_nodes(NODE_LABEL_LOCATION)


# -- Lore --


@router.get("/lore")
def list_lore(q: str = Query("", description="Search keyword")):
    """List or search Lore nodes."""
    if q:
        return search_nodes(NODE_LABEL_LORE, q)
    return list_nodes(NODE_LABEL_LORE)


# -- Timeline --


@router.get("/timeline")
def list_timeline(q: str = Query("", description="Search keyword")):
    """List timeline entries."""
    return list_nodes(NODE_LABEL_TIMELINE)


# -- GraphRAG (upgraded hybrid retrieval) --


@router.post("/query")
def query_graph(
    q: str = Query(..., description="Search query"),
    mode: str = Query("hybrid", description="Retrieval mode: hybrid, simple, structured, vector"),
):
    """
    GraphRAG retrieval with hybrid mode support.

    Modes:
      - hybrid (default): vector + structured + memory + LLM
      - simple: basic keyword search (legacy)
      - structured: WorldState structured context only
      - vector: vector similarity search only
    """
    if mode == "simple":
        return simple_graphrag(q)
    if mode == "structured":
        from app.core.graphrag import hybrid_retrieve
        result = hybrid_retrieve(q)
        return {"query": q, "structured": result["structured"]}
    if mode == "vector":
        from app.core.graphrag import hybrid_retrieve
        result = hybrid_retrieve(q)
        return {"query": q, "vector": result["vector"]}
    return hybrid_retrieve(q)


@router.post("/query/v2")
def query_graph_v2(
    q: str = Query(..., description="Search query"),
    top_k: int = Query(5, description="Results per layer", ge=1, le=20),
):
    """Upgraded GraphRAG v2: multi-layer retrieval + multi-factor ranking.

    Retrieves 4 layers (Character, Event, Timeline, Lore) and ranks by
    graph_distance, chapter_relevance, and semantic_similarity.
    Returns structured ScoredResult[] with per-factor scores.
    """
    result = graphrag_v2_retrieve(q, top_k_per_layer=top_k)
    return {
        "query": result.query,
        "results": [
            {
                "entity_type": r.entity_type,
                "name": r.name,
                "score": round(r.score, 4),
                "graph_distance": round(r.graph_distance, 4),
                "chapter_relevance": round(r.chapter_relevance, 4),
                "semantic_similarity": round(r.semantic_similarity, 4),
                "metadata": r.metadata,
            }
            for r in result.results
        ],
        "summary": result.summary,
        "answer": result.answer,
        "cached": result.cached,
    }


@router.get("/query/entity")
def query_entity(entity: str = Query(..., description="Entity name to look up")):
    """Get ALL 5 dimensions for a specific entity.

    Returns: character info, related events, related factions,
             chapter source, timeline position.

    Answers '陆隐为什么进入星空战院'-style comprehensive queries.
    """
    from app.core.graphrag_v2 import retrieve_for_entity
    return retrieve_for_entity(entity)


@router.post("/refresh")
def refresh_embeddings_endpoint():
    """Rebuild all embeddings from current world state."""
    from app.core.graphrag_v2 import refresh_embeddings as v2_refresh
    return v2_refresh()
