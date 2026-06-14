"""Monitoring -- metrics, health, uptime tracking."""
import os, time, logging
from datetime import datetime, timezone
from typing import Optional
from fastapi import Request
from app.core.db import engine, neo4j_driver

logger = logging.getLogger(__name__)

_uptime_start = time.time()
_request_count = 0
_error_count = 0


def record_request(success: bool = True):
    global _request_count, _error_count
    _request_count += 1
    if not success:
        _error_count += 1


def get_metrics() -> dict:
    """Return system metrics for /metrics endpoint."""
    uptime_seconds = int(time.time() - _uptime_start)
    error_rate = round(_error_count / max(_request_count, 1) * 100, 2)
    pg_ok = False
    neo4j_ok = False
    try:
        with engine.connect() as conn:
            conn.execute(conn.default_schema_name)
            pg_ok = True
    except Exception:
        pass
    try:
        with neo4j_driver.session() as session:
            session.run("RETURN 1")
            neo4j_ok = True
    except Exception:
        pass
    return {
        "uptime_seconds": uptime_seconds,
        "uptime_human": f"{uptime_seconds // 3600}h {(uptime_seconds % 3600) // 60}m {uptime_seconds % 60}s",
        "started_at": datetime.fromtimestamp(_uptime_start, tz=timezone.utc).isoformat(),
        "requests_total": _request_count,
        "errors_total": _error_count,
        "error_rate_percent": error_rate,
        "databases": {"postgres": "up" if pg_ok else "down", "neo4j": "up" if neo4j_ok else "down"},
        "environment": os.environ.get("ENVIRONMENT", "development"),
    }


class MetricsMiddleware:
    """FastAPI middleware that tracks request/error counts."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        start = time.time()
        status_code = 200
        async def _send(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)
        try:
            await self.app(scope, receive, _send)
            record_request(success=status_code < 500)
        except Exception:
            record_request(success=False)
            raise
