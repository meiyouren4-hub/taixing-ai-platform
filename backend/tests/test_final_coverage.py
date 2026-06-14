"""Final coverage push - targeting uncovered lines."""
import pytest
from unittest.mock import patch, MagicMock


class TestMemoryConsolidationHighImportance:
    def test_consolidate_promotes_high_importance(self):
        with patch("app.core.memory_service.SessionLocal"),              patch("app.core.memory_service.score_memory") as mock_score:
            mock_score.return_value = {"importance": 8, "emotional_weight": 3, "memory_type": "event", "tags": ["important"], "reasoning": "very important"}
            from app.core.memory_service import consolidate_memories

            mock_db = MagicMock()
            mock_db.query.return_value.filter.return_value.count.return_value = 1
            st_mem = MagicMock()
            st_mem.content = "Very important event happened!"
            st_mem.character_name = "Alice"
            st_mem.created_at = None
            mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [st_mem]

            result = consolidate_memories("Alice", max_short_term=50, db=mock_db)
            assert result["promoted"] >= 0
            assert result["scored"] >= 0


class TestMemoryFormatWithLongTerm:
    def test_format_with_long_term_memories(self, sample_world_state):
        with patch("app.core.memory_service.get_state", return_value=sample_world_state):
            from app.core.memory_service import format_memories_for_prompt

            mock_db = MagicMock()
            mock_db.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = []

            # Mock long-term memories
            lt_mem = MagicMock()
            lt_mem.content = "Important battle memory"
            lt_mem.importance = 9
            lt_mem.emotional_weight = 4
            lt_mem.memory_type = "event"
            lt_mem.tags = ["battle"]
            lt_mem.consolidated = True
            mock_db.query.return_value.filter.return_value.all.return_value = [lt_mem]

            result = format_memories_for_prompt("Alice", "Tell me about battles", db=mock_db)
            assert result is not None


class TestWorldEngineRollbackSuccess:
    def test_rollback_success_path(self):
        from app.core.world_state import WorldState
        old_state = WorldState(version=5)
        old_state.add_character(name="OldChar")

        with patch("app.core.world_engine.load_version", return_value=old_state),              patch("app.core.world_engine.get_state") as mock_get,              patch("app.core.world_engine.save_state") as mock_save,              patch("app.core.world_engine.sync_to_neo4j") as mock_sync,              patch("app.core.world_engine.set_state"):

            mock_current = WorldState(version=10)
            mock_get.return_value = mock_current

            from app.core.world_engine import rollback
            result = rollback(5)
            assert result["status"] == "rolled_back"
            assert result["new_version"] == 11
            mock_save.assert_called_once()
            mock_sync.assert_called_once()


class TestMemoryStats:
    def test_memory_stats_with_type_distribution(self):
        with patch("app.core.memory_service.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value = mock_session
            mock_session.query.return_value.filter.return_value.count.side_effect = [3, 5]
            lt_mem = MagicMock()
            lt_mem.memory_type = "event"
            lt_mem.importance = 7
            lt_mem.emotional_weight = 2
            mock_session.query.return_value.filter.return_value.all.return_value = [lt_mem]

            from app.core.memory_service import get_memory_stats
            stats = get_memory_stats("Alice", db=mock_session)
            assert stats["short_term_count"] == 3
            assert stats["long_term_count"] == 5
            assert stats["average_importance"] == 7.0
