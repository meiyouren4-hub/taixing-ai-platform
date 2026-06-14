"""
Memory API endpoints.

GET    /memory/stats           -- memory stats for a character
GET    /memory/stats/all       -- memory stats for all characters
GET    /memory/short-term      -- short-term memories
GET    /memory/long-term       -- long-term memories
POST   /memory/consolidate     -- consolidate short -> long-term
POST   /memory/consolidate/all -- consolidate all characters
DELETE /memory/clear/{char}    -- clear memories for a character
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.memory_service import (
    get_short_term,
    get_long_term,
    get_memory_stats,
    get_all_memory_stats,
    consolidate_memories,
    consolidate_all_characters,
    search_long_term,
)
from app.core.models import CharacterMemory, CharacterLongTermMemory

router = APIRouter(prefix="/memory", tags=["memory"])


@router.get("/stats")
def memory_stats(
    character_name: str = Query(..., description="Character name"),
):
    """Get memory statistics for a character."""
    return get_memory_stats(character_name)


@router.get("/stats/all")
def all_memory_stats():
    """Get memory statistics for all characters."""
    return get_all_memory_stats()


@router.get("/short-term")
def short_term(
    character_name: str = Query(..., description="Character name"),
    limit: int = Query(20, description="Max memories"),
    db: Session = Depends(get_db),
):
    """Get short-term memories for a character."""
    mems = get_short_term(character_name, limit=limit, db=db)
    return [
        {"id": str(m.id), "role": m.role, "content": m.content[:200], "created_at": m.created_at.isoformat()}
        for m in mems
    ]


@router.get("/long-term")
def long_term(
    character_name: str = Query(..., description="Character name"),
    limit: int = Query(20, description="Max memories"),
    min_importance: int = Query(1, description="Minimum importance (1-10)"),
    memory_type: str = Query("", description="Filter by memory type"),
    db: Session = Depends(get_db),
):
    """Get long-term memories for a character."""
    mt = memory_type if memory_type else None
    mems = get_long_term(character_name, limit=limit, min_importance=min_importance, memory_type=mt, db=db)
    return [
        {
            "id": str(m.id),
            "content": m.content[:300],
            "importance": m.importance,
            "emotional_weight": m.emotional_weight,
            "memory_type": m.memory_type,
            "tags": m.tags,
            "source": m.source,
            "consolidated": m.consolidated,
            "created_at": m.created_at.isoformat(),
        }
        for m in mems
    ]


@router.get("/search")
def search_memories(
    character_name: str = Query(..., description="Character name"),
    q: str = Query(..., description="Search query"),
    limit: int = Query(10, description="Max results"),
    db: Session = Depends(get_db),
):
    """Search long-term memories by keyword."""
    mems = search_long_term(character_name, q, limit=limit, db=db)
    return [
        {
            "id": str(m.id),
            "content": m.content[:300],
            "importance": m.importance,
            "emotional_weight": m.emotional_weight,
            "memory_type": m.memory_type,
            "tags": m.tags,
            "created_at": m.created_at.isoformat(),
        }
        for m in mems
    ]


@router.post("/consolidate")
def consolidate(
    character_name: str = Query(..., description="Character name"),
    max_short_term: int = Query(50, description="Max short-term memories to keep"),
    db: Session = Depends(get_db),
):
    """Consolidate short-term memories to long-term for a character."""
    return consolidate_memories(character_name, max_short_term=max_short_term, db=db)


@router.post("/consolidate/all")
def consolidate_all(max_short_term: int = Query(50, description="Max short-term memories to keep")):
    """Consolidate memories for ALL characters."""
    return consolidate_all_characters(max_short_term=max_short_term)


@router.delete("/clear/{character_name}")
def clear_memories(
    character_name: str,
    memory_type: str = Query("all", description="Which to clear: all, short, long"),
    db: Session = Depends(get_db),
):
    """Clear memories for a character."""
    result = {"character": character_name, "cleared": {}}
    if memory_type in ("all", "short"):
        count = db.query(CharacterMemory).filter(CharacterMemory.character_name == character_name).delete()
        result["cleared"]["short_term"] = count
    if memory_type in ("all", "long"):
        count = db.query(CharacterLongTermMemory).filter(CharacterLongTermMemory.character_name == character_name).delete()
        result["cleared"]["long_term"] = count
    db.commit()
    return result
