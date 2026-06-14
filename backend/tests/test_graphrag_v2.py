"""Tests for upgraded GraphRAG v2 multi-layer retrieval."""
import pytest
from unittest.mock import patch, MagicMock

mock_emb = [0.1] * 1536


class TestGraphRAGV2:
    def _make_state(self):
        from app.core.world_state import WorldState, TimelineEntry
        from datetime import datetime, timezone
        state = WorldState(version=1)
        state.add_character(name="Alice", faction="Rebels", description="Brave leader", power_level=80)
        state.add_character(name="Bob", faction="Empire", description="Cunning strategist", power_level=75)
        state.add_faction(name="Rebels", leader="Alice", description="Freedom fighters")
        state.add_faction(name="Empire", leader="Bob")
        state.add_event(name="Battle of Dawn", chapter="1", description="First clash", participants=["Alice", "Bob"])
        state.add_event(name="Council of Peace", chapter="2", description="Peace talks", participants=["Alice"])
        state.add_relation(source="Alice", target="Rebels", type="BELONGS_TO")
        state.add_relation(source="Bob", target="Empire", type="BELONGS_TO")
        state.add_relation(source="Alice", target="Bob", type="FIGHTS", context="war")
        state.add_location(name="Rebel Base", location_type="hideout")
        state.add_lore(name="The Rebellion", content="Started after oppression.", category="history", tags=["rebellion"])
        state.timeline.append(TimelineEntry(tick=1, event_names=["Battle of Dawn"], action_summaries=["Fight"], timestamp=""))
        return state

    def _patch_embs(self):
        """Patch get_embedding at both module levels."""
        return patch.multiple(
            "app.core.embeddings",
            get_embedding=MagicMock(return_value=mock_emb),
        )

    def _call_with_mocks(self, fn, state, *args, **kwargs):
        """Call a graphrag_v2 function with embeddings mocked at both levels."""
        with patch("app.core.embeddings.get_embedding", return_value=mock_emb):
            with patch("app.core.graphrag_v2.get_embedding", return_value=mock_emb):
                return fn(state, *args, **kwargs)

    def test_character_retrieval(self):
        state = self._make_state()
        from app.core.graphrag_v2 import retrieve_characters
        chars = self._call_with_mocks(retrieve_characters, state, "Alice")
        assert len(chars) >= 1
        assert chars[0].name == "Alice"
        assert chars[0].entity_type == "character"

    def test_event_retrieval(self):
        state = self._make_state()
        from app.core.graphrag_v2 import retrieve_events
        evts = self._call_with_mocks(retrieve_events, state, "battle")
        assert len(evts) >= 1
        assert "battle" in evts[0].name.lower()

    def test_timeline_retrieval(self):
        state = self._make_state()
        from app.core.graphrag_v2 import retrieve_timeline
        tl = self._call_with_mocks(retrieve_timeline, state, "dawn")
        assert len(tl) >= 1
        assert tl[0].entity_type == "timeline"

    def test_lore_retrieval(self):
        state = self._make_state()
        from app.core.graphrag_v2 import retrieve_lore
        lore = self._call_with_mocks(retrieve_lore, state, "rebellion")
        assert len(lore) >= 1
        assert lore[0].entity_type == "lore"
        assert lore[0].metadata["category"] == "history"

    def test_multi_layer_retrieve(self):
        state = self._make_state()
        from app.core.world_engine import set_state
        set_state(state)
        with patch("app.core.embeddings.get_embedding", return_value=mock_emb):
            with patch("app.core.graphrag_v2.get_embedding", return_value=mock_emb):
                from app.core.graphrag_v2 import retrieve
                result = retrieve("Alice", top_k_per_layer=3)
                assert len(result.results) > 0
                types = {r.entity_type for r in result.results}
                assert "character" in types
                assert result.summary != ""

    def test_scored_result_structure(self):
        state = self._make_state()
        from app.core.world_engine import set_state
        set_state(state)
        with patch("app.core.embeddings.get_embedding", return_value=mock_emb):
            with patch("app.core.graphrag_v2.get_embedding", return_value=mock_emb):
                from app.core.graphrag_v2 import retrieve
                result = retrieve("Alice")
                r = result.results[0]
                assert hasattr(r, "score")
                assert hasattr(r, "graph_distance")
                assert hasattr(r, "chapter_relevance")
                assert hasattr(r, "semantic_similarity")
                assert hasattr(r, "metadata")
                assert 0 <= r.score <= 1
                assert 0 <= r.graph_distance <= 1

    def test_refresh_embeddings(self):
        state = self._make_state()
        from app.core.world_engine import set_state
        set_state(state)
        with patch("app.core.embeddings.get_embedding", return_value=mock_emb):
            with patch("app.core.graphrag_v2.get_embedding", return_value=mock_emb):
                from app.core.graphrag_v2 import refresh_embeddings
                stats = refresh_embeddings()
                assert stats["characters"] >= 2
                assert stats["events"] >= 1

    def test_no_results_for_nonsense(self):
        state = self._make_state()
        from app.core.world_engine import set_state
        set_state(state)
        with patch("app.core.embeddings.get_embedding", return_value=mock_emb):
            with patch("app.core.graphrag_v2.get_embedding", return_value=mock_emb):
                from app.core.graphrag_v2 import retrieve
                result = retrieve("zzz_nonexistent_99999")
                assert len(result.results) == 0

    def test_graph_distance_direct_match(self):
        from app.core.graphrag_v2 import _compute_graph_distance
        state = self._make_state()
        dist = _compute_graph_distance(state, "Alice", "Alice")
        assert dist == 1.0

    def test_clear_embedding_cache(self):
        from app.core.graphrag_v2 import clear_embedding_cache
        clear_embedding_cache()
        assert True
