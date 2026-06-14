# TECH_DEBT.md — Technical Debt Audit

> Generated: 2026-06-14 | Scope: backend + frontend + infrastructure

---

## 🔴 Critical

### 1. Duplicated Business Logic: `get_graph_context()`

**Files:** `core/ai_character_service.py:22` and `core/graph_service.py:7`

The exact same `get_graph_context()` function is defined in two different service modules. Both read from WorldState and build identical formatted strings. This means any change to the context format must be made in both places — a maintenance trap.

**Impact:** Bug-prone. If one function is updated and the other is not, chat responses will differ from graph queries.

**Fix:** Extract to a shared helper (e.g., `core/world_helpers.py`) and import it in both services.

---

### 2. Duplicated Inline Imports in `graph_service.py`

**File:** `core/graph_service.py` — 6 functions (`import_character`, `import_event`, `import_faction`, `create_belongs_to`, `create_fights`, `create_appears_in`)

Each function repeats:
```python
from app.core.world_engine import get_state, set_state
from app.core.world_state_store import save_state
from app.core.world_sync import sync_to_neo4j
```

**Impact:** 36 lines of duplicated import code. Violates DRY principle. If the import signature changes, all 6 functions need updating.

**Fix:** Move imports to module level or create a shared `_save_and_sync(state)` helper.

---

### 3. Character Data Duplication (ORM vs Dataclass)

**Files:**
- `core/models.py:21` — `class Character(Base)` (SQLAlchemy ORM)
- `core/world_state.py:12` — `class CharacterData` (dataclass)

Both models represent the same concept with overlapping fields. The ORM models (`Character`, `Event`, `Faction`, `Relation`) in PostgreSQL are **not used by the core system** — all reads go through WorldState. This means the ORM tables are dead weight with no readers.

**Impact:** Confusion about which model to use. Extra DB maintenance overhead. Potential data inconsistency.

**Fix:** Either migrate fully to ORM-only or remove the unused ORM tables.

---

## 🟡 High

### 4. Missing Test Infrastructure

**Finding:** Zero test directories or test files exist anywhere in the project.

**Impact:** No regression safety. No way to verify bug fixes. Breaking changes cannot be caught before deployment.

**What's missing:**
- Unit tests for: WorldState operations, tick determinism, graph queries, memory scoring
- Integration tests for: Neo4j sync, PostgreSQL persistence, chat character
- API tests for: All endpoints
- Frontend tests: None

**Fix:** Add `pytest`, `httpx`, `pytest-asyncio` to requirements. Start with `backend/tests/` covering critical paths.

---

### 5. No Input Validation / Sanitization

**Files:** All API endpoints accept `character_name` and other query params as raw strings with no validation.

**Risk:** Path traversal in graph queries, injection through character names, oversized payload attacks.

**Examples:**
```python
# api/graph.py: NEO4J Cypher queries use f-strings with user-provided names
session.run(f"MATCH (c:Character {name: $name})..." )
```

**Fix:** Add Pydantic models for all API inputs with length constraints, character whitelists, and type validation.

---

### 6. Neo4j Cypher Injection Risk (f-string queries)

**File:** `core/db.py:70-71`, `core/db.py:90`

```python
session.run(f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.name IS UNIQUE")
session.run(f"CREATE (n:{label} $props) RETURN n", props=props)
```

The `label` parameter in `GraphDB.create_node()` is interpolated via f-string. If user input ever flows into `label`, this is a direct Cypher injection vulnerability.

**Severity:** Medium (currently only trusted code calls these, but `GraphDB` is a public class).

---

## 🟠 Medium

### 7. Hardcoded Credentials Across Codebase

**Files:** `.env.development`, `.env.production`, `docker-compose.yml`, `core/db.py`

**Findings:**
- PostgreSQL password: `taixing_secret` (hardcoded in 4 files)
- Neo4j password: `taixing_neo4j` (hardcoded in 4 files)
- Default fallback password in `db.py` line 18 and 52

**Impact:** Anyone with repo access gets database credentials. No secrets rotation mechanism.

**Fix:** Use Docker secrets, Vault, or at minimum random generated passwords on first deploy.

---

### 8. Missing Rate Limiting

**Finding:** No `slowapi`, `ratelimit`, or any throttling mechanism on any endpoint.

**Risk:** A single user can:
- Spam `/chat/character` → run up LLM API costs
- Call `/world/tick` thousands of times → overload DB and Neo4j
- Hit `/onboarding/setup` → fill database with junk users

**Fix:** Add `slowapi` middleware with per-endpoint rate limits.

---

### 9. Nginx Missing Routes

**File:** `nginx.conf`

The `/memory/` and `/onboarding/`, `/universe/`, `/analytics/`, `/usage/`, `/engagement/`, `/plans/` API paths are not proxied by nginx.

**Impact:** These endpoints will not work when deployed behind the reverse proxy.

**Fix:** Add missing location blocks to `nginx.conf`.

---

### 10. LLM API Key Hardcoded Empty

**Files:** `.env.production:19`, `.env.development:19`

```
LLM_API_KEY=
```

**Impact:** The system will crash on first chat attempt because the API key is empty. There's no graceful error handling for missing keys in the LLM calls.

**Fix:** Add startup validation that warns/refuses to start if `LLM_API_KEY` is empty. Provide clear error messages.

---

## 🟢 Minor

### 11. Bare `except Exception` Clauses

**Files:** 13 occurrences across the codebase

**Finding:** All error handlers use `except Exception:` without logging or specific exception types.

**Impact:** Silent failures. Debugging production issues becomes guesswork.

**Fix:** Log exceptions `logger.exception(...)` and prefer specific exception types (`ConnectionError`, `ValueError`, etc.).

---

### 12. Unused Imports in `db.py`

**File:** `core/db.py:5-10`

```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Boolean, DateTime, Float, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
```

These imports are used by `models.py`, not `db.py`. The `db.py` module only needs `create_engine`, `declarative_base`, and `sessionmaker`.

---

### 13. Duplicate `from datetime import` in `world_engine.py`

**File:** `core/world_engine.py:61`

The function `tick()` has a late import:
```python
from datetime import datetime, timezone
```

While the file also has `utcnow()` available from models.py. This import should be at the top of the file.

---

### 14. Dead Code: `search_entities()`

**File:** `core/graph_service.py:29`

The function `def search_entities(query):` is defined but never called anywhere in the codebase. It's a leftover from earlier iterations.

---

### 15. No Logging Infrastructure

**Finding:** Zero `logging.getLogger` or `logger` usage in any backend module. Only `print()` or raw return values.

**Impact:** Production debugging impossible without logs. Cannot trace errors, measure latency, or audit access.

**Fix:** Add structured logging (e.g., `structlog` or standard `logging`) throughout the codebase.

---

### 16. Code Size Warnings

| File | Lines | Issue |
|---|---|---|
| `core/memory_service.py` | 19KB | Single file doing too much |
| `core/product_service.py` | 18KB | Mix of concerns |
| `core/models.py` | 15KB | Models + data + constants mixed |
| `frontend/index.tsx` | 13KB | Dashboard too complex |

---

## Summary

| Severity | Count | Key Actions |
|---|---|---|
| 🔴 Critical | 3 | Fix duplicated logic, deduplicate models |
| 🟡 High | 3 | Add tests, input validation, fix Cypher injection |
| 🟠 Medium | 4 | Hardcoded secrets, rate limiting, nginx routes, LLM key |
| 🟢 Minor | 6 | Bare excepts, unused imports, dead code, logging |
