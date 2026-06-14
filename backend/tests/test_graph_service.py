"""Tests for graph_service."""
import pytest
from unittest.mock import patch, MagicMock


class TestGraphService:
    def test_list_nodes_characters(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import list_nodes
            chars = list_nodes("Character")
            assert len(chars) == 2
            names = {c["name"] for c in chars}
            assert names == {"Alice", "Bob"}

    def test_list_nodes_events(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import list_nodes
            events = list_nodes("Event")
            assert len(events) == 1
            assert events[0]["name"] == "Battle of Dawn"

    def test_list_nodes_factions(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import list_nodes
            facs = list_nodes("Faction")
            assert len(facs) == 2

    def test_search_nodes(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import search_nodes
            results = search_nodes("Character", "Ali")
            assert len(results) == 1
            assert results[0]["name"] == "Alice"

    def test_get_entity_relations(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import get_entity_relations
            rels = get_entity_relations("Alice")
            assert len(rels) >= 2
            types = {r["type"] for r in rels}
            assert "FIGHTS" in types
            assert "BELONGS_TO" in types

    def test_get_faction_structure(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import get_faction_structure
            result = get_faction_structure("Rebels")
            assert result["faction"]["name"] == "Rebels"
            assert "Alice" in result["members"]

    def test_get_faction_structure_not_found(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import get_faction_structure
            result = get_faction_structure("Nonexistent")
            assert "error" in result

    def test_get_event_chain(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import get_event_chain
            result = get_event_chain(all_events=True)
            assert result["total"] >= 1
            assert result["events"][0]["name"] == "Battle of Dawn"

    def test_get_graph_context(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import get_graph_context
            ctx = get_graph_context("Alice")
            assert "Alice" in ctx or "Description" in ctx
            assert "FIGHTS" in ctx

    def test_get_graph_context_not_found(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import get_graph_context
            ctx = get_graph_context("Nonexistent")
            assert "not found" in ctx

    def test_graphrag_query(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import graphrag_query
            result = graphrag_query("Alice")
            assert result["query"] == "Alice"
            assert len(result["characters"]) > 0

    def test_graphrag_query_no_results(self, sample_world_state):
        with patch("app.core.graph_service._s", return_value=sample_world_state):
            from app.core.graph_service import graphrag_query
            result = graphrag_query("zzz_nonexistent")
            assert len(result["characters"]) == 0
            assert len(result["events"]) == 0
