"""
SQLAlchemy ORM models for PostgreSQL + Neo4j graph constants.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Boolean, DateTime, Float, ForeignKey, Integer, BigInteger
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.core.db import Base


def utcnow():
    return datetime.now(timezone.utc)


# -- PostgreSQL ORM Models --


class Character(Base):
    __tablename__ = "characters"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False, index=True)
    aliases = Column(Text, default="")
    faction = Column(String(100), default="")
    first_appearance = Column(String(50), default="")
    importance = Column(String(20), default="normal")
    description = Column(Text, default="")
    extra = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Event(Base):
    __tablename__ = "events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, default="")
    start_chapter = Column(String(20), default="")
    end_chapter = Column(String(20), default="")
    participants = Column(Text, default="")
    extra = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Faction(Base):
    __tablename__ = "factions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False, index=True)
    type_ = Column("type", String(50), default="")
    leader = Column(String(100), default="")
    description = Column(Text, default="")
    extra = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Relation(Base):
    __tablename__ = "relations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source = Column(String(100), nullable=False, index=True)
    target = Column(String(100), nullable=False, index=True)
    type = Column(String(50), nullable=False)
    strength = Column(String(20), default="medium")
    extra = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)



# -- AI Character Memory --


class CharacterMemory(Base):
    __tablename__ = "character_memories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    character_name = Column(String(100), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # "user" or "assistant"
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class CharacterLongTermMemory(Base):
    """Long-term / consolidated memory for AI characters."""
    __tablename__ = "character_long_term_memories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    character_name = Column(String(100), nullable=False, index=True)
    content = Column(Text, nullable=False)
    importance = Column(Integer, default=5)
    emotional_weight = Column(Integer, default=0)
    memory_type = Column(String(50), default="event")
    tags = Column(JSONB, default=list)
    source = Column(String(50), default="chat")
    consolidated = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    last_accessed_at = Column(DateTime(timezone=True), default=utcnow)


# -- Product: User Accounts --


class UserAccount(Base):
    """User account with plan and usage tracking."""
    __tablename__ = "user_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(100), unique=True, nullable=False, index=True)
    display_name = Column(String(200), default="")
    plan = Column(String(20), default="free")  # free, pro, enterprise
    onboarding_completed = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    last_active_at = Column(DateTime(timezone=True), default=utcnow)
    extra = Column(JSONB, default=dict)


# -- Product: Universe --


STARTER_WORLDS = {
    "medieval_fantasy": {
        "title": "Medieval Fantasy",
        "description": "Kingdoms, magic, and ancient prophecies",
        "locations": [
            {"name": "Crown City", "location_type": "capital", "parent_location": "Crownlands", "description": "The seat of King Aldric and the royal court"},
            {"name": "Mages Tower", "location_type": "tower", "parent_location": "Mages Guild", "description": "Ancient tower where Lyra Stormweaver studies arcane arts"},
            {"name": "Iron Keep", "location_type": "fortress", "parent_location": "Northern Territories", "description": "Fortress of the Iron Clan, carved into the mountain"},
        ],
        "lore": [
            {"name": "Prophecy of the Dragon Star", "content": "An ancient prophecy speaks of a dragon star that will herald the return of magic to the world.", "category": "prophecy", "tags": ["magic", "dragon", "prophecy"]},
            {"name": "The Old Wars", "content": "Centuries ago, the Crownlands and the Iron Clan fought a bloody war that reshaped the northern border.", "category": "history", "tags": ["war", "history"]},
        ],
        "characters": [
            {"name": "King Aldric", "faction": "Crownlands", "description": "Wise but aging king of the Crownlands", "power_level": 75},
            {"name": "Lyra Stormweaver", "faction": "Mages Guild", "description": "Powerful mage seeking ancient relics", "power_level": 85},
            {"name": "Dorn Ironfist", "faction": "Iron Clan", "description": "Fierce warrior chieftain of the northern Iron Clan", "power_level": 90},
            {"name": "Seraphina", "faction": "Crownlands", "description": "Royal spymaster with a shadowy past", "power_level": 70},
            {"name": "Grendel the Beast", "faction": "Wildlands", "description": "Monstrous creature terrorizing the borderlands", "power_level": 95},
        ],
        "factions": [
            {"name": "Crownlands", "leader": "King Aldric", "description": "The ruling kingdom"},
            {"name": "Mages Guild", "leader": "Lyra Stormweaver", "description": "Keepers of arcane knowledge"},
            {"name": "Iron Clan", "leader": "Dorn Ironfist", "description": "Northern warrior clans"},
            {"name": "Wildlands", "leader": "Grendel the Beast", "description": "Untamed wilderness and its creatures"},
        ],
        "events": [
            {"name": "The King's Decree", "description": "King Aldric declares a bounty on the Beast of Wildlands", "chapter": "1", "participants": ["King Aldric", "Dorn Ironfist"]},
        ],
        "relationships": [
            {"source": "King Aldric", "target": "Crownlands", "type": "BELONGS_TO"},
            {"source": "Lyra Stormweaver", "target": "Mages Guild", "type": "BELONGS_TO"},
            {"source": "Dorn Ironfist", "target": "Iron Clan", "type": "BELONGS_TO"},
            {"source": "Seraphina", "target": "Crownlands", "type": "BELONGS_TO"},
            {"source": "Grendel the Beast", "target": "Wildlands", "type": "BELONGS_TO"},
            {"source": "Dorn Ironfist", "target": "Grendel the Beast", "type": "FIGHTS", "context": "border dispute"},
            {"source": "Lyra Stormweaver", "target": "Seraphina", "type": "FIGHTS", "context": "mistrust"},
            {"source": "King Aldric", "target": "The King's Decree", "type": "APPEARS_IN"},
            {"source": "Dorn Ironfist", "target": "The King's Decree", "type": "APPEARS_IN"},
        ],
    },
    "sci_fi_empire": {
        "title": "Sci-Fi Empire",
        "description": "Interstellar politics, AI rebellions, and space warfare",
        "locations": [
            {"name": "Earth Spacedock", "location_type": "space_station", "parent_location": "Earth Orbit", "description": "The primary fleet base of the Earth Alliance"},
            {"name": "Nexus Prime", "location_type": "ai_core", "parent_location": "Synthetic Space", "description": "Central hub of the Synthetic collective consciousness"},
            {"name": "Draconis Prime", "location_type": "homeworld", "parent_location": "Draconian Empire", "description": "The volcanic homeworld of the Draconian Empire"},
        ],
        "lore": [
            {"name": "The AI Emancipation", "content": "Zara-7 led the first successful AI uprising, establishing Synthetic rights across the galaxy.", "category": "history", "tags": ["AI", "revolution", "rights"]},
            {"name": "The Treaty of Andromeda", "content": "A fragile peace treaty between Earth Alliance and Draconian Empire that has held for 50 years.", "category": "politics", "tags": ["treaty", "peace", "alliance"]},
        ],
        "characters": [
            {"name": "Admiral Nova", "faction": "Earth Alliance", "description": "Charismatic fleet admiral of the Earth Alliance", "power_level": 80},
            {"name": "Zara-7", "faction": "Synthetics", "description": "Sentient AI seeking emancipation", "power_level": 88},
            {"name": "Emperor Vex", "faction": "Draconian Empire", "description": "Ruthless ruler of the lizard-like Draconians", "power_level": 92},
            {"name": "Dr. Elara", "faction": "Earth Alliance", "description": "Brilliant scientist studying alien technology", "power_level": 65},
        ],
        "factions": [
            {"name": "Earth Alliance", "leader": "Admiral Nova", "description": "United human worlds"},
            {"name": "Synthetics", "leader": "Zara-7", "description": "Liberated AI collective"},
            {"name": "Draconian Empire", "leader": "Emperor Vex", "description": "Expansionist reptilian empire"},
        ],
        "events": [
            {"name": "Battle of Proxima", "description": "Earth Alliance clashes with Draconian patrol at Proxima Centauri", "chapter": "1", "participants": ["Admiral Nova", "Emperor Vex"]},
        ],
        "relationships": [
            {"source": "Admiral Nova", "target": "Earth Alliance", "type": "BELONGS_TO"},
            {"source": "Zara-7", "target": "Synthetics", "type": "BELONGS_TO"},
            {"source": "Emperor Vex", "target": "Draconian Empire", "type": "BELONGS_TO"},
            {"source": "Dr. Elara", "target": "Earth Alliance", "type": "BELONGS_TO"},
            {"source": "Admiral Nova", "target": "Emperor Vex", "type": "FIGHTS"},
            {"source": "Zara-7", "target": "Emperor Vex", "type": "FIGHTS"},
            {"source": "Admiral Nova", "target": "Battle of Proxima", "type": "APPEARS_IN"},
            {"source": "Emperor Vex", "target": "Battle of Proxima", "type": "APPEARS_IN"},
        ],
    },
    "wuxia_world": {
        "title": "Wuxia World",
        "description": "Martial arts, cultivation, and clan rivalries",
        "locations": [
            {"name": "Jade Swan Pavilion", "location_type": "sect_hq", "parent_location": "Mount Kunlun", "description": "Headquarters of the Jade Swan Sect, shrouded in mist"},
            {"name": "Forbidden Library", "location_type": "library", "parent_location": "Jade Swan Sect", "description": "Contains ancient forbidden martial techniques guarded by Master Wu"},
            {"name": "Blossom Village", "location_type": "village", "parent_location": "Central Plains", "description": "A peaceful village caught between warring sects"},
        ],
        "lore": [
            {"name": "The Nine Heavens Technique", "content": "A legendary cultivation technique said to grant immortality to those who master all nine levels.", "category": "legend", "tags": ["cultivation", "immortality", "technique"]},
            {"name": "The Sect War", "content": "A decades-old conflict between the Jade Swan Sect and the Crimson Fist that shaped the current jianghu.", "category": "history", "tags": ["war", "sects", "jianghu"]},
        ],
        "characters": [
            {"name": "Chen Feng", "faction": "Jade Swan Sect", "description": "Young prodigy of the Jade Swan Sect", "power_level": 60},
            {"name": "Master Wu", "faction": "Jade Swan Sect", "description": "Ancient master guarding forbidden techniques", "power_level": 95},
            {"name": "Lady Mei", "faction": "Crimson Lotus", "description": "Poison mistress of the Crimson Lotus Clan", "power_level": 82},
            {"name": "Iron Bull", "faction": "Shaolin Temple", "description": "Monk warrior with unmatched physical strength", "power_level": 88},
        ],
        "factions": [
            {"name": "Jade Swan Sect", "leader": "Master Wu", "description": "Righteous martial arts sect"},
            {"name": "Crimson Lotus", "leader": "Lady Mei", "description": "Shadowy assassin clan"},
            {"name": "Shaolin Temple", "leader": "Iron Bull", "description": "Monastic order of warrior monks"},
        ],
        "events": [
            {"name": "Tournament of Heaven", "description": "Annual martial arts tournament begins", "chapter": "1", "participants": ["Chen Feng", "Iron Bull"]},
        ],
        "relationships": [
            {"source": "Chen Feng", "target": "Jade Swan Sect", "type": "BELONGS_TO"},
            {"source": "Master Wu", "target": "Jade Swan Sect", "type": "BELONGS_TO"},
            {"source": "Lady Mei", "target": "Crimson Lotus", "type": "BELONGS_TO"},
            {"source": "Iron Bull", "target": "Shaolin Temple", "type": "BELONGS_TO"},
            {"source": "Lady Mei", "target": "Master Wu", "type": "FIGHTS"},
            {"source": "Chen Feng", "target": "Iron Bull", "type": "FIGHTS"},
            {"source": "Chen Feng", "target": "Tournament of Heaven", "type": "APPEARS_IN"},
            {"source": "Iron Bull", "target": "Tournament of Heaven", "type": "APPEARS_IN"},
        ],
    },
}


class Universe(Base):
    """A user's universe."""
    __tablename__ = "universes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("user_accounts.id"), nullable=False, index=True)
    title = Column(String(200), default="My Universe")
    description = Column(Text, default="")
    starter_world_key = Column(String(50), default="")
    world_state_version = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    owner = relationship("UserAccount", backref="universes")


# -- Product: Share Links --


class ShareLink(Base):
    """Shareable universe links."""
    __tablename__ = "share_links"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    universe_id = Column(UUID(as_uuid=True), ForeignKey("universes.id"), nullable=False, index=True)
    code = Column(String(20), unique=True, nullable=False, index=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("user_accounts.id"), nullable=False)
    is_active = Column(Boolean, default=True)
    views = Column(Integer, default=0)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    universe = relationship("Universe")


# -- Product: Analytics --


class AnalyticsEvent(Base):
    """Track user actions for analytics."""
    __tablename__ = "analytics_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("user_accounts.id"), nullable=True, index=True)
    universe_id = Column(UUID(as_uuid=True), ForeignKey("universes.id"), nullable=True, index=True)
    action = Column(String(50), nullable=False, index=True)  # chat, world_tick, share, view_graph, etc.
    detail = Column(JSONB, default=dict)
    ip_address = Column(String(45), default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)


# -- Product: Usage Quotas --


class UsageQuota(Base):
    """Per-user usage tracking for monetization."""
    __tablename__ = "usage_quotas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("user_accounts.id"), nullable=False, index=True)
    period_start = Column(DateTime(timezone=True), nullable=False)
    period_end = Column(DateTime(timezone=True), nullable=False)
    chat_count = Column(Integer, default=0)
    tick_count = Column(Integer, default=0)
    share_count = Column(Integer, default=0)
    api_calls = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class WorldStateSnapshot(Base):
    """Snapshot of WorldState for versioning and rollback."""
    __tablename__ = "world_state_snapshots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version = Column(Integer, nullable=False, index=True)
    data = Column(JSONB, nullable=False)
    parent_version = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


# -- Plan limits --

PLAN_LIMITS = {
    "free": {
        "max_characters": 10,
        "max_factions": 5,
        "max_events": 50,
        "max_relations": 100,
        "chats_per_day": 50,
        "ticks_per_day": 20,
        "shares_per_day": 5,
        "max_memories": 500,
        "persist_world": True,
        "export_enabled": False,
    },
    "pro": {
        "max_characters": 100,
        "max_factions": 50,
        "max_events": 500,
        "max_relations": 1000,
        "chats_per_day": 500,
        "ticks_per_day": 200,
        "shares_per_day": 50,
        "max_memories": 5000,
        "persist_world": True,
        "export_enabled": True,
    },
    "enterprise": {
        "max_characters": -1,  # unlimited
        "max_factions": -1,
        "max_events": -1,
        "max_relations": -1,
        "chats_per_day": -1,
        "ticks_per_day": -1,
        "shares_per_day": -1,
        "max_memories": -1,
        "persist_world": True,
        "export_enabled": True,
    },
}



# -- Canonical ORM Models (Canonical Data Schema) --


class CanonicalCharacter(Base):
    __tablename__ = "canonical_characters"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), unique=True, nullable=False, index=True)
    aliases = Column(Text, default="")
    source_chapter_start = Column(String(20), default="")
    source_chapter_end = Column(String(20), default="")
    description = Column(Text, default="")
    faction = Column(String(100), default="")
    power_level = Column(Integer, default=50)
    morale = Column(Integer, default=50)
    status = Column(String(50), default="idle")
    importance = Column(String(20), default="normal")
    embedding = Column(JSONB, default=list)
    extra = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CanonicalFaction(Base):
    __tablename__ = "canonical_factions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), unique=True, nullable=False, index=True)
    aliases = Column(Text, default="")
    source_chapter_start = Column(String(20), default="")
    source_chapter_end = Column(String(20), default="")
    description = Column(Text, default="")
    leader = Column(String(100), default="")
    faction_type = Column(String(50), default="")
    embedding = Column(JSONB, default=list)
    extra = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CanonicalEvent(Base):
    __tablename__ = "canonical_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, index=True)
    aliases = Column(Text, default="")
    source_chapter_start = Column(String(20), default="")
    source_chapter_end = Column(String(20), default="")
    description = Column(Text, default="")
    participants = Column(JSONB, default=list)
    embedding = Column(JSONB, default=list)
    extra = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CanonicalLocation(Base):
    __tablename__ = "canonical_locations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), unique=True, nullable=False, index=True)
    aliases = Column(Text, default="")
    source_chapter_start = Column(String(20), default="")
    source_chapter_end = Column(String(20), default="")
    description = Column(Text, default="")
    location_type = Column(String(50), default="")
    parent_location = Column(String(100), default="")
    embedding = Column(JSONB, default=list)
    extra = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CanonicalTimeline(Base):
    __tablename__ = "canonical_timelines"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, index=True)
    aliases = Column(Text, default="")
    source_chapter_start = Column(String(20), default="")
    source_chapter_end = Column(String(20), default="")
    description = Column(Text, default="")
    tick_number = Column(Integer, default=0)
    event_references = Column(JSONB, default=list)
    extra = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CanonicalLore(Base):
    __tablename__ = "canonical_lore"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), unique=True, nullable=False, index=True)
    aliases = Column(Text, default="")
    source_chapter_start = Column(String(20), default="")
    source_chapter_end = Column(String(20), default="")
    content = Column(Text, default="")
    category = Column(String(50), default="general")
    tags = Column(JSONB, default=list)
    embedding = Column(JSONB, default=list)
    extra = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CanonicalRelation(Base):
    __tablename__ = "canonical_relations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_entity_type = Column(String(50), nullable=False)
    source_entity_name = Column(String(200), nullable=False, index=True)
    target_entity_type = Column(String(50), nullable=False)
    target_entity_name = Column(String(200), nullable=False, index=True)
    relationship_type = Column(String(50), nullable=False, index=True)
    strength = Column(String(20), default="medium")
    context = Column(Text, default="")
    source_chapter_start = Column(String(20), default="")
    source_chapter_end = Column(String(20), default="")
    extra = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


# -- Neo4j Graph Label Constants --

NODE_LABEL_CHARACTER = "Character"
NODE_LABEL_EVENT = "Event"
NODE_LABEL_FACTION = "Faction"
NODE_LABEL_LOCATION = "Location"
NODE_LABEL_TIMELINE = "Timeline"
NODE_LABEL_LORE = "Lore"

REL_BELONGS_TO = "BELONGS_TO"
REL_FIGHTS = "FIGHTS"
REL_APPEARS_IN = "APPEARS_IN"
REL_LOCATED_AT = "LOCATED_AT"
REL_MENTIONS = "MENTIONS"
REL_PART_OF = "PART_OF"

class AuditLog(Base):
    """Audit log for tracking API access and changes."""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow, index=True)
    user = Column(String(100), default="anonymous")
    action = Column(String(50), nullable=False, index=True)
    resource = Column(String(100), default="")
    resource_id = Column(String(100), default="")
    detail = Column(Text, default="")
    ip_address = Column(String(50), default="")
    success = Column(Boolean, default=True)
