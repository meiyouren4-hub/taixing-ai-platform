"""
AI Character Chat endpoint.

POST /chat/character
GET  /chat/brain/{name}
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.ai_character_service import chat_character
from app.core.character_brain import build_brain
from app.schemas.models import ChatRequest

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/character")
def chat_with_character(
    body: ChatRequest,
    db: Session = Depends(get_db),
):
    """
    Chat with an AI-powered character from the Taixing universe.

    Uses the CharacterBrain 6-layer architecture:
    - Profile, Personality, Memories, Goals, Relationships, CurrentState
    - All layers are injected into the LLM prompt
    """
    return chat_character(body.character_name, body.message, db)


@router.get("/brain/{character_name}")
def get_character_brain(
    character_name: str,
    db: Session = Depends(get_db),
):
    """
    Get the full CharacterBrain visualization for a character.

    Returns all 6 layers: profile, personality, goals, relationships,
    memories, current_state.
    Useful for debugging and understanding character state.
    """
    brain = build_brain(character_name, db)
    result = {}

    if brain.profile:
        result["profile"] = {
            "name": brain.profile.name,
            "faction": brain.profile.faction,
            "aliases": brain.profile.aliases,
            "description": brain.profile.description,
            "power_level": brain.profile.power_level,
            "morale": brain.profile.morale,
            "status": brain.profile.status,
            "source_chapter_start": brain.profile.source_chapter_start,
            "source_chapter_end": brain.profile.source_chapter_end,
        }
    else:
        result["profile"] = None

    if brain.personality:
        result["personality"] = {
            "traits": brain.personality.traits,
            "personality_type": brain.personality.personality_type,
            "speaking_style": brain.personality.speaking_style,
            "values": brain.personality.values,
            "derived_from": brain.personality.derived_from,
        }
    else:
        result["personality"] = None

    result["goals"] = [
        {
            "description": g.description,
            "priority": g.priority,
            "status": g.status,
        }
        for g in brain.goals
    ]

    result["relationships"] = [
        {
            "target_name": r.target_name,
            "relationship_type": r.relationship_type,
            "affinity": r.affinity,
            "context": r.context,
        }
        for r in brain.relationships
    ]

    if brain.current_state:
        result["current_state"] = {
            "status": brain.current_state.status,
            "location": brain.current_state.location,
            "current_action": brain.current_state.current_action,
            "energy": brain.current_state.energy,
            "last_tick": brain.current_state.last_tick,
        }
    else:
        result["current_state"] = None

    result["memory_stats"] = brain.memories.get("emotional_context", {})

    return result
