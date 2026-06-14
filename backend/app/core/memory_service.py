"""
Long-Term Character Memory System.

Each character has:
  - Short-term memory: recent raw conversation + events (CharacterMemory table)
  - Long-term memory: scored, consolidated memories (CharacterLongTermMemory table)

Memory scoring: importance (1-10) + emotional_weight (-5 to +5)
Consolidation: high-importance short-term memories are promoted to long-term
Retrieval: relevance-based injection into chat prompts
"""
import json
import os
import re
from datetime import datetime, timezone
from typing import Optional
import logging
import httpx

from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.core.db import SessionLocal
from app.core.models import CharacterMemory, CharacterLongTermMemory
logger = logging.getLogger(__name__)

from app.core.world_engine import get_state

LLM_KEY = os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
LLM_URL = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")


# ============================================================
# Memory Scoring
# ============================================================

def _llm_score(content: str, context_hint: str = "") -> dict:
    """Use LLM to score a memory: importance (1-10) + emotional_weight (-5 to +5)."""
    prompt = f"""Analyze this conversation turn or event and score it for a character memory system.

Content: "{content}"
{('Context: ' + context_hint) if context_hint else ''}

Return ONLY a JSON object with these fields:
  - importance: integer 1-10 (1=trivial, 10=life-changing)
  - emotional_weight: integer -5 to +5 (-5=traumatic, 0=neutral, +5=euphoric)
  - memory_type: one of "event", "fact", "relationship", "conversation", "reflection"
  - tags: array of 2-4 short keyword strings for retrieval
  - reasoning: one-sentence explanation

JSON:"""
    headers = {"Authorization": f"Bearer {LLM_KEY}", "Content-Type": "application/json"}
    payload = {"model": LLM_MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0.3, "max_tokens": 256}
    try:
        with httpx.Client(timeout=15) as client:
            resp = client.post(f"{LLM_URL}/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"]
        # Extract JSON from response
        match = re.search(r'\{[^{}]*"importance"[^{}]*\}', text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
    except Exception as exc:
        logger.warning("LLM scoring failed: %s", exc)
    return {"importance": 5, "emotional_weight": 0, "memory_type": "conversation", "tags": [], "reasoning": "fallback after error"}


def score_memory(content: str, context_hint: str = "") -> dict:
    """Score a memory with fallback if LLM unavailable."""
    try:
        return _llm_score(content, context_hint)
    except Exception:
        return {"importance": 5, "emotional_weight": 0, "memory_type": "conversation", "tags": [], "reasoning": "fallback"}


# ============================================================
# Short-term Memory Operations
# ============================================================

def save_short_term(character_name: str, role: str, content: str, db: Optional[Session] = None) -> CharacterMemory:
    """Save a short-term memory and score it."""
    close_db = db is None
    if close_db:
        db = SessionLocal()
    try:
        mem = CharacterMemory(character_name=character_name, role=role, content=content)
        db.add(mem)
        db.flush()
        return mem
    finally:
        if close_db:
            db.commit()
            db.close()


def get_short_term(character_name: str, limit: int = 20, db: Optional[Session] = None) -> list[CharacterMemory]:
    """Get recent short-term memories."""
    close_db = db is None
    if close_db:
        db = SessionLocal()
    try:
        return (
            db.query(CharacterMemory)
            .filter(CharacterMemory.character_name == character_name)
            .order_by(desc(CharacterMemory.created_at))
            .limit(limit)
            .all()
        )
    finally:
        if close_db:
            db.close()


def count_short_term(character_name: str, db: Optional[Session] = None) -> int:
    """Count short-term memories for a character."""
    close_db = db is None
    if close_db:
        db = SessionLocal()
    try:
        return db.query(CharacterMemory).filter(CharacterMemory.character_name == character_name).count()
    finally:
        if close_db:
            db.close()


# ============================================================
# Long-term Memory Operations
# ============================================================

def save_long_term(
    character_name: str,
    content: str,
    importance: int = 5,
    emotional_weight: int = 0,
    memory_type: str = "event",
    tags: Optional[list[str]] = None,
    source: str = "chat",
    consolidated: bool = False,
    db: Optional[Session] = None,
) -> CharacterLongTermMemory:
    """Save a long-term memory."""
    close_db = db is None
    if close_db:
        db = SessionLocal()
    try:
        mem = CharacterLongTermMemory(
            character_name=character_name,
            content=content,
            importance=importance,
            emotional_weight=emotional_weight,
            memory_type=memory_type,
            tags=tags or [],
            source=source,
            consolidated=consolidated,
        )
        db.add(mem)
        db.flush()
        return mem
    finally:
        if close_db:
            db.commit()
            db.close()


def get_long_term(
    character_name: str,
    limit: int = 20,
    min_importance: int = 1,
    memory_type: Optional[str] = None,
    db: Optional[Session] = None,
) -> list[CharacterLongTermMemory]:
    """Get long-term memories, optionally filtered by importance and type."""
    close_db = db is None
    if close_db:
        db = SessionLocal()
    try:
        q = db.query(CharacterLongTermMemory).filter(
            CharacterLongTermMemory.character_name == character_name,
            CharacterLongTermMemory.importance >= min_importance,
        )
        if memory_type:
            q = q.filter(CharacterLongTermMemory.memory_type == memory_type)
        return q.order_by(desc(CharacterLongTermMemory.importance), desc(CharacterLongTermMemory.created_at)).limit(limit).all()
    finally:
        if close_db:
            db.close()


def get_long_term_by_tags(
    character_name: str,
    keywords: list[str],
    limit: int = 10,
    db: Optional[Session] = None,
) -> list[CharacterLongTermMemory]:
    """Retrieve long-term memories matching any of the given keywords (via tags or content)."""
    close_db = db is None
    if close_db:
        db = SessionLocal()
    try:
        all_mems = (
            db.query(CharacterLongTermMemory)
            .filter(CharacterLongTermMemory.character_name == character_name)
            .order_by(desc(CharacterLongTermMemory.importance))
            .limit(100)
            .all()
        )
        results = []
        q = set(k.lower() for k in keywords)
        for m in all_mems:
            tags_lower = {t.lower() for t in (m.tags or [])}
            content_lower = (m.content or "").lower()
            if q & tags_lower or any(kw in content_lower for kw in q):
                results.append(m)
                if len(results) >= limit:
                    break
        return results
    finally:
        if close_db:
            db.close()


def search_long_term(
    character_name: str,
    query: str,
    limit: int = 10,
    db: Optional[Session] = None,
) -> list[CharacterLongTermMemory]:
    """Full-text search across long-term memories."""
    close_db = db is None
    if close_db:
        db = SessionLocal()
    try:
        q = query.lower()
        all_mems = (
            db.query(CharacterLongTermMemory)
            .filter(CharacterLongTermMemory.character_name == character_name)
            .order_by(desc(CharacterLongTermMemory.importance))
            .limit(100)
            .all()
        )
        scored = []
        for m in all_mems:
            content_lower = (m.content or "").lower()
            tags_text = " ".join(t.lower() for t in (m.tags or []))
            if q in content_lower or q in tags_text:
                # Score by position + importance
                pos_score = content_lower.index(q) if q in content_lower else 999
                relevance = m.importance * 10 - pos_score // 10
                scored.append((relevance, m))
        scored.sort(key=lambda x: -x[0])
        return [m for _, m in scored[:limit]]
    finally:
        if close_db:
            db.close()


# ============================================================
# Memory Consolidation
# ============================================================

def consolidate_memories(character_name: str, max_short_term: int = 50, db: Optional[Session] = None) -> dict:
    """
    Promote high-importance short-term memories to long-term storage.

    Scans recent short-term memories. For each one that hasn't been consolidated,
    scores it and promotes it if importance >= 6 (or if no long-term equivalent exists).
    Trims short-term memories beyond max_short_term.
    """
    close_db = db is None
    if close_db:
        db = SessionLocal()
    try:
        stats = {"scored": 0, "promoted": 0, "skipped": 0, "short_term_before": 0, "short_term_after": 0}

        # Count before
        stats["short_term_before"] = db.query(CharacterMemory).filter(
            CharacterMemory.character_name == character_name
        ).count()

        # Get existing long-term contents to avoid duplicates (fuzzy)
        existing_lt = set()
        for m in db.query(CharacterLongTermMemory).filter(
            CharacterLongTermMemory.character_name == character_name
        ).all():
            existing_lt.add(m.content.strip().lower()[:100])

        # Get short-term memories (oldest first for processing)
        short_term = (
            db.query(CharacterMemory)
            .filter(CharacterMemory.character_name == character_name)
            .order_by(CharacterMemory.created_at.asc())
            .all()
        )

        for mem in short_term:
            content_stripped = mem.content.strip()
            if not content_stripped:
                continue

            # Skip if already in long-term
            if content_stripped.lower()[:100] in existing_lt:
                stats["skipped"] += 1
                continue

            stats["scored"] += 1
            score = score_memory(content_stripped, context_hint=f"Character: {character_name}")
            importance = score.get("importance", 5)

            if importance >= 6:
                lt_mem = CharacterLongTermMemory(
                    character_name=character_name,
                    content=content_stripped,
                    importance=importance,
                    emotional_weight=score.get("emotional_weight", 0),
                    memory_type=score.get("memory_type", "conversation"),
                    tags=score.get("tags", []),
                    source="consolidation",
                    consolidated=True,
                )
                db.add(lt_mem)
                existing_lt.add(content_stripped.lower()[:100])
                stats["promoted"] += 1
            else:
                stats["skipped"] += 1

        # Trim short-term beyond max
        total_st = db.query(CharacterMemory).filter(
            CharacterMemory.character_name == character_name
        ).count()
        if total_st > max_short_term:
            excess = total_st - max_short_term
            ids_to_delete = (
                db.query(CharacterMemory.id)
                .filter(CharacterMemory.character_name == character_name)
                .order_by(CharacterMemory.created_at.asc())
                .limit(excess)
                .all()
            )
            delete_ids = [row[0] for row in ids_to_delete]
            db.query(CharacterMemory).filter(CharacterMemory.id.in_(delete_ids)).delete(synchronize_session=False)

        stats["short_term_after"] = db.query(CharacterMemory).filter(
            CharacterMemory.character_name == character_name
        ).count()

        db.commit()
        return stats
    except Exception as exc:
        db.rollback()
        logger.error("Memory consolidation failed for %s: %s", character_name, exc)
        raise
    finally:
        if close_db:
            db.close()


def consolidate_all_characters(max_short_term: int = 50) -> dict:
    """Run consolidation for all characters that have memories."""
    db = SessionLocal()
    try:
        names = [row[0] for row in db.query(CharacterMemory.character_name).distinct().all()]
        names += [row[0] for row in db.query(CharacterLongTermMemory.character_name).distinct().all() if row[0] not in names]
        results = {}
        for name in names:
            results[name] = consolidate_memories(name, max_short_term, db)
        return results
    finally:
        db.close()


# ============================================================
# Memory Retrieval for Chat
# ============================================================

def retrieve_memories_for_chat(
    character_name: str,
    message: str,
    max_short: int = 10,
    max_long: int = 10,
    db: Optional[Session] = None,
) -> dict:
    """
    Retrieve the most relevant memories for a chat message.

    Returns:
      short_term: list of recent conversation turns
      long_term_important: highest-importance long-term memories
      long_term_relevant: long-term memories matching the message keywords
      emotional_context: summary of emotional state
    """
    close_db = db is None
    if close_db:
        db = SessionLocal()
    try:
        # 1. Short-term: recent conversation
        short_mems = get_short_term(character_name, limit=max_short, db=db)

        # 2. Long-term: highest importance
        long_important = get_long_term(character_name, limit=max_long // 2, db=db)

        # 3. Long-term: relevant to the current message
        keywords = [w.lower() for w in message.split() if len(w) > 3][:10]
        if keywords:
            long_relevant = get_long_term_by_tags(character_name, keywords, limit=max_long // 2, db=db)
        else:
            long_relevant = []

        # Merge long-term, deduplicate by content
        seen = set()
        long_merged = []
        for m in long_important + long_relevant:
            key = m.content.strip().lower()[:80]
            if key not in seen:
                seen.add(key)
                long_merged.append(m)

        # 4. Emotional context
        all_long = db.query(CharacterLongTermMemory).filter(
            CharacterLongTermMemory.character_name == character_name
        ).all()
        if all_long:
            avg_emotional = sum(m.emotional_weight for m in all_long) / len(all_long)
            most_important = max(all_long, key=lambda m: m.importance)
            emotional_context = {
                "average_emotional_weight": round(avg_emotional, 1),
                "most_important_memory": most_important.content[:100],
                "most_important_score": most_important.importance,
                "total_memories": len(all_long),
            }
        else:
            emotional_context = {
                "average_emotional_weight": 0.0,
                "most_important_memory": None,
                "most_important_score": 0,
                "total_memories": 0,
            }

        return {
            "short_term": short_mems,
            "long_term": long_merged[:max_long],
            "emotional_context": emotional_context,
        }
    finally:
        if close_db:
            db.close()


def format_memories_for_prompt(
    character_name: str,
    message: str,
    db: Optional[Session] = None,
) -> str:
    """
    Retrieve and format memories as a prompt injection string.
    """
    mems = retrieve_memories_for_chat(character_name, message, db=db)
    lines = []

    # Long-term memories
    if mems["long_term"]:
        lines.append("=== Long-Term Memories ===")
        for m in mems["long_term"]:
            emoji = "\U0001F525" if m.importance >= 8 else "\u2B50" if m.importance >= 6 else "\uD83D\uDCCB"
            emotion_str = ""
            if m.emotional_weight >= 3: emotion_str = " (cherished)"
            elif m.emotional_weight <= -3: emotion_str = " (painful)"
            lines.append(f"{emoji} [{m.memory_type}] {m.content[:300]}{emotion_str}")

    # Short-term (recent conversation)
    if mems["short_term"]:
        lines.append("\n=== Recent Conversation ===")
        for m in reversed(mems["short_term"][-8:]):
            prefix = "You said" if m.role == "assistant" else "They said"
            lines.append(f"  {prefix}: {m.content[:200]}")

    # Emotional context summary
    ec = mems["emotional_context"]
    if ec["total_memories"] > 0:
        mood = "positive" if ec["average_emotional_weight"] > 1 else "negative" if ec["average_emotional_weight"] < -1 else "neutral"
        lines.append(f"\n[Your emotional state: {mood} (avg weight: {ec['average_emotional_weight']:+.1f}, {ec['total_memories']} total memories)]")

    return "\n".join(lines)


# ============================================================
# Memory Stats
# ============================================================

def get_memory_stats(character_name: str, db: Optional[Session] = None) -> dict:
    """Get memory statistics for a character."""
    close_db = db is None
    if close_db:
        db = SessionLocal()
    try:
        st_count = db.query(CharacterMemory).filter(CharacterMemory.character_name == character_name).count()
        lt_count = db.query(CharacterLongTermMemory).filter(CharacterLongTermMemory.character_name == character_name).count()

        lt_mems = db.query(CharacterLongTermMemory).filter(
            CharacterLongTermMemory.character_name == character_name
        ).all()

        type_dist = {}
        for m in lt_mems:
            t = m.memory_type or "unknown"
            type_dist[t] = type_dist.get(t, 0) + 1

        avg_importance = sum(m.importance for m in lt_mems) / len(lt_mems) if lt_mems else 0
        avg_emotional = sum(m.emotional_weight for m in lt_mems) / len(lt_mems) if lt_mems else 0

        return {
            "character": character_name,
            "short_term_count": st_count,
            "long_term_count": lt_count,
            "memory_type_distribution": type_dist,
            "average_importance": round(avg_importance, 1),
            "average_emotional_weight": round(avg_emotional, 1),
            "total_memories": st_count + lt_count,
        }
    finally:
        if close_db:
            db.close()


def get_all_memory_stats() -> list[dict]:
    """Get memory stats for all characters."""
    db = SessionLocal()
    try:
        names = set()
        for row in db.query(CharacterMemory.character_name).distinct().all():
            names.add(row[0])
        for row in db.query(CharacterLongTermMemory.character_name).distinct().all():
            names.add(row[0])
        return [get_memory_stats(name, db) for name in sorted(names)]
    finally:
        db.close()
