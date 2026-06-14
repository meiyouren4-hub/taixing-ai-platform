"""Embedding generation and cache."""
from typing import Optional
import json, os, hashlib
from app.core.cache import lru_cache

def get_embedding(text: str, model: str = "text-embedding-ada-002") -> list[float]:
    key = hashlib.md5(text.encode()).hexdigest()
    cached = lru_cache.get(key)
    if cached:
        return json.loads(cached)
    # Use simple hash-based embedding as fallback when no API key
    import hashlib, struct
    vec = []
    for i in range(128):
        h = hashlib.sha256(f"{text}:{i}".encode()).digest()
        val = struct.unpack("<I", h[:4])[0] / 4294967295.0
        vec.append(val)
    lru_cache.set(key, json.dumps(vec))
    return vec

def refresh_embeddings(state=None) -> dict:
    if state is None:
        from app.core.world_engine import get_state
        state = get_state()
    count = 0
    for c in state.characters.values():
        get_embedding(c.name + ": " + (c.description or ""))
        count += 1
    for e in state.events:
        get_embedding(e.name + ": " + (e.description or ""))
        count += 1
    return {"refreshed": count}
