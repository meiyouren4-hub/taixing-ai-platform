"""Hybrid GraphRAG retrieval pipeline.

Query flow:
  user question →
  retrieve graph nodes (Neo4j structured) →
  retrieve related events →
  retrieve memory →
  vector similarity search →
  merge context →
  check cache →
  LLM response →
  cache result
"""
import os
import json
from typing import Optional
import httpx

from app.core.world_engine import get_state
from app.core.embeddings import (
    get_embedding,
    compute_character_embeddings,
    compute_event_embeddings,
    search_similar,
)
from app.core.cache import get_cached, set_cached
from app.core.models import CharacterMemory
from app.core.db import SessionLocal

LLM_KEY = os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
LLM_URL = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")

# Embedding cache per state version
_char_emb_cache: dict[int, dict[str, list[float]]] = {}
_evt_emb_cache: dict[int, dict[str, list[float]]] = {}


def _get_char_embeddings(state):
    v = state.version
    if v not in _char_emb_cache:
        _char_emb_cache[v] = compute_character_embeddings(state)
    return _char_emb_cache[v]


def _get_evt_embeddings(state):
    v = state.version
    if v not in _evt_emb_cache:
        _evt_emb_cache[v] = compute_event_embeddings(state)
    return _evt_emb_cache[v]


def _llm_call(prompt: str) -> str:
    headers = {"Authorization": f"Bearer {LLM_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
        "max_tokens": 1024,
    }
    with httpx.Client(timeout=60) as client:
        resp = client.post(f"{LLM_URL}/chat/completions", headers=headers, json=payload)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


def _get_structured_context(state, query: str) -> str:
    q = query.lower()
    lines = []

    # Characters matching query
    chars = [c for c in state.characters.values() if q in c.name.lower() or q in c.description.lower()]
    if chars:
        lines.append("=== Characters ===")
        for c in chars:
            f_info = f" [Faction: {c.faction}]" if c.faction else ""
            lines.append(f"- {c.name}{f_info}: {c.description or 'No description'}")

    # Events matching query
    evts = [e for e in state.events if q in e.name.lower() or q in e.description.lower()]
    if evts:
        lines.append("\n=== Events ===")
        for e in evts:
            lines.append(f"- {e.name} (Ch. {e.chapter}): {e.description or 'No description'}")

    # Related relationships
    names = set()
    for c in chars: names.add(c.name)
    for e in evts: names.add(e.name)
    rels = [r for r in state.relationships if r.source in names or r.target in names]
    if rels:
        lines.append("\n=== Relationships ===")
        for r in rels:
            lines.append(f"- {r.source} --[{r.type}]--> {r.target}")

    # Timeline context
    if state.timeline:
        lines.append("\n=== Recent Timeline ===")
        for t in state.timeline[-3:]:
            ev_str = ", ".join(t.event_names[:3])
            lines.append(f"  Tick {t.tick}: {ev_str}")

    return "\n".join(lines) if lines else "No relevant structured context found."


def _get_memory_context(query: str, limit: int = 5) -> str:
    """Retrieve relevant memories from CharacterMemory table."""
    db = SessionLocal()
    try:
        mems = (
            db.query(CharacterMemory)
            .order_by(CharacterMemory.created_at.desc())
            .limit(limit * 3)
            .all()
        )
        if not mems:
            return ""

        # Filter by relevance to query
        q = query.lower()
        relevant = []
        for m in mems:
            if q in m.content.lower() or q in m.character_name.lower():
                relevant.append(m)
                if len(relevant) >= limit:
                    break
        if not relevant:
            relevant = mems[:limit]

        lines = ["=== Recent Memories ==="]
        for m in reversed(relevant):
            lines.append(f"[{m.character_name}] ({m.role}): {m.content[:200]}")
        return "\n".join(lines)
    finally:
        db.close()


def _get_vector_context(state, query: str, top_k: int = 3) -> str:
    """Vector similarity search results."""
    lines = []

    char_embs = _get_char_embeddings(state)
    if char_embs:
        similar_chars = search_similar(query, char_embs, top_k=top_k)
        if similar_chars:
            lines.append("=== Similar Characters (vector) ===")
            for name, score in similar_chars:
                c = state.get_character(name)
                if c:
                    lines.append(f"- {name} (score: {score:.3f}): {c.description or 'No description'}")

    evt_embs = _get_evt_embeddings(state)
    if evt_embs:
        similar_evts = search_similar(query, evt_embs, top_k=top_k)
        if similar_evts:
            lines.append("\n=== Similar Events (vector) ===")
            for name, score in similar_evts:
                lines.append(f"- {name} (score: {score:.3f})")

    return "\n".join(lines) if lines else ""


def hybrid_retrieve(query: str) -> dict:
    """Main hybrid retrieval entry point.

    Returns:
        dict with keys: query, context (merged LLM context), structured, vector, memory, answer
    """
    state = get_state()

    # 1. Structured graph context
    struct_ctx = _get_structured_context(state, query)

    # 2. Vector similarity context
    vec_ctx = _get_vector_context(state, query)

    # 3. Memory context
    mem_ctx = _get_memory_context(query)

    # 4. Build merged context
    context_parts = []
    if struct_ctx:
        context_parts.append(struct_ctx)
    if vec_ctx:
        context_parts.append(vec_ctx)
    if mem_ctx:
        context_parts.append(mem_ctx)
    merged_context = "\n\n".join(context_parts)

    # 5. Check cache
    cached = get_cached(query, merged_context)
    if cached is not None:
        return {
            "query": query,
            "context": merged_context,
            "structured": struct_ctx,
            "vector": vec_ctx,
            "memory": mem_ctx,
            "answer": cached,
            "cached": True,
        }

    # 6. Build full prompt
    prompt = f"""You are a knowledge graph assistant for a novel world.

Use the following context to answer the user's question.
Be specific and reference characters, events, factions, and relationships when relevant.

Context:
{merged_context or "No specific context available. Use your general knowledge."}

Question:
{query}

Answer concisely and informatively:"""

    # 7. LLM call
    try:
        answer = _llm_call(prompt)
        set_cached(query, merged_context, answer)
    except Exception as e:
        answer = f"[LLM call failed: {str(e)}]"

    return {
        "query": query,
        "context": merged_context,
        "structured": struct_ctx,
        "vector": vec_ctx,
        "memory": mem_ctx,
        "answer": answer,
        "cached": False,
    }


def clear_embedding_cache():
    _char_emb_cache.clear()
    _evt_emb_cache.clear()


def refresh_embeddings():
    """Rebuild all embeddings for the current world state."""
    state = get_state()
    char_embs = compute_character_embeddings(state)
    evt_embs = compute_event_embeddings(state)
    _char_emb_cache[state.version] = char_embs
    _evt_emb_cache[state.version] = evt_embs
    return {"characters": len(char_embs), "events": len(evt_embs)}
