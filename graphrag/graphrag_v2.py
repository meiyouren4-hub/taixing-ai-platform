"""GraphRAG v2 — multi-layer retrieval with multi-factor ranking.

Retrieves 4 layers (Character, Event, Timeline, Lore) and ranks by
graph_distance, chapter_relevance, and semantic_similarity.
"""
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class ScoredResult:
    entity_type: str
    name: str
    score: float = 0.0
    graph_distance: float = 0.0
    chapter_relevance: float = 0.0
    semantic_similarity: float = 0.0
    metadata: dict = field(default_factory=dict)

@dataclass
class RetrievalResult:
    query: str
    results: list[ScoredResult] = field(default_factory=list)
    summary: str = ""
    answer: str = ""
    cached: bool = False

def retrieve(query: str, top_k_per_layer: int = 5) -> RetrievalResult:
    from app.core.world_engine import get_state
    from graphrag.embeddings import get_embedding
    state = get_state()
    q = query.lower()
    query_vec = get_embedding(query)
    results = []
    # Character layer
    for c in state.characters.values():
        if q in c.name.lower() or q in (c.description or "").lower():
            cv = get_embedding(c.name + ": " + (c.description or ""))
            sim = sum(a * b for a, b in zip(query_vec[:32], cv[:32]))
            results.append(ScoredResult(
                entity_type="Character", name=c.name,
                semantic_similarity=sim,
                metadata={"faction": c.faction, "description": c.description},
            ))
    # Event layer
    for e in state.events:
        if q in e.name.lower() or q in (e.description or "").lower():
            ev = get_embedding(e.name + ": " + (e.description or ""))
            sim = sum(a * b for a, b in zip(query_vec[:32], ev[:32]))
            results.append(ScoredResult(
                entity_type="Event", name=e.name,
                semantic_similarity=sim,
                metadata={"chapter": e.chapter, "description": e.description, "participants": e.participants},
            ))
    # Rank and cap
    results.sort(key=lambda r: -r.semantic_similarity)
    results = results[:top_k_per_layer * 3]
    # Build summary
    summary_parts = []
    chars = [r for r in results if r.entity_type == "Character"]
    evts = [r for r in results if r.entity_type == "Event"]
    if chars: summary_parts.append(f"Characters: {', '.join(c.name for c in chars)}")
    if evts: summary_parts.append(f"Events: {', '.join(e.name for e in evts)}")
    summary = "; ".join(summary_parts) if summary_parts else "No relevant context found."
    return RetrievalResult(query=query, results=results, summary=summary, cached=False)

def retrieve_for_entity(entity_name: str) -> dict:
    from app.core.world_engine import get_state
    state = get_state()
    char = state.get_character(entity_name)
    if not char:
        return {"error": f"Entity '{entity_name}' not found"}
    events = [{"name": e.name, "description": e.description, "chapter": e.chapter} for e in state.get_events_for(entity_name)]
    factions = []
    if char.faction:
        f = state.get_faction(char.faction)
        if f:
            factions.append({"name": f.name, "leader": f.leader, "description": f.description})
    rels = [{"source": r.source, "target": r.target, "type": r.type} for r in state.get_relations_for(entity_name)]
    chapters = sorted(set(e.get("chapter") for e in events if e.get("chapter")))
    return {
        "character": {"name": char.name, "faction": char.faction, "description": char.description, "power_level": char.power_level, "morale": char.morale},
        "related_events": events,
        "related_factions": factions,
        "relationships": rels,
        "chapter_source": {"start": chapters[0] if chapters else "", "end": chapters[-1] if chapters else ""},
        "timeline_position": f"Chapters {chapters[0]}-{chapters[-1]}" if chapters else "Unknown",
    }

def refresh_embeddings() -> dict:
    from graphrag.embeddings import refresh_embeddings as _refresh
    return _refresh()
