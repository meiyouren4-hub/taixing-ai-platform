"""Performance test configuration."""
import os
from pathlib import Path

BASE_URL = os.environ.get("PERF_BASE_URL", "http://localhost:8000")
AUTH_TOKEN = os.environ.get("PERF_AUTH_TOKEN", "tok.test.abc")

CONCURRENCY_LEVELS = {
    "low (100 users)": 100,
    "medium (500 users)": 500,
    "high (1000 users)": 1000,
}

ENDPOINTS = {
    "health": {"method": "GET", "path": "/health", "weight": 5, "category": "api", "target_p95_ms": 500},
    "metrics": {"method": "GET", "path": "/metrics", "weight": 3, "category": "api", "target_p95_ms": 500},
    "world_state": {"method": "GET", "path": "/world/state", "weight": 4, "category": "api", "target_p95_ms": 500},
    "auth_login": {"method": "POST", "path": "/auth/login", "weight": 2, "category": "api",
        "body": {"username": "admin", "password": "admin123"}, "target_p95_ms": 500},
    "starter_worlds": {"method": "GET", "path": "/onboarding/starter-worlds", "weight": 3, "category": "api", "target_p95_ms": 500},
    "plans": {"method": "GET", "path": "/plans", "weight": 3, "category": "api", "target_p95_ms": 500},
    "graph_characters": {"method": "GET", "path": "/graph/characters?q=Lu", "weight": 4, "category": "graph", "target_p95_ms": 1000},
    "graph_events": {"method": "GET", "path": "/graph/events?q=Star", "weight": 3, "category": "graph", "target_p95_ms": 1000},
    "graph_factions": {"method": "GET", "path": "/graph/factions?q=Rebels", "weight": 3, "category": "graph", "target_p95_ms": 1000},
    "graph_relations": {"method": "GET", "path": "/graph/relations/Lu%20Yin", "weight": 2, "category": "graph", "target_p95_ms": 1000},
    "chat_brain": {"method": "GET", "path": "/chat/brain/Lu%20Yin", "weight": 2, "category": "chat", "target_p95_ms": 5000},
    "world_tick": {"method": "POST", "path": "/world/tick", "weight": 1, "category": "api", "target_p95_ms": 1000},
}

TEST_DURATION = int(os.environ.get("PERF_DURATION", "30"))
WARMUP = int(os.environ.get("PERF_WARMUP", "5"))
OUTPUT_DIR = Path("docs/performance")
