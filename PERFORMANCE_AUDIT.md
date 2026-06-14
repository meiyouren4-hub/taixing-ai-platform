# PERFORMANCE_AUDIT.md — Performance Audit

> Generated: 2026-06-14 | Scope: backend + frontend + database + graph

---

## 🔴 Critical Bottlenecks

### 1. Full State Clone on Every Tick

**Location:** `core/world_engine.py:tick()`

```python
old_state = get_state().clone()  # Deep copies ALL data
new_state = old_state.clone()    # Deep copies AGAIN
```

**Problem:** `WorldState.clone()` calls `to_dict()` → `from_dict()` which serializes and deserializes every character, faction, event, relationship, and timeline entry. With 1,000+ characters, this becomes a multi-second operation.

**Impact:** Each tick takes O(n) for every entity type. Scaling to 10K+ characters will make the tick system unusable.

**Fix:**
- Use copy-on-write or shallow clone for `WorldState`
- Track only changed entities for Neo4j sync instead of full rebuild

---

### 2. Full Neo4j Rebuild on Every Write

**Location:** `core/world_sync.py:sync_to_neo4j()`

```python
session.run("MATCH (n) DETACH DELETE n")  # Deletes EVERYTHING
# Then recreates ALL nodes and relationships
```

**Problem:** Every tick, every character import, every relationship creation triggers a complete deletion and recreation of the entire Neo4j graph.

**Impact:** With 10K nodes, this means 10K DELETE + 10K CREATE operations per tick. Neo4j relationships must be re-indexed each time.

**Fix:**
- Use `MERGE` instead of `DELETE ALL + CREATE ALL`
- Track deltas: only sync changed entities
- Batch Neo4j operations using `UNWIND`

---

### 3. No Connection Pooling for Neo4j

**Location:** `core/db.py`

Neo4j driver is initialized globally but each `get_neo4j()` call creates a new session via `yield` from the generator.

**Problem:** FastAPI's dependency injection system (`Depends(get_neo4j)`) creates sessions on every request but there's no connection reuse strategy or health check for the Neo4j driver.

---

## 🟡 High Impact

### 4. Embedding Cache Per Version (Memory Leak Risk)

**Location:** `core/graphrag.py:_char_emb_cache`, `_evt_emb_cache`

```python
_char_emb_cache: dict[int, dict[str, list[float]]] = {}
_evt_emb_cache: dict[int, dict[str, list[float]]] = {}
```

**Problem:** Every new WorldState version adds a new entry to the cache. Old versions are never evicted. Each embedding is 1536 float32 values (~6KB). With 1000 characters per version and 1000 versions, this cache grows to ~6GB.

**Fix:**
- Add LRU eviction (keep only last N versions)
- Store embeddings in PostgreSQL instead of memory
- Add TTL-based expiry

---

### 5. No Database Index on Frequently Queried Columns

**Location:** `core/models.py`

**Missing indexes:**
- `AnalyticsEvent.created_at` — used for time-range queries
- `CharacterMemory.created_at` — used for "recent memories" queries
- `UsageQuota.user_id + UsageQuota.period_start` — composite used for daily quota lookups
- `ShareLink.code` — indexed (good), but `ShareLink.is_active` missing

---

### 6. Inefficient Memory Retrieval

**Location:** `core/memory_service.py:get_long_term_by_tags()`

```python
all_mems = db.query(...).limit(100).all()  # Loads 100 rows
# Then filters in Python using set operations
```

**Problem:** Loading 100 memories and filtering in Python is inefficient. The database could do this faster with a proper query.

**Fix:** Use SQLAlchemy JSONB operators (`tags.op('?')('keyword')`) to filter at the database level.

---

### 7. N+1 Query Pattern in Frontend Graph Page

**Location:** `frontend/pages/graph.tsx:38-47`

```typescript
const relPromises = chars.slice(0, 15).map((c: any) =>
  fetch("/graph/relations?entity=" + encodeURIComponent(c.name))
);
```

**Problem:** 15 individual HTTP requests to load relationships. Each request hits the backend, queries WorldState, formats result, and sends response. With 100 characters, this becomes 100 sequential API calls.

**Fix:**
- Single `/graph/relations/batch` endpoint taking multiple entity names
- Pre-load all relations at page load time

---

## 🟠 Medium

### 8. Frontend Fetch Without AbortController

**Location:** All frontend pages

Multiple `useEffect` hooks fire HTTP requests without `AbortController`. If the user navigates away, in-flight requests continue and may call `setState` on unmounted components.

---

### 9. No Response Caching

**Location:** All API endpoints

No `Cache-Control`, `ETag`, or `Last-Modified` headers. Every page load re-fetches all data.

---

### 10. No Database Connection Pool Tuning

**Location:** `core/db.py:21`

```python
engine = create_engine(DATABASE_URL, pool_size=10, max_overflow=20)
```

30 concurrent DB connections. For a system with 4 uvicorn workers, this means 7.5 connections per worker. Under load spikes, this pool may exhaust.

---

### 11. Frontend Bundle Size

**Location:** `frontend/package.json`

Only `next`, `react`, `react-dom` as dependencies. Bundle is lean, BUT the `graph.tsx` page includes all force-directed graph logic inline (no Web Worker).

**Impact:** Canvas simulation runs on main thread, blocking UI during animation.

---

### 12. No Database Migration System

**Location:** `core/db.py:init_db()`

```python
def init_db():
    Base.metadata.create_all(bind=engine)
```

Uses `create_all` which only creates new tables — it does NOT handle:
- Column additions
- Column type changes
- Data migrations
- Rollbacks

---

## 🟢 Minor

### 13. Inefficient String Concatenation in `graph_service.py`

`get_graph_context()` builds strings via `lines.append()` + `\n.join()` which is acceptable, but some functions use repeated string concatenation.

### 14. Frontend API Calls Without Error Retry

No retry logic on failed API calls. A transient network error will show blank data.

### 15. Large Inline JSON in `models.py`

`STARTER_WORLDS` is a ~5KB inline JSON dictionary. This data should live in a separate `starter_worlds.json` file to:
- Reduce model import overhead
- Allow hot-reloading worlds without app restart
- Keep models.py focused on schema

---

## Performance Summary

| Bottleneck | Impact | Ease of Fix |
|---|---|---|
| Full clone on tick | 🔴 High | Medium |
| Full Neo4j rebuild | 🔴 High | Hard |
| Embedding cache leak | 🟡 Medium | Easy |
| N+1 graph queries | 🟡 Medium | Easy |
| No query caching | 🟠 Low | Medium |
| No migration system | 🟠 Low | Hard |
