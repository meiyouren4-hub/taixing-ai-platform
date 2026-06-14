"""CharacterBrain — 6-layer architecture for every character.

Layers:
  1. Profile: name, faction, aliases, power_level, chapter source
  2. Personality: traits, speaking style, values, personality type
  3. Memories: short-term + long-term (delegates to memory_service)
  4. Goals: what the character wants to achieve
  5. Relationships: how they feel about others (affinity system)
  6. CurrentState: status, location, action, last_tick

Chat responses use ALL 6 layers via build_prompt().
"""
import logging
from dataclasses import dataclass, field
from typing import Optional

from app.core.world_engine import get_state
from app.core.world_state import WorldState
from app.core.memory_service import (
    retrieve_memories_for_chat,
    format_memories_for_prompt,
    save_short_term,
    save_long_term,
    score_memory,
    get_memory_stats,
)

logger = logging.getLogger(__name__)


# ============================================================
# Layer 1: Profile
# ============================================================
@dataclass
class Profile:
    """Basic character identity."""
    name: str
    faction: str = ""
    aliases: list[str] = field(default_factory=list)
    description: str = ""
    power_level: int = 50
    morale: int = 50
    status: str = "idle"
    source_chapter_start: str = ""
    source_chapter_end: str = ""
    importance: str = "normal"

    @classmethod
    def from_world(cls, state: WorldState, name: str) -> Optional["Profile"]:
        """Build Profile from WorldState character data."""
        c = state.get_character(name)
        if not c:
            return None
        rel_evts = [e for e in state.events if name in e.participants]
        chapters = sorted(set(e.chapter for e in rel_evts if e.chapter))
        return cls(
            name=c.name,
            faction=c.faction,
            description=c.description,
            power_level=c.power_level,
            morale=c.morale,
            status=c.status,
            source_chapter_start=chapters[0] if chapters else "",
            source_chapter_end=chapters[-1] if chapters else "",
        )


# ============================================================
# Layer 2: Personality
# ============================================================
@dataclass
class Personality:
    """Character personality and behavioral traits.

    Fields:
      traits: adjective-based traits (e.g. ["brave", "impulsive", "righteous"])
      personality_type: overall archetype (e.g. "hero", "anti-hero", "strategist", "wildcard")
      speaking_style: how the character talks (e.g. "formal", "sarcastic", "terse", "poetic")
      values: core beliefs driving decisions (e.g. ["justice", "freedom", "power"])
      derived_from: source text used for derivation
    """
    traits: list[str] = field(default_factory=list)
    personality_type: str = "neutral"
    speaking_style: str = "neutral"
    values: list[str] = field(default_factory=list)
    derived_from: str = ""

    @classmethod
    def from_description(cls, description: str, faction: str = "", events: list = None) -> "Personality":
        """Derive personality from character description + faction + event history.

        Uses simple keyword-based analysis. In production, this could use an LLM.
        """
        traits: list[str] = []
        values: list[str] = []
        desc_lower = description.lower()

        # Keyword → trait mapping
        trait_map = {
            "brave": "brave", "fearless": "brave", "courageous": "brave",
            "cunning": "cunning", "sly": "cunning", "deceptive": "cunning",
            "wise": "wise", "intelligent": "intelligent", "strategist": "strategic",
            "young": "inexperienced", "reckless": "reckless", "impulsive": "impulsive",
            "mysterious": "mysterious", "enigmatic": "mysterious", "secretive": "mysterious",
            "loyal": "loyal", "devoted": "loyal", "faithful": "loyal",
            "cruel": "cruel", "ruthless": "cruel", "brutal": "cruel",
            "kind": "kind", "compassionate": "kind", "gentle": "kind",
            "proud": "proud", "arrogant": "proud", "vain": "proud",
            "ambitious": "ambitious", "driven": "ambitious", "determined": "ambitious",
            "honorable": "honorable", "noble": "honorable", "righteous": "honorable",
            "fighter": "warrior", "warrior": "warrior", "soldier": "warrior",
            "idealist": "idealistic", "dreamer": "idealistic", "visionary": "idealistic",
        }

        for keyword, trait in trait_map.items():
            if keyword in desc_lower and trait not in traits:
                traits.append(trait)

        # Value mapping from description keywords
        value_map = {
            "freedom": "freedom", "liberty": "freedom", "free": "freedom",
            "justice": "justice", "righteous": "justice", "fair": "justice",
            "power": "power", "strength": "power", "domination": "power",
            "peace": "peace", "harmony": "peace", "calm": "peace",
            "honor": "honor", "honorable": "honor", "noble": "honor",
            "knowledge": "knowledge", "wisdom": "knowledge", "learn": "knowledge",
            "family": "family", "bloodline": "family", "kin": "family",
            "loyalty": "loyalty", "allegiance": "loyalty", "duty": "loyalty",
        }

        for keyword, value in value_map.items():
            if keyword in desc_lower and value not in values:
                values.append(value)

        # Derive speaking style from description
        speaking_style = "neutral"
        if any(w in desc_lower for w in ["wise", "old", "sage", "ancient"]):
            speaking_style = "formal"
        elif any(w in desc_lower for w in ["young", "reckless", "impulsive", "hot-headed"]):
            speaking_style = "energetic"
        elif any(w in desc_lower for w in ["sly", "cunning", "deceptive", "mysterious"]):
            speaking_style = "enigmatic"
        elif any(w in desc_lower for w in ["proud", "arrogant", "noble"]):
            speaking_style = "dignified"
        elif any(w in desc_lower for w in ["cruel", "ruthless", "brutal"]):
            speaking_style = "harsh"

        # Derive personality type
        personality_type = "neutral"
        if "hero" in desc_lower or "brave" in desc_lower or "righteous" in desc_lower:
            personality_type = "hero"
        elif "anti" in desc_lower and "hero" in desc_lower:
            personality_type = "anti-hero"
        elif "cunning" in desc_lower or "strategist" in desc_lower or "sly" in desc_lower:
            personality_type = "strategist"
        elif "mysterious" in desc_lower or "enigmatic" in desc_lower:
            personality_type = "wildcard"
        elif "villain" in desc_lower or "evil" in desc_lower or "cruel" in desc_lower:
            personality_type = "villain"
        elif "idealist" in desc_lower or "dreamer" in desc_lower:
            personality_type = "idealist"
        elif "warrior" in desc_lower or "fighter" in desc_lower or "soldier" in desc_lower:
            personality_type = "warrior"

        return cls(
            traits=traits if traits else ["unknown"],
            personality_type=personality_type,
            speaking_style=speaking_style,
            values=values if values else ["unknown"],
            derived_from=description[:200] if description else "auto-derived",
        )


# ============================================================
# Layer 4: Goal
# ============================================================
@dataclass
class Goal:
    """A character goal."""
    description: str
    priority: int = 5
    status: str = "active"
    created_at: str = ""
    completed_at: Optional[str] = None


# ============================================================
# Layer 5: Relationship Entry
# ============================================================
@dataclass
class RelationshipEntry:
    """How this character feels about another entity."""
    target_name: str
    relationship_type: str = "neutral"
    affinity: int = 0
    context: str = ""
    last_interaction: str = ""

    @classmethod
    def from_graph_relation(cls, state: WorldState, self_name: str, rel) -> "RelationshipEntry":
        """Derive relationship from a WorldState relationship."""
        other = rel.target if rel.source == self_name else rel.source
        rtype = rel.type
        affinity = 0
        if rtype == "BELONGS_TO":
            rtype = "allegiance"
            affinity = 5 if rel.target == other else 3
        elif rtype == "FIGHTS":
            rtype = "rival"
            affinity = -5
        elif rtype == "APPEARS_IN":
            rtype = "acquaintance"
            affinity = 1
        elif rtype == "LOCATED_AT":
            rtype = "located"
            affinity = 0
        elif rtype == "MENTIONS":
            rtype = "knows_of"
            affinity = 0
        return cls(
            target_name=other,
            relationship_type=rtype,
            affinity=affinity,
            context=rel.context or "",
        )


# ============================================================
# Layer 6: Current State
# ============================================================
@dataclass
class CurrentState:
    """Current status and activity of the character."""
    status: str = "idle"
    location: str = ""
    current_action: str = ""
    energy: int = 100
    last_tick: int = 0
    world_version: int = 0

    @classmethod
    def from_world(cls, state: WorldState, name: str) -> "CurrentState":
        """Derive current state from WorldState character data."""
        c = state.get_character(name)
        if not c:
            return cls()
        last_tick = 0
        for te in reversed(state.timeline):
            if any(name in ev for ev in te.event_names):
                last_tick = te.tick
                break
        return cls(
            status=c.status,
            energy=max(0, min(100, c.morale)),
            last_tick=last_tick,
            world_version=state.version,
        )


# ============================================================
# CharacterBrain: 6-layer container
# ============================================================
@dataclass
class CharacterBrain:
    """Full brain state for a single character."""
    profile: Optional[Profile] = None
    personality: Optional[Personality] = None
    memories: dict = field(default_factory=dict)
    goals: list[Goal] = field(default_factory=list)
    relationships: list[RelationshipEntry] = field(default_factory=list)
    current_state: Optional[CurrentState] = None


# ============================================================
# Helper: derive personality from world state
# ============================================================
def _derive_personality(name: str, state: WorldState) -> Optional[Personality]:
    """Derive personality from character data and events."""
    c = state.get_character(name)
    if not c:
        return None
    # Gather recent events for context
    events = [e for e in state.events if name in e.participants]
    return Personality.from_description(
        description=c.description,
        faction=c.faction,
        events=events,
    )


def _derive_goals(name: str, state: WorldState, memories: dict) -> list[Goal]:
    """Derive character goals from events + long-term memories."""
    goals: list[Goal] = []

    recent_events = sorted(state.events, key=lambda e: e.chapter or "")
    if recent_events:
        last_ev = recent_events[-1]
        if name in last_ev.participants:
            goals.append(Goal(
                description=f"Deal with aftermath of: {last_ev.description}",
                priority=7,
                status="active",
            ))

    lt = memories.get("long_term", [])
    for m in lt:
        if hasattr(m, 'importance') and m.importance >= 8 and m.memory_type in ("event", "reflection"):
            goals.append(Goal(
                description=m.content[:120],
                priority=m.importance,
                status="active",
            ))

    c = state.get_character(name)
    if c and c.faction:
        f = state.get_faction(c.faction)
        if f:
            goals.append(Goal(
                description=f"Serve {c.faction} and uphold its values",
                priority=6,
                status="active",
            ))

    goals.sort(key=lambda g: g.priority, reverse=True)
    return goals[:5]


def _derive_relationships(name: str, state: WorldState) -> list[RelationshipEntry]:
    """Derive relationship entries from WorldState graph relationships."""
    rels = state.get_relations_for(name)
    seen: set[str] = set()
    entries: list[RelationshipEntry] = []
    for r in rels:
        other = r.target if r.source == name else r.source
        if other in seen:
            continue
        seen.add(other)
        entries.append(RelationshipEntry.from_graph_relation(state, name, r))
    return entries


# ============================================================
# build_brain — assemble all 6 layers
# ============================================================
def build_brain(name: str, db=None) -> CharacterBrain:
    """Build a full CharacterBrain for the given character name.

    Reads from WorldState + memory DB to construct all 6 layers.
    """
    state = get_state()
    brain = CharacterBrain()

    # Layer 1: Profile
    brain.profile = Profile.from_world(state, name)
    if brain.profile is None:
        logger.warning("Character %s not found in WorldState", name)
        return brain

    # Layer 2: Personality
    brain.personality = _derive_personality(name, state)

    # Layer 3: Memories
    brain.memories = retrieve_memories_for_chat(name, "", db=db)
    if not brain.memories:
        brain.memories = {"short_term": [], "long_term": [], "emotional_context": {}}

    # Layer 4: Goals
    brain.goals = _derive_goals(name, state, brain.memories)

    # Layer 5: Relationships
    brain.relationships = _derive_relationships(name, state)

    # Layer 6: Current State
    brain.current_state = CurrentState.from_world(state, name)

    return brain


# ============================================================
# Prompt builder — uses ALL 6 layers
# ============================================================
BUILD_PROMPT_TEMPLATE = """You are roleplaying as a character in a novel world.

=== YOUR PROFILE ===
Name: {name}
Faction: {faction}
Description: {description}
Power Level: {power_level}/100
Morale: {morale}/100
Appears in: Chapters {chapter_start} to {chapter_end}

=== YOUR PERSONALITY ===
Traits: {personality_traits}
Type: {personality_type}
Speaking Style: {speaking_style}
Values: {values}

=== YOUR CURRENT STATE ===
Status: {status}
Energy: {energy}%
Last known tick: {tick}

=== YOUR GOALS ===
{goals}

=== YOUR RELATIONSHIPS ===
{relationships}

=== YOUR MEMORIES ===
{memories}

=== WORLD CONTEXT ===
{world_context}

User message:
{message}

Respond IN CHARACTER, naturally. Reference your memories, goals, and relationships.
Adhere to your personality traits, speaking style, and values.
Be concise but expressive. Never break character."""


def build_prompt(name: str, message: str, db=None) -> str:
    """Build a full prompt using all 6 brain layers + world context."""
    brain = build_brain(name, db)
    if brain.profile is None:
        return f"Character \"{name}\" not found.\n\nUser: {message}"

    p = brain.profile
    pers = brain.personality

    goals_str = "\n".join(f"  [{g.status}] (P{g.priority}) {g.description}" for g in brain.goals) if brain.goals else "  (none currently active)"

    rels_str = "\n".join(
        f"  {r.target_name}: {r.relationship_type} (affinity: {r.affinity:+d}){chr(10)}    Context: {r.context}" if r.context else f"  {r.target_name}: {r.relationship_type} (affinity: {r.affinity:+d})"
        for r in brain.relationships
    ) if brain.relationships else "  (none known)"

    mem_str = format_memories_for_prompt(name, message, db) or "(no specific memories)"

    from app.core.graph_service import get_graph_context
    world_ctx = get_graph_context(name)

    cs = brain.current_state

    return BUILD_PROMPT_TEMPLATE.format(
        name=p.name,
        faction=p.faction or "none",
        description=p.description or "Unknown",
        power_level=p.power_level,
        morale=p.morale,
        chapter_start=p.source_chapter_start or "?",
        chapter_end=p.source_chapter_end or "?",
        personality_traits=", ".join(pers.traits) if pers and pers.traits else "unknown",
        personality_type=pers.personality_type if pers else "neutral",
        speaking_style=pers.speaking_style if pers else "neutral",
        values=", ".join(pers.values) if pers and pers.values else "unknown",
        status=cs.status if cs else "unknown",
        energy=cs.energy if cs else 50,
        tick=cs.last_tick if cs else 0,
        goals=goals_str,
        relationships=rels_str,
        memories=mem_str,
        world_context=world_ctx,
        message=message,
    )
