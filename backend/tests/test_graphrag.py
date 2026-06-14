"""Tests for GraphRAG hybrid retrieval."""
import pytest
from unittest.mock import patch, MagicMock


class TestGraphRAG:
    def test_hybrid_retrieve_structure(self, sample_world_state, mock_llm, mock_embedding):
        with patch("app.core.graphrag.get_state", return_value=sample_world_state),              patch("app.core.graphrag.SessionLocal"):
            from app.core.graphrag import hybrid_retrieve
            result = hybrid_retrieve("Alice")
            assert "query" in result
            assert "answer" in result
            assert "context" in result
            assert "structured" in result
            assert "vector" in result
            assert "memory" in result
            assert "cached" in result
            assert result["query"] == "Alice"

    def test_hybrid_retrieve_no_results(self, sample_world_state, mock_llm, mock_embedding):
        with patch("app.core.graphrag.get_state", return_value=sample_world_state),              patch("app.core.graphrag.SessionLocal"):
            from app.core.graphrag import hybrid_retrieve
            result = hybrid_retrieve("zzz_nonexistent")
            assert result["query"] == "zzz_nonexistent"
            # Should still return an answer even with no context
            assert result["answer"] is not None

    def test_hybrid_retrieve_caching(self, sample_world_state, mock_llm, mock_embedding):
        with patch("app.core.graphrag.get_state", return_value=sample_world_state),              patch("app.core.graphrag.SessionLocal"):
            from app.core.graphrag import hybrid_retrieve
            from app.core.cache import llm_cache
            llm_cache.clear()

            result1 = hybrid_retrieve("test query")
            assert result1["cached"] is False

            result2 = hybrid_retrieve("test query")
            assert result2["cached"] is True

    def test_refresh_embeddings(self, sample_world_state, mock_embedding):
        with patch("app.core.graphrag.get_state", return_value=sample_world_state):
            from app.core.graphrag import refresh_embeddings
            result = refresh_embeddings()
            assert "characters" in result
            assert "events" in result

    def test_structured_context(self, sample_world_state):
        with patch("app.core.graphrag.get_state", return_value=sample_world_state):
            from app.core.graphrag import _get_structured_context
            ctx = _get_structured_context(sample_world_state, "Alice")
            assert "Alice" in ctx
            assert "Characters" in ctx

    def test_vector_context(self, sample_world_state, mock_embedding):
        with patch("app.core.graphrag.get_state", return_value=sample_world_state):
            from app.core.graphrag import _get_vector_context
            ctx = _get_vector_context(sample_world_state, "Alice")
            # May be empty since embeddings are mocked with random values
            assert ctx is not None
