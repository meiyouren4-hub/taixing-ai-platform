"""Taixing AI Platform -- FastAPI Application with observability."""
import os, logging
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from app.core.db import init_db, init_neo4j, close_neo4j, engine, neo4j_driver
from app.core.world_engine import ensure_state
from app.core.rate_limit import RateLimitMiddleware
from app.core.security import require_auth
from app.core.observability import get_observability_metrics, get_prometheus_metrics
from app.core.llm_monitor import llm_monitor
from app.api.character import router as character_router
from app.api.event import router as event_router
from app.api.graph import router as graph_router
from app.api.chat import router as chat_router
from app.api.world import router as world_router
from app.api.memory import router as memory_router
from app.api.product import router as product_router
from app.api.ingestion import router as ingestion_router
from app.api.graph_explorer import router as graph_explorer_router
from app.api.auth import router as auth_router
from app.core.backup import backup_all, list_backups
from app.core.audit import log_action

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="Taixing AI Platform", version="1.0.0", docs_url="/docs", redoc_url="/redoc")

cors_origins = os.environ.get("CORS_ORIGINS", "*").split(",")
app.add_middleware(CORSMiddleware, allow_origins=cors_origins, allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"])
app.add_middleware(RateLimitMiddleware)

app.include_router(auth_router)
app.include_router(world_router)
app.include_router(graph_router)
app.include_router(character_router, dependencies=[Depends(require_auth)])
app.include_router(event_router, dependencies=[Depends(require_auth)])
app.include_router(chat_router, dependencies=[Depends(require_auth)])
app.include_router(memory_router, dependencies=[Depends(require_auth)])
app.include_router(product_router)
app.include_router(ingestion_router)
app.include_router(graph_explorer_router)


@app.on_event("startup")
def startup():
    llm_key = os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
    if not llm_key:
        logger.warning("LLM_API_KEY is not set. Chat and GraphRAG features will fail.")
    logger.info("Initializing database..."); init_db()
    logger.info("Initializing Neo4j..."); init_neo4j()
    logger.info("Ensuring WorldState..."); ensure_state()
    logger.info("Startup complete. Taixing AI Platform v1.0.0 ready.")


@app.on_event("shutdown")
def shutdown():
    logger.info("Shutting down Neo4j connection..."); close_neo4j()
    logger.info("Shutdown complete.")


@app.get("/health")
def health():
    llm_ok = bool(os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY", ""))
    return {"status": "ok", "version": "1.0.0", "environment": os.environ.get("ENVIRONMENT", "development"),
        "llm_configured": llm_ok}


@app.get("/health/ready")
def readiness():
    checks = {"database": False, "neo4j": False}
    try:
        with engine.connect() as conn:
            conn.execute(conn.default_schema_name)
            checks["database"] = True
    except Exception as exc:
        logger.warning("Database health check failed: %s", exc)
    try:
        with neo4j_driver.session() as session:
            session.run("RETURN 1")
            checks["neo4j"] = True
    except Exception as exc:
        logger.warning("Neo4j health check failed: %s", exc)
    all_ok = all(checks.values())
    return JSONResponse(content={"status": "ready" if all_ok else "degraded", "checks": checks},
        status_code=200 if all_ok else 503)


@app.get("/metrics")
def metrics():
    return get_observability_metrics()


@app.get("/metrics/prometheus")
def metrics_prometheus():
    return PlainTextResponse(get_prometheus_metrics())


@app.get("/llm/usage")
def llm_usage():
    return llm_monitor.get_stats()


@app.get("/llm/projection")
def llm_projection(days: int = 30):
    return llm_monitor.get_cost_projection(days)


@app.post("/admin/backup")
def run_backup(user: dict = Depends(require_auth)):
    if user.get("role") != "admin":
        return JSONResponse(status_code=403, content={"detail": "Admin only"})
    result = backup_all()
    log_action("backup", user=user.get("sub","admin"), resource="system")
    return result


@app.get("/admin/backups")
def list_backup_history(user: dict = Depends(require_auth)):
    if user.get("role") != "admin":
        return JSONResponse(status_code=403, content={"detail": "Admin only"})
    return {"backups": list_backups()}
