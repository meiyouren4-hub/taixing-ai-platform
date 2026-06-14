# SECURITY_AUDIT.md — Security Audit

> Generated: 2026-06-14 | Scope: backend + frontend + infrastructure

---

## 🔴 Critical

### C-1: Hardcoded Database Credentials in Source

**Severity:** Critical | **CVSS v3:** 9.1 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N)

**Location:**
- `backend/app/core/db.py:18` — PostgreSQL default password `taixing_secret`
- `backend/app/core/db.py:52` — Neo4j default password `taixing_neo4j`
- `docker-compose.yml:20` — PostgreSQL password
- `docker-compose.yml:51` — Neo4j auth
- `.env.production` and `.env.development` — both contain plaintext passwords

**Risk:** If an attacker gains access to the repository (public or private), they have valid database credentials. In a production deployment, these default passwords may not be changed.

**Recommendation:**
1. Never hardcode default passwords in source code
2. Use Docker secrets (`/run/secrets/`) for production
3. Generate random passwords on first deploy
4. Remove fallback defaults from `db.py`

---

### C-2: Cypher Injection via f-string Queries

**Severity:** High | **CVSS v3:** 8.1 (AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:N)

**Location:** `backend/app/core/db.py:70-71`, `backend/app/core/db.py:90`

```python
# Line 70 - label comes from parameterized input
session.run(f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.name IS UNIQUE")

# Line 90 - label passed to f-string
result = session.run(f"CREATE (n:{label} $props) RETURN n", props=props)
```

**Risk:** While `props` is parameterized, `label` is interpolated via f-string. If user input can influence the `label` parameter, an attacker can inject arbitrary Cypher commands.

**Recommendation:**
1. Validate `label` against a whitelist of allowed values
2. Never accept label from user input
3. Use Cypher parameters for all runtime values:

```python
session.run("CREATE (n:$label $props)", label=label, props=props)
```

---

### C-3: Missing Authentication / Authorization

**Severity:** High | **CVSS v3:** 7.5 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N)

**Location:** All API endpoints

**Finding:** No authentication middleware exists. Every endpoint is fully open:
- `POST /chat/character` — anyone can chat (costs LLM API credits)
- `POST /world/tick` — anyone can trigger simulation
- `DELETE /memory/clear/{name}` — anyone can delete memories
- `POST /onboarding/setup` — anyone can create accounts

**Risk:** Unlimited resource consumption, data tampering, impersonation.

**Recommendation:**
1. Add API key or JWT-based authentication
2. Use FastAPI middleware for auth checks
3. Add per-user authorization scoping (users can only modify their own data)

---

## 🟡 High

### H-1: No Rate Limiting

**Severity:** High

**Location:** All endpoints

**Risk:** An attacker can:
- Spam `/chat/character` → $10k+ in LLM API costs in minutes
- Spam `/world/tick` → DOS the database
- Spam `/graph/query` → exhaust embedding API quota

**Recommendation:** Add `slowapi` rate limiting middleware with per-endpoint limits.

---

### H-2: Empty LLM API Key with No Validation

**Severity:** High

**Location:** `.env.production:19`, `.env.development:19`

```
LLM_API_KEY=
```

**Risk:** Application starts successfully but crashes on first LLM call with a confusing error. No startup validation warns the operator.

**Recommendation:**
1. Add startup validation that checks `LLM_API_KEY` is set
2. Clear error message on startup: "LLM_API_KEY is not configured"
3. Add a health check for LLM connectivity

---

### H-3: No TLS/HTTPS in Docker Compose

**Severity:** High

**Location:** `docker-compose.yml`, `nginx.conf`

**Finding:** The nginx config only listens on port 80 (HTTP). No HTTPS configuration, no certificate setup, no TLS termination.

**Risk:** All traffic, including API keys and data, is transmitted in plaintext.

**Recommendation:**
1. Add certbot/Let's Encrypt for automatic HTTPS
2. Configure TLS termination at nginx
3. Set HSTS headers
4. Redirect HTTP→HTTPS

---

## 🟠 Medium

### M-1: CORS Wildcard in Production

**Location:** `backend/app/main.py:17`

```python
app.add_middleware(CORSMiddleware, allow_origins=["*"])
```

**Risk:** Any website can make API calls to the backend. While `.env.production` defines `CORS_ORIGINS`, this env var is never actually used in the code.

**Recommendation:**
```python
CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*").split(",")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS)
```

---

### M-2: No Input Validation (All Endpoints)

**Location:** All `api/*.py\) files

**Findings:**
- `character_name` has no length limit
- `message` has no size limit
- No `re` or Pydantic validation on string fields
- Potential XSS via raw HTML stored in memory

**Recommendation:** Use Pydantic models for all request bodies. Strip/escape HTML.

---

### M-3: No CSRF Protection

**Location:** All endpoints

**Risk:** Since there's no auth, CSRF isn't directly exploitable. But when auth is added, it must include CSRF tokens.

---

### M-4: No Session Management

**Location:** `frontend/pages/_app.tsx`

The only "authentication" is localStorage-based username:
```typescript
localStorage.setItem("taixing_username", u.trim());
```

**Risk:** Users can impersonate any username. No session tokens, no expiry.

---

### M-5: Nginx Missing Security Headers

**Location:** `nginx.conf`

Missing:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Content-Security-Policy`
- `Referrer-Policy`
- `Strict-Transport-Security`

---

## 🟢 Low

### L-1: Debug Mode in Docker Compose

**Location:** `docker-compose.dev.yml` and potential `DEBUG=true` in env

Risk of debug endpoints being accidentally exposed in production.

### L-2: No Secrets Rotation

No mechanism to rotate database passwords, API keys, or Neo4j credentials.

### L-3: Container Runs as Root (backend build stage)

The Dockerfile build stage runs as root. The prod stage does create a non-root user, which is good, but the dev stage does not.

### L-4: Frontend Proxy Exposes All Backend Endpoints

`next.config.js` rewrites proxy `/health`, `/characters`, `/events`, `/graph`, `/world`, `/chat` to the backend. Missing paths (`/memory`, `/onboarding`, etc.) may lead to confused deputy scenarios.

---

## Security Score

| Category | Pass | Fail | NA |
|---|---|---|---|
| Authentication | ❌ | 0/7 checks |
| Authorization | ❌ | 0/5 checks |
| Input Validation | ❌ | 1/6 checks |
| Secrets Management | ❌ | 1/5 checks |
| Rate Limiting | ❌ | 0/3 checks |
| HTTPS/TLS | ❌ | 0/4 checks |
| Security Headers | ❌ | 0/5 checks |
| Logging & Monitoring | ❌ | 0/4 checks |

**Overall Security Posture: ⚠️ CRITICAL — Immediate remediation required**
