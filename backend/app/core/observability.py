"""Observability Hub — enhanced metrics, DB health, per-endpoint latency."""
import os, time, logging
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from typing import Optional

from app.core.db import engine, neo4j_driver
from app.core.llm_monitor import llm_monitor

logger = logging.getLogger(__name__)

_uptime_start = time.time()
_request_count = 0
_error_count = 0
_endpoint_latencies: dict[str, list[float]] = defaultdict(list)
_db_query_count = 0
_db_query_errors = 0
_neo4j_query_count = 0
_neo4j_query_errors = 0


# ================================================================
# Request tracking
# ================================================================

def record_request(
    endpoint: str = "",
    latency_ms: float = 0.0,
    status: int = 200,
    success: bool = True,
):
    global _request_count, _error_count
    _request_count += 1
    if not success:
        _error_count += 1
    if endpoint and latency_ms > 0:
        _endpoint_latencies[endpoint].append(latency_ms)
        # Keep last 1000 per endpoint
        if len(_endpoint_latencies[endpoint]) > 1000:
            _endpoint_latencies[endpoint] = _endpoint_latencies[endpoint][-1000:]


def record_db_query(success: bool = True):
    global _db_query_count, _db_query_errors
    _db_query_count += 1
    if not success:
        _db_query_errors += 1


def record_neo4j_query(success: bool = True):
    global _neo4j_query_count, _neo4j_query_errors
    _neo4j_query_count += 1
    if not success:
        _neo4j_query_errors += 1


# ================================================================
# Stats helpers
# ================================================================

def _percentile(data: list[float], p: float) -> float:
    if not data:
        return 0.0
    sorted_data = sorted(data)
    idx = int(len(sorted_data) * p / 100)
    return round(sorted_data[min(idx, len(sorted_data) - 1)], 2)


def _check_postgres() -> dict:
    try:
        start = time.monotonic()
        with engine.connect() as conn:
            conn.execute(conn.default_schema_name)
        latency = (time.monotonic() - start) * 1000
        record_db_query(success=True)
        return {"status": "up", "latency_ms": round(latency, 2)}
    except Exception as exc:
        record_db_query(success=False)
        return {"status": "down", "error": str(exc)[:100]}


def _check_neo4j() -> dict:
    try:
        start = time.monotonic()
        with neo4j_driver.session() as session:
            session.run("RETURN 1")
        latency = (time.monotonic() - start) * 1000
        record_neo4j_query(success=True)
        return {"status": "up", "latency_ms": round(latency, 2)}
    except Exception as exc:
        record_neo4j_query(success=False)
        return {"status": "down", "error": str(exc)[:100]}


# ================================================================
# Main metrics endpoint
# ================================================================

def get_observability_metrics() -> dict:
    """Comprehensive observability metrics."""
    uptime_seconds = int(time.time() - _uptime_start)
    error_rate = round(_error_count / max(_request_count, 1) * 100, 2)

    # Per-endpoint latency breakdown
    endpoint_stats = {}
    for ep, lats in _endpoint_latencies.items():
        endpoint_stats[ep] = {
            "count": len(lats),
            "avg_ms": round(sum(lats) / len(lats), 2),
            "p50_ms": _percentile(lats, 50),
            "p95_ms": _percentile(lats, 95),
            "p99_ms": _percentile(lats, 99),
            "max_ms": round(max(lats), 2),
        }

    # Database health
    pg = _check_postgres()
    neo4j = _check_neo4j()

    return {
        "application": {
            "uptime_seconds": uptime_seconds,
            "uptime_human": (
                f"{uptime_seconds // 3600}h "
                f"{(uptime_seconds % 3600) // 60}m "
                f"{uptime_seconds % 60}s"
            ),
            "started_at": datetime.fromtimestamp(_uptime_start, tz=timezone.utc).isoformat(),
            "environment": os.environ.get("ENVIRONMENT", "development"),
            "version": "1.0.0",
        },
        "http": {
            "requests_total": _request_count,
            "errors_total": _error_count,
            "error_rate_percent": error_rate,
            "endpoints": endpoint_stats,
        },
        "database": {
            "postgres": pg,
            "postgres_queries_total": _db_query_count,
            "postgres_query_errors": _db_query_errors,
            "neo4j": neo4j,
            "neo4j_queries_total": _neo4j_query_count,
            "neo4j_query_errors": _neo4j_query_errors,
        },
        "llm": llm_monitor.get_stats(),
    }


# ================================================================
# Prometheus-style text format
# ================================================================

def get_prometheus_metrics() -> str:
    """Return Prometheus-compatible text metrics."""
    metrics = get_observability_metrics()
    lines = [
        "# HELP taixing_uptime_seconds System uptime in seconds",
        "# TYPE taixing_uptime_seconds gauge",
        f"taixing_uptime_seconds {metrics['application']['uptime_seconds']}",
        "",
        "# HELP taixing_http_requests_total Total HTTP requests",
        "# TYPE taixing_http_requests_total counter",
        f"taixing_http_requests_total {metrics['http']['requests_total']}",
        "",
        "# HELP taixing_http_errors_total Total HTTP errors",
        "# TYPE taixing_http_errors_total counter",
        f"taixing_http_errors_total {metrics['http']['errors_total']}",
        "",
        "# HELP taixing_http_error_rate_percent Error rate percentage",
        "# TYPE taixing_http_error_rate_percent gauge",
        f'taixing_http_error_rate_percent {metrics["http"]["error_rate_percent"]}',
        "",
        "# HELP taixing_db_postgres_status PostgreSQL status (1=up, 0=down)",
        "# TYPE taixing_db_postgres_status gauge",
        f"taixing_db_postgres_status {'1' if metrics['database']['postgres']['status'] == 'up' else '0'}",
        "",
        "# HELP taixing_db_neo4j_status Neo4j status (1=up, 0=down)",
        "# TYPE taixing_db_neo4j_status gauge",
        f"taixing_db_neo4j_status {'1' if metrics['database']['neo4j']['status'] == 'up' else '0'}",
        "",
        "# HELP taixing_llm_total_calls Total LLM API calls",
        "# TYPE taixing_llm_total_calls counter",
        f"taixing_llm_total_calls {metrics['llm']['total_calls']}",
        "",
        "# HELP taixing_llm_total_tokens Total tokens consumed",
        "# TYPE taixing_llm_total_tokens counter",
        f"taixing_llm_total_tokens {metrics['llm']['total_tokens']}",
        "",
        "# HELP taixing_llm_total_cost_usd Total LLM cost in USD",
        "# TYPE taixing_llm_total_cost_usd counter",
        f"taixing_llm_total_cost_usd {metrics['llm']['total_cost_usd']}",
        "",
    ]
    # Per-endpoint latency metrics
    for ep, stats in metrics["http"]["endpoints"].items():
        safe_ep = ep.replace("/", "_").replace("{", "").replace("}", "")
        lines.append(f'# HELP taixing_endpoint_latency_ms Latency for {ep}')
        lines.append(f'# TYPE taixing_endpoint_latency_ms gauge')
        lines.append(f'taixing_endpoint_latency_ms{{endpoint="{ep}",percentile="p95"}} {stats["p95_ms"]}')
        lines.append(f'taixing_endpoint_latency_ms{{endpoint="{ep}",percentile="p99"}} {stats["p99_ms"]}')
        lines.append("")
    return "\n".join(lines)
