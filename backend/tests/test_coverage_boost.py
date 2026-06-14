"""Coverage booster tests."""
import pytest
from unittest.mock import patch, MagicMock


class TestDBFunctions:
    def test_get_db_yields_session(self):
        with patch("app.core.db.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value = mock_session

            from app.core.db import get_db
            gen = get_db()
            session = next(gen)
            assert session is mock_session
            # Cleanup
            try:
                next(gen)
            except StopIteration:
                pass
            mock_session.close.assert_called_once()

    def test_init_db_calls_create_all(self):
        with patch("app.core.db.Base.metadata.create_all") as mock_create:
            from app.core.db import init_db
            init_db()
            mock_create.assert_called_once()

    def test_close_neo4j(self):
        with patch("app.core.db.neo4j_driver.close") as mock_close:
            from app.core.db import close_neo4j
            close_neo4j()
            mock_close.assert_called_once()


class TestWorldEngineRollback:
    def test_rollback_nonexistent_version(self):
        with patch("app.core.world_engine.load_version", return_value=None):
            from app.core.world_engine import rollback
            result = rollback(999)
            assert "error" in result

    def test_get_world_state_empty_state(self):
        with patch("app.core.world_engine.load_latest") as mock_load,              patch("app.core.world_engine.list_versions", return_value=[]):
            from app.core.world_state import WorldState
            mock_load.return_value = WorldState(version=0)

            from app.core.world_engine import get_world_state, set_state
            set_state(None)
            result = get_world_state()
            assert result["version"] == 0
            assert result["characters"] == 0


class TestGraphRAGCache:
    def test_hybrid_retrieve_different_queries(self, sample_world_state):
        with patch("app.core.graphrag.get_state", return_value=sample_world_state),              patch("app.core.graphrag.SessionLocal"),              patch("app.core.graphrag._llm_call") as mock_llm,              patch("app.core.embeddings.get_embedding", return_value=[0.1]*1536):
            mock_llm.return_value = "Mock response"
            from app.core.graphrag import hybrid_retrieve
            from app.core.cache import llm_cache
            llm_cache.clear()

            r1 = hybrid_retrieve("query one")
            r2 = hybrid_retrieve("query two")
            assert not r1["cached"]
            assert not r2["cached"]
            assert r1["answer"] is not None
            assert r2["answer"] is not None


class TestGraphServiceEdgeCases:
    def test_list_nodes_unknown_label(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import list_nodes
            result = list_nodes("UnknownLabel")
            assert result == []

    def test_search_nodes_no_match(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import search_nodes
            result = search_nodes("Character", "zzz_nonexistent")
            assert result == []

    def test_get_entity_relations_no_relations(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import get_entity_relations
            result = get_entity_relations("Nonexistent")
            assert result == []


class TestWorldStateCreateEvent:
    def test_add_event_with_participants(self):
        from app.core.world_state import WorldState
        state = WorldState(version=1)
        e = state.add_event(name="Test", participants=["A", "B"])
        assert "A" in e.participants
        assert "B" in e.participants
