"""World Simulation API."""
from fastapi import APIRouter, Query
from app.core.world_engine import tick, get_world_state, reset, rollback

router = APIRouter(prefix="/world", tags=["world"])

@router.post("/tick")
def world_tick():
    return tick()

@router.get("/state")
def world_state():
    return get_world_state()

@router.post("/reset")
def world_reset():
    return reset()

@router.post("/rollback")
def world_rollback(version: int = Query(..., description="Target version")):
    return rollback(version)
