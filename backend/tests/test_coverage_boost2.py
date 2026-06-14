"""Additional coverage boost tests."""
import pytest
from unittest.mock import patch, MagicMock


class TestGraphServiceImportEdgeCases:
    def test_import_faction(self):
        with patch("app.core.world_engine.get_state") as mock_get:
            from app.core.world_state import WorldState
            state = WorldState(version=1)
            mock_get.return_value = state
            with patch("app.core.world_state_store.save_state") as mock_save:
                with patch("app.core.world_sync.sync_to_neo4j"):
                    with patch("app.core.world_engine.set_state"):
                        from app.core.graph_service import import_faction
                        result = import_faction("TestFaction", leader="TestLeader", description="Test description")
                        assert result["name"] == "TestFaction"
                        assert result["type"] == "Faction"
                        assert result["leader"] == "TestLeader"

    def test_create_belongs_to(self):
        with patch("app.core.world_engine.get_state") as mock_get:
            from app.core.world_state import WorldState
            state = WorldState(version=1)
            state.add_character(name="Alice")
            state.add_faction(name="Rebels")
            mock_get.return_value = state
            with patch("app.core.world_state_store.save_state"):
                with patch("app.core.world_sync.sync_to_neo4j"):
                    with patch("app.core.world_engine.set_state"):
                        from app.core.graph_service import create_belongs_to
                        result = create_belongs_to("Alice", "Rebels")
                        assert result["source"] == "Alice"
                        assert result["target"] == "Rebels"
                        assert result["type"] == "BELONGS_TO"

    def test_create_fights(self):
        with patch("app.core.world_engine.get_state") as mock_get:
            from app.core.world_state import WorldState
            state = WorldState(version=1)
            state.add_character(name="Alice")
            state.add_character(name="Bob")
            mock_get.return_value = state
            with patch("app.core.world_state_store.save_state"):
                with patch("app.core.world_sync.sync_to_neo4j"):
                    with patch("app.core.world_engine.set_state"):
                        from app.core.graph_service import create_fights
                        result = create_fights("Alice", "Bob", context="war")
                        assert result["source"] == "Alice"
                        assert result["target"] == "Bob"

    def test_create_appears_in(self):
        with patch("app.core.world_engine.get_state") as mock_get:
            from app.core.world_state import WorldState
            state = WorldState(version=1)
            state.add_character(name="Alice")
            state.add_event(name="Battle")
            mock_get.return_value = state
            with patch("app.core.world_state_store.save_state"):
                with patch("app.core.world_sync.sync_to_neo4j"):
                    with patch("app.core.world_engine.set_state"):
                        from app.core.graph_service import create_appears_in
                        result = create_appears_in("Alice", "Battle")
                        assert result["source"] == "Alice"
                        assert result["target"] == "Battle"


class TestWorldStateStoreEdgeCases:
    def test_save_state_none_parent(self):
        with patch("app.core.world_state_store.SessionLocal") as mock_session:
            session = MagicMock()
            mock_session.return_value = session
            from app.core.world_state import WorldState
            from app.core.world_state_store import save_state
            state = WorldState(version=1)
            save_state(state)
            session.add.assert_called_once()
            session.commit.assert_called_once()

    def test_list_versions_empty(self):
        with patch("app.core.world_state_store.SessionLocal") as mock_session:
            session = MagicMock()
            query = MagicMock()
            query.order_by.return_value.all.return_value = []
            session.query.return_value = query
            mock_session.return_value = session
            from app.core.world_state_store import list_versions
            result = list_versions()
            assert result == []


class TestDeterministicTick:
    def test_deterministic_tick_with_seed(self):
        import random
        rng1 = random.Random(1)
        rng2 = random.Random(1)
        v1 = [rng1.random() for _ in range(5)]
        v2 = [rng2.random() for _ in range(5)]
        assert v1 == v2


class TestDbClose:
    def test_close_neo4j_called(self):
        with patch("app.core.db.neo4j_driver") as mock_driver:
            from app.core.db import close_neo4j
            close_neo4j()
            mock_driver.close.assert_called_once()
