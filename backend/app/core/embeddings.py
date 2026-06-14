"""Embedding generation and vector search."""
import os
import json
import hashlib
import httpx
import numpy as np
from typing import Optional

EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "text-embedding-3-small")
LLM_KEY = os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
LLM_URL = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")

_cache: dict[str, list[float]] = {}


def _embed_key(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def get_embedding(text: str, dimensions: int = 1536) -> list[float]:
    key = _embed_key(text)
    if key in _cache:
        return _cache[key]

    headers = {"Authorization": f"Bearer {LLM_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": EMBEDDING_MODEL,
        "input": text,
        "dimensions": dimensions,
    }
    with httpx.Client(timeout=30) as client:
        resp = client.post(f"{LLM_URL}/embeddings", headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()["data"][0]["embedding"]
    _cache[key] = data
    return data


def cosine_similarity(a: list[float], b: list[float]) -> float:
    arr_a = np.array(a, dtype=np.float64)
    arr_b = np.array(b, dtype=np.float64)
    norm_a = np.linalg.norm(arr_a)
    norm_b = np.linalg.norm(arr_b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(arr_a, arr_b) / (norm_a * norm_b))


def compute_character_embeddings(state) -> dict[str, list[float]]:
    result = {}
    for name, c in state.characters.items():
        text = f"Character: {name}. Faction: {c.faction}. Description: {c.description}. Power: {c.power_level}. Morale: {c.morale}. Status: {c.status}."
        result[name] = get_embedding(text)
    return result


def compute_event_embeddings(state) -> dict[str, list[float]]:
    result = {}
    for e in state.events:
        text = f"Event: {e.name}. Chapter: {e.chapter}. Description: {e.description}. Participants: {', '.join(e.participants)}."
        result[e.name] = get_embedding(text)
    return result


def compute_lore_embeddings(state) -> dict[str, list[float]]:
    """Compute embeddings for lore entries."""
    result = {}
    for le in state.lore_entries:
        text = f"Lore: {le.name}. Category: {le.category}. Content: {le.content}. Tags: {', '.join(le.tags)}."
        result[le.name] = get_embedding(text)
    return result


def compute_timeline_embeddings(state) -> dict[str, list[float]]:
    """Compute embeddings for timeline entries."""
    result = {}
    for te in state.timeline:
        text = f"Timeline Tick {te.tick}. Events: {', '.join(te.event_names)}. Actions: {', '.join(te.action_summaries)}."
        result[str(te.tick)] = get_embedding(text)
    return result


def search_similar(query: str, embeddings: dict[str, list[float]], top_k: int = 5) -> list[tuple[str, float]]:
    if not embeddings:
        return []
    q_emb = get_embedding(query)
    scores = [(key, cosine_similarity(q_emb, emb)) for key, emb in embeddings.items()]
    scores.sort(key=lambda x: x[1], reverse=True)
    return scores[:top_k]
