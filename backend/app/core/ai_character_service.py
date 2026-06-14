"""AI Character Service - uses canonical WorldState and Long-Term Memory."""
import os
from sqlalchemy.orm import Session
import httpx
from app.core.world_engine import get_state
from app.core.models import CharacterMemory, CharacterLongTermMemory
from app.core.memory_service import (
    save_short_term,
    get_short_term,
    save_long_term,
    format_memories_for_prompt,
    score_memory,
    retrieve_memories_for_chat,
    get_memory_stats,
    consolidate_memories,
)

from app.core.character_brain import build_prompt

LLM_KEY = os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
LLM_URL = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")

def llm(prompt):
    headers = {"Authorization": f"Bearer {LLM_KEY}", "Content-Type": "application/json"}
    payload = {"model": LLM_MODEL, "messages": [{"role":"user","content":prompt}], "temperature":0.8, "max_tokens":512}
    with httpx.Client(timeout=30) as client:
        resp = client.post(f"{LLM_URL}/chat/completions", headers=headers, json=payload)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

def load_memories(name, db, limit=10):
    return db.query(CharacterMemory).filter(CharacterMemory.character_name == name).order_by(CharacterMemory.created_at.desc()).limit(limit).all()

def save_memory(name, role, content, db):
    db.add(CharacterMemory(character_name=name, role=role, content=content))
    db.flush()

def chat_character(name, message, db):
    # Use CharacterBrain 5-layer prompt builder
    prompt = build_prompt(name, message, db)

    try:
        reply = llm(prompt)
    except Exception as e:
        return {"error": f"LLM call failed: {str(e)}"}

    # Save to short-term memory
    save_short_term(name, "user", message, db)
    save_short_term(name, "assistant", reply, db)

    # Score and save important messages to long-term memory
    for role, content in [("user", message), ("assistant", reply)]:
        score = score_memory(content, context_hint=f"Character: {name}")
        importance = score.get("importance", 5)
        if importance >= 5:
            save_long_term(
                character_name=name,
                content=content[:500],
                importance=importance,
                emotional_weight=score.get("emotional_weight", 0),
                memory_type=score.get("memory_type", "conversation"),
                tags=score.get("tags", []),
                source="chat",
                db=db,
            )

    return {"character": name, "reply": reply}
