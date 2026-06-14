"""Normalize raw records into canonical entity shapes."""
from typing import Any

def normalize_character(raw: dict) -> dict:
    return {"name": raw.get("name", "").strip(), "aliases": raw.get("aliases", ""),
            "faction": raw.get("faction", ""), "description": raw.get("description", ""),
            "importance": raw.get("importance", "normal")}

def normalize_event(raw: dict) -> dict:
    return {"name": raw.get("name", "").strip(), "description": raw.get("description", ""),
            "chapter": raw.get("chapter", ""), "participants": raw.get("participants", [])}

def normalize_faction(raw: dict) -> dict:
    return {"name": raw.get("name", "").strip(), "leader": raw.get("leader", ""), "description": raw.get("description", "")}
