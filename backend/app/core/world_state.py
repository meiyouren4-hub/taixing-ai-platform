"""Unified World State - single source of truth."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
import json
from typing import Optional

def _now():
    return datetime.now(timezone.utc).isoformat()

@dataclass
class CharacterData:
    name: str; faction: str = ""; description: str = ""
    power_level: int = 50; morale: int = 50; status: str = "idle"
    motive: str = ""          # Current driving motive (derived from personality/goals)
    embedding: list[float] = field(default_factory=list)

@dataclass
class FactionData:
    name: str; leader: str = ""; description: str = ""

@dataclass
class EventData:
    name: str; description: str = ""; chapter: str = ""
    participants: list[str] = field(default_factory=list)
    cause: str = ""           # Why this event happened
    result: str = ""           # What happened as a result
    impact: dict = field(default_factory=dict)  # Structured impact data
    embedding: list[float] = field(default_factory=list)

@dataclass
class RelationshipData:
    source: str; target: str; type: str; context: str = ""

@dataclass
class TimelineEntry:
    tick: int
    event_names: list[str] = field(default_factory=list)
    action_summaries: list[str] = field(default_factory=list)
    timestamp: str = ""


@dataclass
class LocationData:
    name: str; location_type: str = ""; parent_location: str = ""
    description: str = ""; embedding: list[float] = field(default_factory=list)

@dataclass
class TimelineData:
    name: str; tick_number: int = 0; description: str = ""
    event_references: list[str] = field(default_factory=list)

@dataclass
class LoreData:
    name: str; content: str = ""; category: str = "general"
    tags: list[str] = field(default_factory=list)
    embedding: list[float] = field(default_factory=list)


@dataclass
class WorldState:
    version: int = 0
    characters: dict[str, CharacterData] = field(default_factory=dict)
    factions: dict[str, FactionData] = field(default_factory=dict)
    events: list[EventData] = field(default_factory=list)
    relationships: list[RelationshipData] = field(default_factory=list)
    timeline: list[TimelineEntry] = field(default_factory=list)
    locations: dict[str, LocationData] = field(default_factory=dict)
    lore_entries: list[LoreData] = field(default_factory=list)
    parent_version: Optional[int] = None
    created_at: str = ""

    def __post_init__(self):
        if not self.created_at: self.created_at = _now()

    def to_dict(self) -> dict:
        return {"version": self.version,
            "characters": {k: asdict(v) for k, v in self.characters.items()},
            "factions": {k: asdict(v) for k, v in self.factions.items()},
            "events": [asdict(e) for e in self.events],
            "relationships": [asdict(r) for r in self.relationships],
            "timeline": [asdict(t) for t in self.timeline],
            "locations": {k: asdict(v) for k, v in self.locations.items()},
            "lore_entries": [asdict(e) for e in self.lore_entries],
            "parent_version": self.parent_version,
            "created_at": self.created_at}

    @classmethod
    def from_dict(cls, data: dict) -> WorldState:
        return cls(version=data["version"],
            characters={k: CharacterData(**v) for k,v in data.get("characters",{}).items()},
            factions={k: FactionData(**v) for k,v in data.get("factions",{}).items()},
            events=[EventData(**e) for e in data.get("events",[])],
            relationships=[RelationshipData(**r) for r in data.get("relationships",[])],
            timeline=[TimelineEntry(**t) for t in data.get("timeline",[])],
            locations={k: LocationData(**v) for k,v in data.get("locations",{}).items()},
            lore_entries=[LoreData(**e) for e in data.get("lore_entries",[])],
            parent_version=data.get("parent_version"),
            created_at=data.get("created_at", _now()))

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, text: str) -> WorldState:
        return cls.from_dict(json.loads(text))

    def clone(self) -> WorldState:
        return WorldState.from_dict(self.to_dict())

    def get_character(self, name: str) -> Optional[CharacterData]:
        return self.characters.get(name)

    def get_faction(self, name: str) -> Optional[FactionData]:
        return self.factions.get(name)

    def get_relations_for(self, name: str) -> list[RelationshipData]:
        return [r for r in self.relationships if r.source == name or r.target == name]

    def get_events_for(self, name: str) -> list[EventData]:
        return [e for e in self.events if name in e.participants]

    def add_character(self, name, **kw):
        c = CharacterData(name=name, **kw); self.characters[name]=c; return c

    def add_faction(self, name, **kw):
        f = FactionData(name=name, **kw); self.factions[name]=f; return f

    def add_event(self, name, **kw):
        e = EventData(name=name, **kw); self.events.append(e); return e

    def add_relation(self, source, target, type, context=""):
        r = RelationshipData(source=source,target=target,type=type,context=context)
        self.relationships.append(r); return r

    def get_location(self, name: str) -> Optional[LocationData]:
        return self.locations.get(name)

    def add_location(self, name, **kw):
        loc = LocationData(name=name, **kw); self.locations[name]=loc; return loc

    def add_lore(self, name, **kw):
        le = LoreData(name=name, **kw); self.lore_entries.append(le); return le
    
    def get_locations(self) -> list[LocationData]:
        return list(self.locations.values())
