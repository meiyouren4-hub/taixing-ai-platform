# Taixing AI Platform — Production Deployment Guide

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Vercel (Frontend)                                      │
│  next.js → static + serverless                          │
│  https://beta.taixing-ai.com                            │
└────────────────────┬────────────────────────────────────┘
                     │ HTTPS
┌────────────────────▼────────────────────────────────────┐
│  Railway / Render (Backend)                             │
│  FastAPI + uvicorn (4 workers)                          │
│  https://api.taixing-ai.com                             │
└────────────────────┬────────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        ▼            ▼            ▼
  ┌──────────┐ ┌──────────┐ ┌──────────┐
  │  Neon    │ │ Neo4j    │ │ Upstash  │
  │ Postgres │ │ Aura     │ │ Redis    │
  └──────────┘ └──────────┘ └──────────┘
```

## Prerequisites

1. **Vercel account** — [vercel.com](https://vercel.com)
2. **Railway account** — [railway.app](https://railway.app) (or Render)
3. **Neon account** — [neon.tech](https://neon.tech) (PostgreSQL)
4. **Neo4j Aura account** — [console.neo4j.io](https://console.neo4j.io)
5. **Upstash account** — [upstash.com](https://upstash.com) (Redis)
6. **OpenAI API key** — [platform.openai.com](https://platform.openai.com) (or compatible LLM)
7. **GitHub repository** — CI/CD via GitHub Actions

---

## Step 1: Database Provisioning

### Neon PostgreSQL
1. Create a project in Neon: `taixing-db`
2. Copy the connection string (it looks like: `postgresql://user:pass@ep-xxx.us-east-2.aws.neon.tech/taixing?sslmode=require`)
3. Save as `DATABASE_URL` for later

### Neo4j Aura
1. Create a free instance (AuraDB Free, 200k nodes)
2. Region: choose closest to your users (e.g., Singapore/Japan)
3. Save the connection URI, username, and password

### Upstash Redis
1. Create a Redis database: `taixing-cache`
2. Copy the REST URL and password

---

## Step 2: Environment Variables

### Backend (Railway/Render)

| Variable | Value | Source |
|----------|-------|--------|
| `ENVIRONMENT` | `production` | Static |
| `DATABASE_URL` | `postgresql://...` | Neon dashboard |
| `NEO4J_URI` | `neo4j+s://xxx.databases.neo4j.io` | Neo4j Aura dashboard |
| `NEO4J_USER` | `neo4j` | Neo4j Aura dashboard |
| `NEO4J_PASSWORD` | `********` | Neo4j Aura dashboard |
| `JWT_SECRET` | `openssl rand -hex 32` | Generated locally |
| `LLM_API_KEY` | `sk-...` | OpenAI platform |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | OpenAI (or custom) |
| `LLM_MODEL` | `gpt-4o-mini` | Choose your model |
| `CORS_ORIGINS` | `https://beta.taixing-ai.com` | Frontend domain |
| `LOG_LEVEL` | `INFO` | Static |
| `RATE_LIMIT_MAX_REQUESTS` | `200` | Per minute per IP |
| `REDIS_URL` | `rediss://...` | Upstash dashboard |

### Frontend (Vercel)

| Variable | Value |
|----------|-------|
| `NEXT_PUBLIC_API_URL` | `https://api.taixing-ai.com` |

---

## Step 3: Deploy Backend

### Option A: Railway (Recommended)

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# From the project root
railway init
railway link

# Add environment variables (see table above)
railway variables set ENVIRONMENT=production
railway variables set DATABASE_URL=...
# ... repeat for all variables

# Set a custom domain
railway domain -d api.taixing-ai.com

# Deploy
railway up --detach
```

### Option B: Render

1. Push the repo to GitHub
2. In Render Dashboard → "New Web Service" → Connect repo
3. Set:
   - **Root Directory:** `backend`
   - **Runtime:** Docker
   - **Health Check Path:** `/health`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 4`
4. Add all environment variables from table above
5. Add a custom domain: `api.taixing-ai.com`

### Manual Deploy (for testing)

```bash
cd backend

# Build Docker image
docker build -t taixing-backend .

# Run with env vars
docker run -p 8000:8000 \
  -e ENVIRONMENT=production \
  -e DATABASE_URL=postgresql://... \
  -e NEO4J_URI=neo4j+s://... \
  -e NEO4J_USER=neo4j \
  -e NEO4J_PASSWORD=... \
  -e JWT_SECRET=... \
  -e LLM_API_KEY=sk-... \
  -e CORS_ORIGINS=https://beta.taixing-ai.com \
  taixing-backend
```

---

## Step 4: Deploy Frontend

### Via Vercel Dashboard

1. Go to [vercel.com](https://vercel.com) → "Add New Project"
2. Import your GitHub repository
3. Set:
   - **Framework Preset:** Next.js
   - **Root Directory:** `frontend`
   - **Environment Variable:** `NEXT_PUBLIC_API_URL` = `https://api.taixing-ai.com`
4. Deploy (Vercel auto-detects Next.js)
5. Add custom domain: `beta.taixing-ai.com`

### Via Vercel CLI

```bash
cd frontend
npm install -g vercel
vercel login
vercel --prod
```

---

## Step 5: CI/CD Setup

### GitHub Secrets

Add these to GitHub → Settings → Secrets and variables → Actions:

| Secret | Value |
|--------|-------|
| `VERCEL_TOKEN` | Vercel account token |
| `RAILWAY_TOKEN` | Railway account token |
| `DATABASE_URL` | Neon connection string |
| `NEO4J_URI` | Neo4j Aura URI |
| `NEO4J_USER` | `neo4j` |
| `NEO4J_PASSWORD` | Neo4j password |
| `JWT_SECRET` | Generated secret |
| `LLM_API_KEY` | OpenAI API key |
| `RENDER_API_KEY` | (if using Render) |
| `RENDER_SERVICE_ID` | (if using Render) |

### CI/CD Pipeline Structure

```yaml
.github/workflows/
  ├── ci.yml               # Tests + lint + quality
  ├── deploy-frontend.yml   # Vercel deploy on main push
  ├── deploy-backend.yml    # Railway deploy on main push
  └── migrate.yml           # Manual DB migration workflow
```

---

## Step 6: Database Migration Strategy

### Automatic on Deploy

The `deployment/entrypoint.sh` script runs automatically:

1. PostgreSQL migrations: `alembic upgrade head`
2. Neo4j constraints: `001_neo4j_canonical.cypher`
3. Initial data import (if empty)

### Manual Migration

```bash
# Run migrations manually (if entrypoint is disabled)
alembic upgrade head
alembic downgrade -1  # rollback last migration
alembic history       # view migration history
```

### Via GitHub Actions

Trigger the migrate workflow manually:
1. GitHub → Actions → "Database Migration"
2. Select environment (staging/production)
3. Click "Run workflow"

---

## Step 7: Rollback Strategy

### Backend Rollback

```bash
# Railway: deploy previous version
railway rollback

# Render: use the "Rollback" button in dashboard
# Or re-deploy a previous commit
git revert HEAD
git push origin main
```

### Database Rollback

```bash
# PostgreSQL: alembic downgrade
alembic downgrade -1       # rollback one step
alembic downgrade <revision>  # rollback to specific revision

# Neo4j: manually reverse constraints (rarely needed)
# Neo4j schema changes are additive, so rollback is typically just re-deploying old code
```

### Data Rollback

The WorldState supports version-based rollback:

```bash
POST /world/rollback
Body: { "version": 3 }  # rollback to version 3
```

### Full Rollback Procedure

1. **Stop traffic** — Set backend to maintenance mode (health check returns 503)
2. **Rollback database** — `alembic downgrade -1`
3. **Rollback backend** — `railway rollback` or re-deploy previous commit
4. **Rollback frontend** — Vercel dashboard → "Instant Rollback"
5. **Verify** — Check `/health` and `/health/ready` endpoints
6. **Resume traffic** — Remove maintenance mode

---

## Step 8: Verify Deployment

After deployment, verify all endpoints:

```bash
# Health endpoints
curl https://api.taixing-ai.com/health
curl https://api.taixing-ai.com/health/ready

# API documentation
curl https://api.taixing-ai.com/docs

# Frontend
curl https://beta.taixing-ai.com

# Metrics
curl https://api.taixing-ai.com/metrics
curl https://api.taixing-ai.com/metrics/prometheus

# World state (requires auth)
curl -H "Authorization: Bearer <token>" https://api.taixing-ai.com/world/state
```

---

## Step 9: Monitoring

### Built-in Metrics

| Endpoint | Description |
|----------|-------------|
| `GET /metrics` | JSON metrics (request count, latency, errors) |
| `GET /metrics/prometheus` | Prometheus-formatted metrics |
| `GET /llm/usage` | LLM token usage and cost |
| `GET /llm/projection?days=30` | Cost projection |

### Grafana Dashboard

A Grafana dashboard JSON is available at `docs/observability/grafana_dashboard.json`.
Import it into your Grafana instance with Prometheus as data source.

### Uptime Monitoring

Set up [Better Uptime](https://betteruptime.com) or similar:

- Endpoint: `https://api.taixing-ai.com/health`
- Interval: 1 minute
- Alert: Email/Slack/PagerDuty

---

## Step 10: Scaling

| Component | Scaling Strategy |
|-----------|-----------------|
| Frontend | Vercel auto-scales (global edge network) |
| Backend | Railway: increase replicas. Render: scale to higher plan |
| PostgreSQL | Neon: auto-scaling compute + branching for dev |
| Neo4j | Aura: upgrade to Aura Professional for more capacity |
| Redis | Upstash: auto-scales with usage |

---

## Step 11: Backup Strategy

### Automatic Backups

```bash
# Manual backup via API (admin only)
curl -X POST https://api.taixing-ai.com/admin/backup
  -H "Authorization: Bearer <admin-token>"

# List backups
curl https://api.taixing-ai.com/admin/backups
  -H "Authorization: Bearer <admin-token>"
```

### Database Backups

- **Neon:** Built-in point-in-time recovery (7-day retention on free plan)
- **Neo4j Aura:** Built-in daily snapshots (7-day retention)
- **Custom:** Schedule `pg_dump` via cron:

```bash
pg_dump "$DATABASE_URL" | gzip > backups/taixing-$(date +%Y%m%d).sql.gz
```

---

## Costs Estimate (Monthly)

| Service | Plan | Estimated Cost |
|---------|------|---------------:|
| Vercel | Pro | $20/mo |
| Railway | Starter | $5/mo (5$ credit included) |
| Neon | Free | $0 |
| Neo4j Aura | Free | $0 (200k nodes) |
| Upstash | Free | $0 (10k commands/day) |
| OpenAI API | Pay-as-you-go | ~$10-50/mo (usage dependent) |
| **Total** | | **~$35-75/mo** |

---

## Troubleshooting

### Health check fails
```bash
# Check backend logs
railway logs

# Verify database connectivity
python -c "from app.core.db import engine; engine.connect()"

# Verify Neo4j connectivity
python -c "from app.core.db import neo4j_driver; neo4j_driver.verify_connectivity()"
```

### CORS errors
```bash
# Verify CORS_ORIGINS matches frontend domain
echo $CORS_ORIGINS  # should be: https://beta.taixing-ai.com
```

### Migration fails
```bash
# Check alembic version table
python -c "from sqlalchemy import text; from app.core.db import engine; \
  print(engine.connect().execute(text('SELECT version_num FROM alembic_version')).scalar())"

# Force downgrade
alembic downgrade -1
# Fix migration file, then upgrade again
alembic upgrade head
```