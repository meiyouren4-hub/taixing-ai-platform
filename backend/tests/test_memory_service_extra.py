"""Additional tests for Memory Service - consolidation, formatting, stats."""
import pytest
from unittest.mock import patch, MagicMock, PropertyMock


class TestMemoryConsolidation:
    def test_consolidate_empty_character(self):
        with patch("app.core.memory_service.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value = mock_session
            mock_session.query.return_value.filter.return_value.count.return_value = 0
            mock_session.query.return_value.filter.return_value.order_by.return_value.all.return_value = []
            mock_session.query.return_value.filter.return_value.all.return_value = []

            from app.core.memory_service import consolidate_memories
            result = consolidate_memories("Alice", max_short_term=50, db=mock_session)
            assert result["short_term_before"] == 0

    def test_consolidate_skips_low_importance(self):
        with patch("app.core.memory_service.SessionLocal"),              patch("app.core.memory_service.score_memory") as mock_score:
            mock_score.return_value = {"importance": 3, "emotional_weight": 0, "memory_type": "conversation", "tags": ["hi"], "reasoning": "test"}
            from app.core.memory_service import consolidate_memories

            mock_db = MagicMock()
            mock_db.query.return_value.filter.return_value.count.return_value = 1
            # Short term memory mock
            st_mem = MagicMock()
            st_mem.content = "Hello, how are you?"
            st_mem.character_name = "Alice"
            st_mem.created_at = None
            mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [st_mem]

            result = consolidate_memories("Alice", max_short_term=50, db=mock_db)
            assert result["promoted"] == 0  # importance 3 < 6

    def test_get_all_memory_stats(self):
        with patch("app.core.memory_service.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value = mock_session
            mock_session.query.return_value.distinct.return_value.all.side_effect = [
                [("Alice",), ("Bob",)],  # CharacterMemory names
                [("Alice",)],  # CharacterLongTermMemory names
            ]
            mock_session.query.return_value.filter.return_value.count.return_value = 0
            mock_session.query.return_value.filter.return_value.all.return_value = []

            from app.core.memory_service import get_all_memory_stats
            result = get_all_memory_stats()
            assert len(result) >= 1


class TestMemoryFormatting:
    def test_format_memories_with_short_term_only(self, sample_world_state):
        with patch("app.core.memory_service.get_state", return_value=sample_world_state),              patch("app.core.memory_service.SessionLocal"):
            from app.core.memory_service import format_memories_for_prompt

            mock_db = MagicMock()
            mock_db.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = []
            mock_db.query.return_value.filter.return_value.all.return_value = []

            result = format_memories_for_prompt("Alice", "Hello", db=mock_db)
            assert result is not None
            assert isinstance(result, str)
