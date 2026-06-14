"""Tests for WorldSync - Neo4j sync operations."""
from unittest.mock import patch, MagicMock


class TestWorldSync:
    def test_sync_to_neo4j_empty_state(self, sample_world_state):
        """Verify sync_to_neo4j iterates over state and creates nodes."""
        from app.core.world_sync import sync_to_neo4j
        mock_gen = MagicMock()
        mock_session = mock_gen.__enter__.return_value

        # Patch get_neo4j which returns a generator yielding session
        from app.core.world_sync import sync_to_neo4j as sync_fn
        with patch("app.core.world_sync.get_neo4j", return_value=mock_gen):
            stats = sync_fn(sample_world_state)
            assert stats["nodes"] >= 4  # 2 characters + 2 factions + 1 event
            assert stats["rels"] >= 3  # 3 relationships
            # Verify session.run was called multiple times
            assert mock_session.run.call_count > 0

    def test_sync_from_neo4j_empty(self):
        """Test sync_from_neo4j returns empty WorldState when no data."""
        from app.core.world_sync import sync_from_neo4j
        mock_gen = MagicMock()
        mock_session = mock_gen.__enter__.return_value
        mock_session.run.return_value = iter([])  # Empty results

        with patch("app.core.world_sync.get_neo4j", return_value=mock_gen):
            from app.core.world_state import WorldState
            state = sync_from_neo4j()
            assert isinstance(state, WorldState)
            assert len(state.characters) == 0
            assert len(state.factions) == 0
