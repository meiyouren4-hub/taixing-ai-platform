"""Tests for Embedding service."""
import pytest
from unittest.mock import patch


class TestEmbeddings:
    def test_cosine_similarity_identical(self):
        from app.core.embeddings import cosine_similarity
        v = [1.0, 0.0, 0.0]
        assert abs(cosine_similarity(v, v) - 1.0) < 0.001

    def test_cosine_similarity_orthogonal(self):
        from app.core.embeddings import cosine_similarity
        v1 = [1.0, 0.0]
        v2 = [0.0, 1.0]
        assert abs(cosine_similarity(v1, v2)) < 0.001

    def test_cosine_similarity_zero_vector(self):
        from app.core.embeddings import cosine_similarity
        assert cosine_similarity([], []) == 0.0
        assert cosine_similarity([0.0, 0.0], [1.0, 0.0]) == 0.0

    def test_search_similar_empty(self):
        from app.core.embeddings import search_similar
        with patch("app.core.embeddings.get_embedding", return_value=[1.0, 0.0]):
            results = search_similar("test", {})
            assert results == []

    def test_search_similar_returns_sorted(self):
        from app.core.embeddings import search_similar
        embs = {
            "item1": [1.0, 0.0],
            "item2": [0.0, 1.0],
        }
        with patch("app.core.embeddings.get_embedding", return_value=[0.9, 0.1]):
            results = search_similar("test", embs, top_k=2)
            assert len(results) == 2
            assert results[0][0] == "item1"  # higher similarity

    def test_embedding_cache(self):
        from app.core.embeddings import get_embedding, _cache
        _cache.clear()
        with patch("app.core.embeddings.httpx.Client") as mock_client:
            mock_instance = mock_client.return_value.__enter__.return_value
            mock_resp = mock_instance.post.return_value
            mock_resp.json.return_value = {"data": [{"embedding": [0.1, 0.2]}]}

            result1 = get_embedding("hello")
            result2 = get_embedding("hello")
            assert result1 == result2
            # Should only call API once due to cache
            assert mock_instance.post.call_count == 1
