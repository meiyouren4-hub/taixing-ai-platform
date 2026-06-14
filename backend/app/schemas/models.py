"""Pydantic request/response schemas for API input validation."""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Any


class ChatRequest(BaseModel):
    character_name: str = Field(..., min_length=1, max_length=100, description="Character name")
    message: str = Field(..., min_length=1, max_length=5000, description="User message")

    @field_validator("character_name")
    @classmethod
    def validate_character_name(cls, v: str) -> str:
        return v.strip()


class OnboardingRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=100, pattern=r"^[a-zA-Z0-9_]+$")
    universe_title: str = Field("", max_length=200)
    starter_world: str = Field("medieval_fantasy", max_length=50)


class ShareRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=100)
    expires_in_hours: int = Field(0, ge=0, le=720)


class UpgradeRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=100)
    target_plan: str = Field(..., pattern=r"^(free|pro|enterprise)$")


class EngagementRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=100)
    action: str = Field(..., min_length=1, max_length=50, pattern=r"^[a-z_]+$")


class UsageCheckRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=100)
    action: str = Field(..., min_length=1, max_length=50, pattern=r"^(chat|world_tick|share)$")


class GraphQueryRequest(BaseModel):
    q: str = Field(..., min_length=1, max_length=500)
    mode: str = Field("hybrid", pattern=r"^(hybrid|simple|structured|vector)$")


class CharacterCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    faction: str = Field("", max_length=100)
    description: str = Field("", max_length=2000)


class EventCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    chapter: str = Field("", max_length=20)
    description: str = Field("", max_length=2000)


class FactionCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    leader: str = Field("", max_length=100)
    description: str = Field("", max_length=2000)


class RelationCreateRequest(BaseModel):
    source: str = Field(..., min_length=1, max_length=100)
    target: str = Field(..., min_length=1, max_length=100)
    context: str = Field("", max_length=500)


class RollbackRequest(BaseModel):
    version: int = Field(..., ge=1)


class ConsolidateRequest(BaseModel):
    character_name: str = Field(..., min_length=1, max_length=100)
    max_short_term: int = Field(50, ge=10, le=1000)

# -- Ingestion Schema --


class IngestionRequest(BaseModel):
    """JSON body for /ingestion/json endpoint."""
    data: dict
    save_to_db: bool = True
    save_to_graph: bool = True


class IngestionStep(BaseModel):
    step: str = ""
    status: str = ""
    format: str | None = None
    source: str | None = None
    counts: dict | None = None
    removed: dict | None = None
    stats: dict | None = None
    error: str | None = None


class IngestionResponse(BaseModel):
    status: str = "ok"
    steps: list[IngestionStep] = []
    total_entities: dict = {}
