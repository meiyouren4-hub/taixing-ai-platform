-- PostgreSQL Schema — Taixing AI Platform
-- Auto-generated from SQLAlchemy models

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Characters
CREATE TABLE IF NOT EXISTS characters (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) UNIQUE NOT NULL,
    aliases TEXT DEFAULT '',
    faction VARCHAR(100) DEFAULT '',
    first_appearance VARCHAR(50) DEFAULT '',
    importance VARCHAR(20) DEFAULT 'normal',
    description TEXT DEFAULT '',
    extra JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_characters_name ON characters(name);

-- Events
CREATE TABLE IF NOT EXISTS events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    description TEXT DEFAULT '',
    start_chapter VARCHAR(20) DEFAULT '',
    end_chapter VARCHAR(20) DEFAULT '',
    participants TEXT DEFAULT '',
    extra JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_events_name ON events(name);

-- Factions
CREATE TABLE IF NOT EXISTS factions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) UNIQUE NOT NULL,
    type VARCHAR(50) DEFAULT '',
    leader VARCHAR(100) DEFAULT '',
    description TEXT DEFAULT '',
    extra JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_factions_name ON factions(name);

-- Relations
CREATE TABLE IF NOT EXISTS relations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source VARCHAR(100) NOT NULL,
    target VARCHAR(100) NOT NULL,
    type VARCHAR(50) NOT NULL,
    strength VARCHAR(20) DEFAULT 'medium',
    extra JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_relations_source ON relations(source);
CREATE INDEX IF NOT EXISTS idx_relations_target ON relations(target);

-- Character Memories
CREATE TABLE IF NOT EXISTS character_memories (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    character_name VARCHAR(100) NOT NULL,
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_memories_character ON character_memories(character_name);

-- Long-term Memories
CREATE TABLE IF NOT EXISTS character_long_term_memories (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    character_name VARCHAR(100) NOT NULL,
    content TEXT NOT NULL,
    importance INTEGER DEFAULT 5,
    emotional_weight INTEGER DEFAULT 0,
    memory_type VARCHAR(50) DEFAULT 'event',
    tags JSONB DEFAULT '[]',
    source VARCHAR(50) DEFAULT 'chat',
    consolidated BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_accessed_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ltm_character ON character_long_term_memories(character_name);
CREATE INDEX IF NOT EXISTS idx_ltm_importance ON character_long_term_memories(importance DESC);

-- User Accounts
CREATE TABLE IF NOT EXISTS user_accounts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username VARCHAR(100) UNIQUE NOT NULL,
    display_name VARCHAR(200) DEFAULT '',
    plan VARCHAR(20) DEFAULT 'free',
    onboarding_completed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_active_at TIMESTAMPTZ DEFAULT NOW(),
    extra JSONB DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_users_username ON user_accounts(username);

-- Canonical entities
CREATE TABLE IF NOT EXISTS canonical_characters (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(200) UNIQUE NOT NULL,
    aliases TEXT DEFAULT '',
    source_chapter_start VARCHAR(20) DEFAULT '',
    source_chapter_end VARCHAR(20) DEFAULT '',
    faction VARCHAR(100) DEFAULT '',
    description TEXT DEFAULT '',
    power_level INTEGER DEFAULT 50,
    morale INTEGER DEFAULT 50,
    status VARCHAR(50) DEFAULT 'idle',
    importance VARCHAR(20) DEFAULT 'normal',
    embedding JSONB DEFAULT '[]',
    extra JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS canonical_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    aliases TEXT DEFAULT '',
    source_chapter_start VARCHAR(20) DEFAULT '',
    source_chapter_end VARCHAR(20) DEFAULT '',
    description TEXT DEFAULT '',
    participants JSONB DEFAULT '[]',
    embedding JSONB DEFAULT '[]',
    extra JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS canonical_locations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(200) UNIQUE NOT NULL,
    aliases TEXT DEFAULT '',
    source_chapter_start VARCHAR(20) DEFAULT '',
    source_chapter_end VARCHAR(20) DEFAULT '',
    description TEXT DEFAULT '',
    location_type VARCHAR(50) DEFAULT '',
    parent_location VARCHAR(100) DEFAULT '',
    embedding JSONB DEFAULT '[]',
    extra JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS canonical_lore (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) UNIQUE NOT NULL,
    aliases TEXT DEFAULT '',
    source_chapter_start VARCHAR(20) DEFAULT '',
    source_chapter_end VARCHAR(20) DEFAULT '',
    content TEXT DEFAULT '',
    category VARCHAR(50) DEFAULT 'general',
    tags JSONB DEFAULT '[]',
    embedding JSONB DEFAULT '[]',
    extra JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS canonical_relations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_entity_type VARCHAR(50) NOT NULL,
    source_entity_name VARCHAR(200) NOT NULL,
    target_entity_type VARCHAR(50) NOT NULL,
    target_entity_name VARCHAR(200) NOT NULL,
    relationship_type VARCHAR(50) NOT NULL,
    strength VARCHAR(20) DEFAULT 'medium',
    context TEXT DEFAULT '',
    source_chapter_start VARCHAR(20) DEFAULT '',
    source_chapter_end VARCHAR(20) DEFAULT '',
    extra JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_canon_rels_source ON canonical_relations(source_entity_name);
CREATE INDEX IF NOT EXISTS idx_canon_rels_target ON canonical_relations(target_entity_name);
CREATE INDEX IF NOT EXISTS idx_canon_rels_type ON canonical_relations(relationship_type);
