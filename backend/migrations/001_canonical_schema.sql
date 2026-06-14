-- ============================================================
-- Canonical Data Schema — Raw SQL Migration
-- Target: PostgreSQL 16+
-- ============================================================
-- Extension for UUID generation
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ============================================================
-- 1. CHARACTER
-- ============================================================
CREATE TABLE IF NOT EXISTS canonical_characters (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(200) NOT NULL,
    aliases             TEXT DEFAULT '',
    source_chapter_start VARCHAR(20) DEFAULT '',
    source_chapter_end   VARCHAR(20) DEFAULT '',
    description         TEXT DEFAULT '',
    faction             VARCHAR(100) DEFAULT '',
    power_level         INTEGER DEFAULT 50,
    morale              INTEGER DEFAULT 50,
    status              VARCHAR(50) DEFAULT 'idle',
    importance          VARCHAR(20) DEFAULT 'normal',
    embedding           REAL[],
    extra               JSONB DEFAULT '{}',
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_canonical_characters_name ON canonical_characters(name);
CREATE INDEX IF NOT EXISTS idx_canonical_characters_faction ON canonical_characters(faction);
CREATE INDEX IF NOT EXISTS idx_canonical_characters_chapter ON canonical_characters(source_chapter_start);

-- ============================================================
-- 2. FACTION
-- ============================================================
CREATE TABLE IF NOT EXISTS canonical_factions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(200) NOT NULL,
    aliases             TEXT DEFAULT '',
    source_chapter_start VARCHAR(20) DEFAULT '',
    source_chapter_end   VARCHAR(20) DEFAULT '',
    description         TEXT DEFAULT '',
    leader              VARCHAR(100) DEFAULT '',
    faction_type        VARCHAR(50) DEFAULT '',
    embedding           REAL[],
    extra               JSONB DEFAULT '{}',
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_canonical_factions_name ON canonical_factions(name);

-- ============================================================
-- 3. EVENT
-- ============================================================
CREATE TABLE IF NOT EXISTS canonical_events (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(255) NOT NULL,
    aliases             TEXT DEFAULT '',
    source_chapter_start VARCHAR(20) DEFAULT '',
    source_chapter_end   VARCHAR(20) DEFAULT '',
    description         TEXT DEFAULT '',
    participants        JSONB DEFAULT '[]',
    embedding           REAL[],
    extra               JSONB DEFAULT '{}',
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_canonical_events_name ON canonical_events(name);
CREATE INDEX IF NOT EXISTS idx_canonical_events_chapter ON canonical_events(source_chapter_start);

-- ============================================================
-- 4. LOCATION (NEW)
-- ============================================================
CREATE TABLE IF NOT EXISTS canonical_locations (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(200) NOT NULL,
    aliases             TEXT DEFAULT '',
    source_chapter_start VARCHAR(20) DEFAULT '',
    source_chapter_end   VARCHAR(20) DEFAULT '',
    description         TEXT DEFAULT '',
    location_type       VARCHAR(50) DEFAULT '',
    parent_location     VARCHAR(100) DEFAULT '',
    embedding           REAL[],
    extra               JSONB DEFAULT '{}',
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_canonical_locations_name ON canonical_locations(name);

-- ============================================================
-- 5. TIMELINE (NEW)
-- ============================================================
CREATE TABLE IF NOT EXISTS canonical_timelines (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(255) NOT NULL,
    aliases             TEXT DEFAULT '',
    source_chapter_start VARCHAR(20) DEFAULT '',
    source_chapter_end   VARCHAR(20) DEFAULT '',
    description         TEXT DEFAULT '',
    tick_number         INTEGER DEFAULT 0,
    event_references    JSONB DEFAULT '[]',
    extra               JSONB DEFAULT '{}',
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_canonical_timelines_tick ON canonical_timelines(tick_number);

-- ============================================================
-- 6. LORE (NEW)
-- ============================================================
CREATE TABLE IF NOT EXISTS canonical_lore (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(255) NOT NULL,
    aliases             TEXT DEFAULT '',
    source_chapter_start VARCHAR(20) DEFAULT '',
    source_chapter_end   VARCHAR(20) DEFAULT '',
    content             TEXT DEFAULT '',
    category            VARCHAR(50) DEFAULT 'general',
    tags                JSONB DEFAULT '[]',
    embedding           REAL[],
    extra               JSONB DEFAULT '{}',
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_canonical_lore_name ON canonical_lore(name);
CREATE INDEX IF NOT EXISTS idx_canonical_lore_category ON canonical_lore(category);

-- ============================================================
-- 7. CANONICAL RELATIONS
-- ============================================================
CREATE TABLE IF NOT EXISTS canonical_relations (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_entity_type  VARCHAR(50) NOT NULL,
    source_entity_name  VARCHAR(200) NOT NULL,
    target_entity_type  VARCHAR(50) NOT NULL,
    target_entity_name  VARCHAR(200) NOT NULL,
    relationship_type   VARCHAR(50) NOT NULL,
    strength            VARCHAR(20) DEFAULT 'medium',
    context             TEXT DEFAULT '',
    source_chapter_start VARCHAR(20) DEFAULT '',
    source_chapter_end   VARCHAR(20) DEFAULT '',
    extra               JSONB DEFAULT '{}',
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_canonical_relations_source ON canonical_relations(source_entity_name);
CREATE INDEX IF NOT EXISTS idx_canonical_relations_target ON canonical_relations(target_entity_name);
CREATE INDEX IF NOT EXISTS idx_canonical_relations_type ON canonical_relations(relationship_type);

-- ============================================================
-- TRIGGER: auto-update updated_at
-- ============================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOREACH tbl IN ARRAY ARRAY['canonical_characters', 'canonical_factions', 'canonical_events',
                               'canonical_locations', 'canonical_timelines', 'canonical_lore',
                               'canonical_relations']
    LOOP
        EXECUTE format(
            'CREATE TRIGGER trg_%s_updated_at
             BEFORE UPDATE ON %I
             FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()',
            tbl, tbl
        );
    END LOOP;
END;
$$;

-- ============================================================
-- VIEW: full entity search (for GraphRAG)
-- ============================================================
CREATE OR REPLACE VIEW v_entity_search AS
SELECT id, name, 'Character' AS entity_type, description AS content, source_chapter_start
FROM canonical_characters
UNION ALL
SELECT id, name, 'Faction', description, source_chapter_start
FROM canonical_factions
UNION ALL
SELECT id, name, 'Event', description, source_chapter_start
FROM canonical_events
UNION ALL
SELECT id, name, 'Location', description, source_chapter_start
FROM canonical_locations
UNION ALL
SELECT id, name, 'Timeline', description, source_chapter_start
FROM canonical_timelines
UNION ALL
SELECT id, name, 'Lore', content, source_chapter_start
FROM canonical_lore;

-- ============================================================
-- ROLLBACK (downgrade)
-- ============================================================
-- DROP VIEW IF EXISTS v_entity_search;
-- DROP TRIGGER IF EXISTS trg_canonical_relations_updated_at ON canonical_relations;
-- DROP TRIGGER IF EXISTS trg_canonical_lore_updated_at ON canonical_lore;
-- ... repeat for all tables ...
-- DROP TABLE IF EXISTS canonical_relations CASCADE;
-- DROP TABLE IF EXISTS canonical_lore CASCADE;
-- DROP TABLE IF EXISTS canonical_timelines CASCADE;
-- DROP TABLE IF EXISTS canonical_locations CASCADE;
-- DROP TABLE IF EXISTS canonical_events CASCADE;
-- DROP TABLE IF EXISTS canonical_factions CASCADE;
-- DROP TABLE IF EXISTS canonical_characters CASCADE;
-- DROP FUNCTION IF EXISTS update_updated_at_column;
