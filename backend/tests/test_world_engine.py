"""Tests for World Simulation Engine."""
import pytest
from unittest.mock import patch, MagicMock


class TestWorldEngine:
    def test_get_state_returns_worldstate(self, sample_world_state):
        with patch("app.core.world_engine.load_latest", return_value=sample_world_state):
            from app.core.world_engine import get_state, set_state
            set_state(None)  # reset
            state = get_state()
            assert state is not None
            assert hasattr(state, "characters")

    def test_state_persists_in_memory(self, sample_world_state):
        with patch("app.core.world_engine.load_latest", return_value=sample_world_state):
            from app.core.world_engine import get_state, set_state
            set_state(None)
            s1 = get_state()
            s2 = get_state()
            assert s1 is s2  # same object

    def test_ensure_state_creates_if_empty(self):
        from app.core.world_state import WorldState
        empty = WorldState()
        with patch("app.core.world_engine.load_latest", return_value=empty),              patch("app.core.world_engine.save_state") as mock_save,              patch("app.core.world_engine.sync_to_neo4j") as mock_sync:
            from app.core.world_engine import ensure_state, set_state
            set_state(None)
            ensure_state()
            mock_save.assert_called_once()
            mock_sync.assert_called_once()

    def test_ensure_state_skips_if_populated(self, sample_world_state):
        with patch("app.core.world_engine.load_latest", return_value=sample_world_state),              patch("app.core.world_engine.save_state") as mock_save,              patch("app.core.world_engine.sync_to_neo4j") as mock_sync:
            from app.core.world_engine import ensure_state, set_state
            set_state(None)
            ensure_state()
            mock_save.assert_not_called()
            mock_sync.assert_not_called()

    def test_tick_increments_version(self, sample_world_state):
        from app.core.world_state import WorldState
        with patch("app.core.world_engine.load_latest", return_value=sample_world_state),              patch("app.core.world_engine.save_state") as mock_save,              patch("app.core.world_engine.sync_to_neo4j") as mock_sync:
            from app.core.world_engine import tick, set_state
            set_state(None)
            result = tick()
            assert result["tick"] == 2  # version 1 -> 2

    def test_tick_adds_timeline_entry(self, sample_world_state):
        with patch("app.core.world_engine.load_latest", return_value=sample_world_state),              patch("app.core.world_engine.save_state"),              patch("app.core.world_engine.sync_to_neo4j"):
            from app.core.world_engine import tick, set_state
            set_state(None)
            result = tick()
            assert "summary" in result
            assert "event_count" in result

    @patch("app.core.world_engine.delete_all")
    @patch("app.core.world_engine.save_state")
    @patch("app.core.world_engine.sync_to_neo4j")
    def test_reset_creates_fresh_state(self, mock_sync, mock_save, mock_delete):
        from app.core.world_engine import reset, set_state
        set_state(None)
        result = reset()
        assert result["status"] == "reset"
        assert result["version"] == 1

    def test_get_world_state_summary(self, sample_world_state):
        with patch("app.core.world_engine.load_latest", return_value=sample_world_state),              patch("app.core.world_engine.list_versions", return_value=[]):
            from app.core.world_engine import get_world_state, set_state
            set_state(None)
            summary = get_world_state()
            assert summary["characters"] == 2
            assert summary["factions"] == 2
            assert summary["events"] == 1
            assert summary["relationships"] == 3
