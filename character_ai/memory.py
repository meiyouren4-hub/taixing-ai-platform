"""Memory system for AI characters.

Provides short-term memory (recent conversation turns) and
long-term memory (important events scored by importance/emotion).
"""
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

def get_short_term(character_name: str, limit: int = 10, db: Session = None):
    from app.core.models import CharacterMemory
    if db is None:
        from app.core.db import SessionLocal
        db = SessionLocal(); close = True
    else:
        close = False
    try:
        return db.query(CharacterMemory).filter(
            CharacterMemory.character_name == character_name
        ).order_by(CharacterMemory.created_at.desc()).limit(limit).all()
    finally:
        if close: db.close()

def save_short_term(character_name: str, role: str, content: str, db: Session = None):
    from app.core.models import CharacterMemory
    if db is None:
        from app.core.db import SessionLocal
        db = SessionLocal(); close = True
    else:
        close = False
    try:
        db.add(CharacterMemory(character_name=character_name, role=role, content=content))
        db.flush()
        if close: db.commit()
    finally:
        if close: db.close()

def get_long_term(character_name: str, limit: int = 10, db: Session = None):
    from app.core.models import CharacterLongTermMemory
    if db is None:
        from app.core.db import SessionLocal
        db = SessionLocal(); close = True
    else:
        close = False
    try:
        return db.query(CharacterLongTermMemory).filter(
            CharacterLongTermMemory.character_name == character_name
        ).order_by(CharacterLongTermMemory.importance.desc()).limit(limit).all()
    finally:
        if close: db.close()

def save_long_term(character_name: str, content: str, importance: int = 5,
                   emotional_weight: int = 0, memory_type: str = "event",
                   tags: list = None, source: str = "chat", db: Session = None):
    from app.core.models import CharacterLongTermMemory
    if db is None:
        from app.core.db import SessionLocal
        db = SessionLocal(); close = True
    else:
        close = False
    try:
        db.add(CharacterLongTermMemory(
            character_name=character_name, content=content,
            importance=importance, emotional_weight=emotional_weight,
            memory_type=memory_type, tags=tags or [], source=source,
        ))
        db.flush()
        if close: db.commit()
    finally:
        if close: db.close()

def score_memory(content: str, context_hint: str = "") -> dict:
    importance = min(10, max(1, len(content) // 50 + 3))
    emotional_words = ["love", "hate", "angry", "happy", "sad", "betray", "victory", "defeat"]
    emotional_weight = sum(1 for w in emotional_words if w in content.lower())
    memory_type = "event" if emotional_weight > 1 else "conversation"
    return {"importance": importance, "emotional_weight": emotional_weight, "memory_type": memory_type, "tags": []}

def format_memories_for_prompt(character_name: str, message: str, db: Session = None) -> str:
    st = get_short_term(character_name, limit=5, db=db)
    lt = get_long_term(character_name, limit=5, db=db)
    parts = []
    if st:
        parts.append("Recent conversation:")
        for m in st:
            parts.append(f"  [{m.role}] {m.content[:100]}")
    if lt:
        parts.append("Important memories:")
        for m in lt:
            parts.append(f"  (importance: {m.importance}) {m.content[:150]}")
    return "\n".join(parts) if parts else ""

def retrieve_memories_for_chat(character_name: str, message: str, db: Session = None) -> dict:
    st = get_short_term(character_name, limit=10, db=db)
    lt = get_long_term(character_name, limit=10, db=db)
    return {"short_term": st, "long_term": lt, "emotional_context": {"total_short": len(st), "total_long": len(lt)}}

def consolidate_memories(character_name: str, max_short_term: int = 50, db: Session = None):
    from app.core.models import CharacterMemory, CharacterLongTermMemory
    if db is None:
        from app.core.db import SessionLocal
        db = SessionLocal(); close = True
    else:
        close = False
    try:
        recent = db.query(CharacterMemory).filter(
            CharacterMemory.character_name == character_name
        ).order_by(CharacterMemory.created_at.desc()).all()
        if len(recent) > max_short_term:
            old = recent[max_short_term:]
            for m in old:
                score = score_memory(m.content)
                if score["importance"] >= 5:
                    existing = db.query(CharacterLongTermMemory).filter(
                        CharacterLongTermMemory.character_name == character_name,
                        CharacterLongTermMemory.content == m.content[:500]
                    ).first()
                    if not existing:
                        db.add(CharacterLongTermMemory(
                            character_name=character_name, content=m.content[:500],
                            importance=score["importance"], emotional_weight=score["emotional_weight"],
                            memory_type="conversation", source="consolidation",
                        ))
                db.delete(m)
            db.flush()
            if close: db.commit()
        return {"consolidated": max(0, len(recent) - max_short_term)}
    finally:
        if close: db.close()
