"""Upgraded GraphRAG: multi-layer retrieval + multi-factor ranking.

Retrieval layers:
  1. Character retriever
  2. Event retriever
  3. Timeline retriever
  4. Lore retriever

Ranking factors:
  - graph_distance (hops from query match)
  - chapter_relevance (overlap with query chapter)
  - semantic_similarity (cosine on embeddings)

Output: structured ScoredResult[] with per-factor scores.
"""
import os
import re
import logging
from dataclasses import dataclass, field
from typing import Optional

from app.core.world_engine import get_state
from app.core.world_state import WorldState, CharacterData, EventData, RelationshipData, TimelineEntry
from app.core.embeddings import (
    get_embedding,
    compute_character_embeddings,
    compute_event_embeddings,
    compute_lore_embeddings,
    compute_timeline_embeddings,
    search_similar,
    cosine_similarity,
)
from app.core.cache import get_cached, set_cached

logger = logging.getLogger(__name__)


# -- Scoring constants --
W_GRAPH = 0.35
W_CHAPTER = 0.25
W_SEMANTIC = 0.40


@dataclass
class ScoredResult:
    """A single retrieval result with per-factor scores."""
    entity_type: str          # "character", "event", "timeline", "lore"
    name: str
    score: float              # weighted combined score (0-1)
    graph_distance: float     # 0 = direct match, lower is better
    chapter_relevance: float  # 0-1
    semantic_similarity: float  # 0-1
    metadata: dict = field(default_factory=dict)


@dataclass
class RetrievalResponse:
    """Structured output from the retrieval pipeline."""
    query: str
    results: list[ScoredResult] = field(default_factory=list)
    summary: str = ""         # human-readable summary of top results
    answer: str = ""          # LLM-generated answer (if LLM key configured)
    cached: bool = False


# -- Embedding caches --
_char_emb_cache: dict[int, dict[str, list[float]]] = {}
_evt_emb_cache: dict[int, dict[str, list[float]]] = {}
_lore_emb_cache: dict[int, dict[str, list[float]]] = {}
_tl_emb_cache: dict[int, dict[str, list[float]]] = {}


def _get_cached_embs(state, cache, compute_fn, key_prefix: str):
    v = state.version
    if v not in cache:
        cache[v] = compute_fn(state)
    return cache[v]


def _get_char_embs(state):
    return _get_cached_embs(state, _char_emb_cache, compute_character_embeddings, "char")

def _get_evt_embs(state):
    return _get_cached_embs(state, _evt_emb_cache, compute_event_embeddings, "evt")

def _get_lore_embs(state):
    return _get_cached_embs(state, _lore_emb_cache, compute_lore_embeddings, "lore")

def _get_tl_embs(state):
    return _get_cached_embs(state, _tl_emb_cache, compute_timeline_embeddings, "tl")


# ============================================================
# Ranking helpers
# ============================================================

def _compute_graph_distance(state: WorldState, query: str, name: str) -> float:
    """Compute graph distance: 0 = name/alias matches query, 1 = neighbor, 2+ = further.

    Returns normalized score (0-1, higher is closer).
    """
    q = query.lower()
    n = name.lower()
    # Direct match
    if q in n or n in q:
        return 1.0
    # Check relationships
    rels = state.get_relations_for(name)
    for r in rels:
        if q in r.source.lower() or q in r.target.lower() or q in r.context.lower():
            return 0.7
        # Check neighbor's neighbors
        neighbor = r.source if r.target == name else r.target
        nrels = state.get_relations_for(neighbor)
        for nr in nrels:
            if q in nr.source.lower() or q in nr.target.lower():
                return 0.4
    return 0.1


def _compute_chapter_relevance(query: str, entity_chapter: str, entity_participants: list[str] | None = None) -> float:
    """Compute chapter relevance from query.

    Extracts chapter numbers from query, compares with entity chapter.
    Also checks if query mentions any participant names (for events).
    """
    if not entity_chapter:
        return 0.0
    q = query.lower()
    # Extract numbers from query
    nums = re.findall(r"chapter\s*(\d+)|ch\.?\s*(\d+)|#(\d+)", q)
    flat = [int(x) for t in nums for x in t if x]
    for num in flat:
        try:
            ec = int(entity_chapter)
            if ec == num:
                return 1.0
            if abs(ec - num) <= 2:
                return 0.6
        except ValueError:
            continue
    return 0.0


def _compute_semantic_similarity(query: str, embeddings: dict[str, list[float]]) -> tuple[str, float] | None:
    """Find the best-matching entity by cosine similarity."""
    results = search_similar(query, embeddings, top_k=1)
    return results[0] if results else None


# ============================================================
# Layer retrievers
# ============================================================

def retrieve_characters(state: WorldState, query: str, top_k: int = 5) -> list[ScoredResult]:
    """Layer 1: Character retrieval with enriched metadata (aliases, chapters, related events)."""
    q = query.lower()
    results: list[ScoredResult] = []
    embs = _get_char_embs(state)

    for name, c in state.characters.items():
        keyword_match = q in name.lower() or q in c.description.lower() or q in c.faction.lower()
        if not keyword_match:
            continue

        gd = _compute_graph_distance(state, query, name)
        cr = _compute_chapter_relevance(query, "")
        ss = cosine_similarity(get_embedding(query), embs.get(name, [0.0]*1536)) if name in embs else 0.0
        score = W_GRAPH * gd + W_CHAPTER * cr + W_SEMANTIC * ss

        # Enrich with related events, chapters, aliases
        _rel_evts = [{"name": e.name, "chapter": e.chapter} for e in state.events if name in e.participants]
        _chs = sorted(set(_e["chapter"] for _e in _rel_evts if _e["chapter"]))

        results.append(ScoredResult(
            entity_type="character", name=name, score=score,
            graph_distance=gd, chapter_relevance=cr, semantic_similarity=ss,
            metadata={
                "faction": c.faction, "description": c.description or "",
                "power_level": c.power_level, "morale": c.morale, "status": c.status,
                "aliases": [],
                "source_chapter_start": _chs[0] if _chs else "",
                "source_chapter_end": _chs[-1] if _chs else "",
                "related_events": _rel_evts[:5],
                "related_events_count": len(_rel_evts),
            },
        ))

    results.sort(key=lambda r: r.score, reverse=True)
    return results[:top_k]


def retrieve_events(state: WorldState, query: str, top_k: int = 5) -> list[ScoredResult]:
    """Layer 2: Event retrieval with chapter relevance and faction tracking."""
    q = query.lower()
    results: list[ScoredResult] = []
    embs = _get_evt_embs(state)

    for e in state.events:
        keyword_match = q in e.name.lower() or q in e.description.lower() or any(q in p.lower() for p in e.participants)
        if not keyword_match:
            continue

        gd = _compute_graph_distance(state, query, e.name)
        cr = _compute_chapter_relevance(query, e.chapter, e.participants)
        ss = cosine_similarity(get_embedding(query), embs.get(e.name, [0.0]*1536)) if e.name in embs else 0.0
        score = W_GRAPH * gd + W_CHAPTER * cr + W_SEMANTIC * ss

        # Track involved factions via participant characters
        _involved_factions = set()
        for _p in e.participants:
            _pc = state.get_character(_p)
            if _pc and _pc.faction:
                _involved_factions.add(_pc.faction)

        results.append(ScoredResult(
            entity_type="event", name=e.name, score=score,
            graph_distance=gd, chapter_relevance=cr, semantic_similarity=ss,
            metadata={
                "chapter": e.chapter or "", "description": e.description or "",
                "participants": e.participants,
                "involved_factions": list(_involved_factions),
            },
        ))

    results.sort(key=lambda r: r.score, reverse=True)
    return results[:top_k]


def retrieve_timeline(state: WorldState, query: str, top_k: int = 3) -> list[ScoredResult]:
    """Layer 3: Timeline retrieval."""
    q = query.lower()
    results: list[ScoredResult] = []
    embs = _get_tl_embs(state)

    for te in state.timeline:
        ev_str = ", ".join(te.event_names)
        act_str = ", ".join(te.action_summaries)
        keyword_match = q in ev_str.lower() or q in act_str.lower() or q in str(te.tick)
        if not keyword_match:
            continue

        ss = cosine_similarity(get_embedding(query), embs.get(str(te.tick), [0.0]*1536)) if str(te.tick) in embs else 0.0

        score = 0.5 + 0.5 * ss  # timeline rank is simpler

        results.append(ScoredResult(
            entity_type="timeline",
            name=f"Tick {te.tick}",
            score=score,
            graph_distance=0.5,
            chapter_relevance=0.0,
            semantic_similarity=ss,
            metadata={
                "tick": te.tick,
                "events": te.event_names,
                "actions": te.action_summaries[:3],
            },
        ))

    results.sort(key=lambda r: r.score, reverse=True)
    return results[:top_k]


def retrieve_lore(state: WorldState, query: str, top_k: int = 5) -> list[ScoredResult]:
    """Layer 4: Lore retrieval."""
    q = query.lower()
    results: list[ScoredResult] = []
    embs = _get_lore_embs(state)

    for le in state.lore_entries:
        keyword_match = q in le.name.lower() or q in le.content.lower() or q in le.category.lower()
        if not keyword_match:
            continue

        gd = _compute_graph_distance(state, query, le.name)
        cr = 0.0  # lore has no chapter
        ss = cosine_similarity(get_embedding(query), embs.get(le.name, [0.0]*1536)) if le.name in embs else 0.0

        score = W_GRAPH * gd + W_CHAPTER * cr + W_SEMANTIC * ss

        results.append(ScoredResult(
            entity_type="lore",
            name=le.name,
            score=score,
            graph_distance=gd,
            chapter_relevance=cr,
            semantic_similarity=ss,
            metadata={
                "category": le.category,
                "content_preview": le.content[:200] if le.content else "",
                "tags": le.tags,
            },
        ))

    results.sort(key=lambda r: r.score, reverse=True)
    return results[:top_k]


# ============================================================
# Main entry point
# ============================================================


def retrieve_factions(state: WorldState, query: str, top_k: int = 5) -> list[ScoredResult]:
    """Layer 5: Faction retrieval with members."""
    q = query.lower()
    results: list[ScoredResult] = []
    for name, f in state.factions.items():
        matching = q in name.lower() or q in f.leader.lower() or q in f.description.lower()
        if not matching:
            continue
        members = [cn for cn, c in state.characters.items() if c.faction == name]
        rivals = set()
        for cname in members:
            for r in state.relationships:
                if r.type == 'FIGHTS' and (r.source == cname or r.target == cname):
                    other = r.target if r.source == cname else r.source
                    oc = state.get_character(other)
                    if oc and oc.faction and oc.faction != name:
                        rivals.add(oc.faction)
        rel_events = [e.name for e in state.events if name in e.participants or any(m in e.participants for m in members)]
        gd = _compute_graph_distance(state, query, name)
        results.append(ScoredResult(
            entity_type='faction',
            name=name, score=gd, graph_distance=gd, chapter_relevance=0.0, semantic_similarity=0.0,
            metadata={'leader': f.leader, 'description': f.description or '', 'members': members,
                       'member_count': len(members), 'rivals': list(rivals), 'related_events': rel_events[:5]},
        ))
    results.sort(key=lambda r: r.score, reverse=True)
    return results[:top_k]


def retrieve_for_entity(entity_name: str) -> dict:
    """Get ALL 5 dimensions for a specific entity: character, events, factions, chapter, timeline."""
    state = get_state()
    q = entity_name.lower()
    entity_info = None
    c = state.get_character(entity_name)
    if c:
        rel_factions = []
        if c.faction:
            f = state.get_faction(c.faction)
            if f:
                rel_factions.append({'name': f.name, 'leader': f.leader, 'description': f.description})
        rel_events = [{'name': e.name, 'chapter': e.chapter, 'description': (e.description or '')[:100]}
                      for e in state.events if entity_name in e.participants]
        rel_relations = [{'source': r.source, 'target': r.target, 'type': r.type, 'context': r.context}
                         for r in state.relationships if r.source == entity_name or r.target == entity_name]
        chapters = sorted(set(e['chapter'] for e in rel_events if e['chapter']))
        src_start = chapters[0] if chapters else ''
        src_end = chapters[-1] if chapters else ''
        tl_entries = []
        evt_names = {e['name'] for e in rel_events}
        for te in state.timeline:
            match_evts = [en for en in te.event_names if en in evt_names]
            if match_evts:
                tl_entries.append({'tick': te.tick, 'events': match_evts, 'timestamp': te.timestamp})
        entity_info = {
            'name': c.name, 'type': 'character', 'faction': c.faction, 'description': c.description,
            'power_level': c.power_level, 'morale': c.morale, 'status': c.status,
            'aliases': [], 'source_chapter_start': src_start, 'source_chapter_end': src_end,
            'related_factions': rel_factions, 'related_events': rel_events,
            'related_relations': rel_relations, 'timeline': tl_entries,
        }
    summary_parts = []
    if entity_info:
        summary_parts.append('[角色] ' + entity_info['name'] + ' (势力: ' + (entity_info['faction'] or '无') + ', 战力: ' + str(entity_info['power_level']) + ')')
        if entity_info['source_chapter_start']:
            summary_parts.append('[章节来源] 第' + entity_info['source_chapter_start'] + '章 - 第' + (entity_info['source_chapter_end'] or entity_info['source_chapter_start']) + '章')
        for rf in entity_info.get('related_factions', []):
            summary_parts.append('[势力] ' + rf['name'] + ' (首领: ' + rf['leader'] + ') - ' + rf.get('description', ''))
        if entity_info.get('related_events'):
            summary_parts.append('[事件] (' + str(len(entity_info['related_events'])) + ' 个)')
            for e in entity_info['related_events'][:5]:
                summary_parts.append('   . ' + e['name'] + ' (第' + e['chapter'] + '章)' if e['chapter'] else '   . ' + e['name'])
        if entity_info.get('timeline'):
            summary_parts.append('[时间线] ' + str(len(entity_info['timeline'])) + ' 次出现')
            for tl in entity_info['timeline'][:3]:
                summary_parts.append('   . Tick ' + str(tl['tick']) + ': ' + ', '.join(tl['events']))
    return {
        'query': entity_name, 'entity': entity_info,
        'summary': chr(10).join(summary_parts) if summary_parts else '未找到相关信息。',
    }

def retrieve(query: str, top_k_per_layer: int = 5) -> RetrievalResponse:
    """Run multi-layer retrieval with ranking and return structured context."""
    state = get_state()

    # Run all 4 retrievers
    char_results = retrieve_characters(state, query, top_k=top_k_per_layer)
    event_results = retrieve_events(state, query, top_k=top_k_per_layer)
    tl_results = retrieve_timeline(state, query, top_k=min(top_k_per_layer, 3))
    lore_results = retrieve_lore(state, query, top_k=top_k_per_layer)

    # Merge all results
    all_results = char_results + event_results + tl_results + lore_results
    all_results.sort(key=lambda r: r.score, reverse=True)

    # Build summary text
    summary_parts = []
    if char_results:
        summary_parts.append("Characters:")
        for r in char_results[:3]:
            f = r.metadata.get("faction", "")
            summary_parts.append(f"  - {r.name} (score: {r.score:.3f})" + (f" [{f}]" if f else ""))
    if event_results:
        summary_parts.append("Events:")
        for r in event_results[:3]:
            ch = r.metadata.get("chapter", "")
            summary_parts.append(f"  - {r.name}" + (f" (Ch. {ch})" if ch else "") + f" (score: {r.score:.3f})")
    if lore_results:
        summary_parts.append("Lore:")
        for r in lore_results[:2]:
            summary_parts.append(f"  - {r.name} [{r.metadata.get('category','')}] (score: {r.score:.3f})")
    if tl_results:
        summary_parts.append("Timeline:")
        for r in tl_results[:2]:
            summary_parts.append(f"  - {r.name}: {', '.join(r.metadata['events'][:2])}")
    summary = "\n".join(summary_parts) if summary_parts else "No relevant results found."

    # Check cache (using summary as context key)
    cached_answer = get_cached(query, summary)
    if cached_answer is not None:
        return RetrievalResponse(
            query=query, results=all_results,
            summary=summary, answer=cached_answer, cached=True,
        )

    # LLM call
    llm_key = os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
    answer = ""
    if llm_key:
        try:
            prompt = _build_prompt(query, all_results, summary)
            answer = _llm_call(prompt)
            set_cached(query, summary, answer)
        except Exception as e:
            logger.warning("LLM call failed: %s", e)
            answer = ""
    else:
        logger.info("No LLM key configured; returning structured results only")

    return RetrievalResponse(
        query=query, results=all_results,
        summary=summary, answer=answer, cached=False,
    )


def _build_prompt(query: str, results: list[ScoredResult], summary: str) -> str:
    """Build LLM prompt from structured results."""
    lines = [
        "You are a world knowledge assistant. Answer based on the structured context below.",
        "",
        "=== Ranked Results ===",
    ]
    for r in results[:10]:
        meta_str = "; ".join(f"{k}: {v}" for k, v in r.metadata.items() if v)
        lines.append(
            f"[{r.entity_type}] {r.name} (score: {r.score:.3f}, "
            f"graph: {r.graph_distance:.2f}, chapter: {r.chapter_relevance:.2f}, "
            f"semantic: {r.semantic_similarity:.2f})"
        )
        if meta_str:
            lines.append(f"  {meta_str}")

    lines.extend(["", "=== Summary ===", summary, "", f"Question: {query}", "", "Answer:"])
    return "\n".join(lines)


def _llm_call(prompt: str) -> str:
    import httpx
    llm_key = os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
    llm_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
    llm_model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    headers = {"Authorization": f"Bearer {llm_key}", "Content-Type": "application/json"}
    payload = {
        "model": llm_model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7, "max_tokens": 1024,
    }
    with httpx.Client(timeout=60) as client:
        resp = client.post(f"{llm_url}/chat/completions", headers=headers, json=payload)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


def refresh_embeddings():
    """Rebuild all embeddings for the current world state."""
    state = get_state()
    _char_emb_cache[state.version] = compute_character_embeddings(state)
    _evt_emb_cache[state.version] = compute_event_embeddings(state)
    _lore_emb_cache[state.version] = compute_lore_embeddings(state)
    _tl_emb_cache[state.version] = compute_timeline_embeddings(state)
    return {
        "characters": len(_char_emb_cache[state.version]),
        "events": len(_evt_emb_cache[state.version]),
        "lore": len(_lore_emb_cache[state.version]),
        "timeline": len(_tl_emb_cache[state.version]),
    }


def clear_embedding_cache():
    _char_emb_cache.clear()
    _evt_emb_cache.clear()
    _lore_emb_cache.clear()
    _tl_emb_cache.clear()
