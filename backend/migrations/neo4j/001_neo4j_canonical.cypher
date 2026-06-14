// ============================================================
// Neo4j Canonical Schema
// ============================================================
// Labels: Character, Faction, Event, Location, Timeline, Lore
// Relationships: BELONGS_TO, FIGHTS, APPEARS_IN, LOCATED_AT, MENTIONS
// ============================================================

// ---- Constraints ----

// Character
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Character) REQUIRE n.name IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Character) REQUIRE n.id IS UNIQUE;
CREATE INDEX IF NOT EXISTS FOR (n:Character) ON (n.source_chapter_start);
CREATE INDEX IF NOT EXISTS FOR (n:Character) ON (n.faction);

// Faction
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Faction) REQUIRE n.name IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Faction) REQUIRE n.id IS UNIQUE;
CREATE INDEX IF NOT EXISTS FOR (n:Faction) ON (n.leader);

// Event
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Event) REQUIRE n.name IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Event) REQUIRE n.id IS UNIQUE;
CREATE INDEX IF NOT EXISTS FOR (n:Event) ON (n.source_chapter_start);

// Location
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Location) REQUIRE n.name IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Location) REQUIRE n.id IS UNIQUE;
CREATE INDEX IF NOT EXISTS FOR (n:Location) ON (n.location_type);

// Timeline
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Timeline) REQUIRE n.name IS UNIQUE;
CREATE INDEX IF NOT EXISTS FOR (n:Timeline) ON (n.tick_number);

// Lore
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Lore) REQUIRE n.name IS UNIQUE;
CREATE CONSTRAINT IF NOT EXISTS FOR (n:Lore) REQUIRE n.id IS UNIQUE;
CREATE INDEX IF NOT EXISTS FOR (n:Lore) ON (n.category);


// ---- Canonical Relationship Types ----

// BELONGS_TO: Character -> Faction
// FIGHTS: Character -> Character (or Faction -> Faction)
// APPEARS_IN: Entity -> Event
// LOCATED_AT: Entity -> Location
// MENTIONS: Event -> Lore (or Entity -> Lore)
// PART_OF: Entity -> Timeline
// ALLIED_WITH: Faction -> Faction (or Character -> Character)


// ---- Composite Indexes for Query Performance ----

CREATE INDEX IF NOT EXISTS FOR ()-[r:BELONGS_TO]-() ON (r.source_chapter_start);
CREATE INDEX IF NOT EXISTS FOR ()-[r:APPEARS_IN]-() ON (r.source_chapter_start);


// ---- Full-text Search Indexes ----

CREATE FULLTEXT INDEX entity_search IF NOT EXISTS
FOR (n:Character|Faction|Event|Location|Lore)
ON EACH [n.name, n.aliases, n.description];


// ---- Sample queries for reference ----

// Get all characters in a faction:
// MATCH (c:Character)-[:BELONGS_TO]->(f:Faction {name: "Crownlands"}) RETURN c

// Get event chain:
// MATCH (e:Event) WHERE e.source_chapter_start >= "1" AND e.source_chapter_start <= "5"
// RETURN e ORDER BY e.source_chapter_start

// Get full context for a character:
// MATCH (c:Character {name: "Alice"})
// OPTIONAL MATCH (c)-[r]->(n)
// RETURN c, collect(r) as rels, collect(n) as neighbors

// Full-text lore search:
// CALL db.index.fulltext.queryNodes("entity_search", "kingdom battle") YIELD node, score
// RETURN node.name, score ORDER BY score DESC LIMIT 10
