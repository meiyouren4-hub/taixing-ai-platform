"""GraphRAG hybrid retrieval — structured + vector + memory + LLM."""
import os, json, hashlib
from typing import Optional

LLM_KEY = os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
LLM_URL = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")

def _llm_call(prompt: str) -> str:
    if not LLM_KEY:
        return "[LLM not configured — returning structured context only]"
    import httpx
    headers = {"Authorization": f"Bearer {LLM_KEY}", "Content-Type": "application/json"}
    payload = {"model": LLM_MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0.3, "max_tokens": 512}
    resp = httpx.post(f"{LLM_URL}/chat/completions", headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]

def _get_structured_context(q: str) -> dict:
    from app.core.graph_service import graphrag_query
    return graphrag_query(q)

def _get_vector_context(q: str) -> list[dict]:
    from graphrag.embeddings import get_embedding
    from app.core.world_engine import get_state
    query_vec = get_embedding(q)
    state = get_state()
    results = []
    for c in state.characters.values():
        cv = get_embedding(c.name + ": " + (c.description or ""))
        sim = sum(a * b for a, b in zip(query_vec[:32], cv[:32]))
        results.append({"name": c.name, "type": "Character", "similarity": sim, "faction": c.faction})
    for e in state.events:
        ev = get_embedding(e.name + ": " + (e.description or ""))
        sim = sum(a * b for a, b in zip(query_vec[:32], ev[:32]))
        results.append({"name": e.name, "type": "Event", "similarity": sim, "chapter": e.chapter})
    results.sort(key=lambda x: -x["similarity"])
    return results[:5]

def hybrid_retrieve(q: str) -> dict:
    structured = _get_structured_context(q)
    vector = _get_vector_context(q)
    context_parts = []
    if structured.get("characters"):
        context_parts.append("Characters: " + ", ".join(c["name"] for c in structured["characters"]))
    if structured.get("events"):
        context_parts.append("Events: " + ", ".join(e["name"] for e in structured["events"]))
    if structured.get("factions"):
        context_parts.append("Factions: " + ", ".join(f["name"] for f in structured["factions"]))
    if vector:
        context_parts.append("Related: " + ", ".join(v["name"] for v in vector[:3]))
    context = "\n".join(context_parts) if context_parts else "No context found."
    prompt = f"""Answer based on this context:
{context}

Question: {q}

Answer concisely based on the context provided."""
    answer = _llm_call(prompt)
    return {"query": q, "structured": structured, "vector": vector, "answer": answer}
