"""Test fixtures and configuration — patching MUST happen before any app imports."""
import os, sys

os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("POSTGRES_USER", "test")
os.environ.setdefault("POSTGRES_PASSWORD", "test_pass")
os.environ.setdefault("POSTGRES_DB", "test")
os.environ.setdefault("POSTGRES_HOST", "localhost")
os.environ.setdefault("POSTGRES_PORT", "15432")
os.environ.setdefault("NEO4J_URI", "bolt://localhost:17687")
os.environ.setdefault("NEO4J_USER", "neo4j")
os.environ.setdefault("NEO4J_PASSWORD", "test_pass")
os.environ.setdefault("LLM_API_KEY", "test-key")
os.environ.setdefault("LLM_MODEL", "test-model")
os.environ.setdefault("LOG_LEVEL", "CRITICAL")

# Patch at module level BEFORE any app.core.db import
from unittest.mock import MagicMock, patch
_mock_engine = MagicMock()
_mock_engine.connect.return_value.__enter__.return_value = MagicMock()
patcher1 = patch("sqlalchemy.create_engine", return_value=_mock_engine)
patcher1.start()

_mock_driver = MagicMock()
_mock_driver.session.return_value.__enter__.return_value = MagicMock()
patcher2 = patch("neo4j.GraphDatabase.driver", return_value=_mock_driver)
patcher2.start()

import pytest


@pytest.fixture
def sample_world_state():
    from app.core.world_state import WorldState
    state = WorldState(version=1)
    state.add_character(name="Alice", faction="Rebels", description="A brave fighter", power_level=70, morale=60)
    state.add_character(name="Bob", faction="Empire", description="A cunning strategist", power_level=80, morale=50)
    state.add_faction(name="Rebels", leader="Alice", description="Freedom fighters")
    state.add_faction(name="Empire", leader="Bob", description="Authoritarian regime")
    state.add_event(name="Battle of Dawn", description="The first clash", chapter="1", participants=["Alice", "Bob"])
    state.add_relation(source="Alice", target="Rebels", type="BELONGS_TO")
    state.add_relation(source="Bob", target="Empire", type="BELONGS_TO")
    state.add_relation(source="Alice", target="Bob", type="FIGHTS", context="war")
    return state


@pytest.fixture
def mock_llm():
    with patch("app.core.graphrag._llm_call") as mock:
        mock.return_value = "Mock LLM response"
        yield mock

@pytest.fixture
def mock_embedding():
    with patch("app.core.embeddings.get_embedding") as mock:
        mock.return_value = [0.1] * 1536
        yield mock

@pytest.fixture
def mock_db_session():
    session = MagicMock()
    yield session
