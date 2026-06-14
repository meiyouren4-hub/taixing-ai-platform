"""Tests for Memory Service."""
import pytest
from unittest.mock import patch, MagicMock


class TestMemoryService:
    def test_score_memory_returns_valid_scores(self):
        with patch("app.core.memory_service._llm_score") as mock_score:
            mock_score.return_value = {
                "importance": 8, "emotional_weight": 3,
                "memory_type": "event", "tags": ["battle", "victory"],
                "reasoning": "significant battle event",
            }
            from app.core.memory_service import score_memory
            result = score_memory("A great battle was won!")
            assert result["importance"] == 8
            assert result["emotional_weight"] == 3
            assert result["memory_type"] == "event"

    def test_score_memory_fallback_on_error(self):
        with patch("app.core.memory_service._llm_score", side_effect=Exception("API down")):
            from app.core.memory_service import score_memory
            result = score_memory("test content")
            assert result["importance"] == 5  # fallback

    def test_long_term_memory_creation(self):
        from app.core.memory_service import save_long_term
        mock_session = MagicMock()
        mem = save_long_term("Alice", "Important memory", importance=9, emotional_weight=4, db=mock_session)
        assert mem is not None
        mock_session.add.assert_called()

    def test_retrieve_memories_for_chat(self, sample_world_state):
        """Test that retrieval returns expected structure with no real DB."""
        with patch("app.core.memory_service.get_state", return_value=sample_world_state),              patch("app.core.memory_service.SessionLocal"):
            from app.core.memory_service import retrieve_memories_for_chat

            mock_db = MagicMock()
            # Mock all query chains to return empty lists
            mock_db.query.return_value.filter.return_value.all.return_value = []
            mock_db.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = []

            result = retrieve_memories_for_chat("Alice", "Hello", db=mock_db)
            assert "short_term" in result
            assert "long_term" in result
            assert "emotional_context" in result

    def test_get_memory_stats(self):
        with patch("app.core.memory_service.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session
            mock_db.return_value.__exit__.return_value = None
            mock_session.query.return_value.filter.return_value.count.return_value = 5
            mock_session.query.return_value.filter.return_value.all.return_value = []

            from app.core.memory_service import get_memory_stats
            stats = get_memory_stats("Alice", db=mock_session)
            assert stats["character"] == "Alice"
            assert stats["short_term_count"] == 5
