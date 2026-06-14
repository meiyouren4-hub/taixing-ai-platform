"""Tests for graph_service new node types."""
import pytest
from unittest.mock import patch


class TestGraphNewNodeTypes:
    def test_list_nodes_location(self):
        from app.core.world_state import WorldState
        state = WorldState(version=1)
        state.add_location(name="Capital", location_type="city", description="The capital")
        state.add_location(name="Tower", location_type="tower")
        with patch("app.core.graph_service._s", return_value=state):
            from app.core.graph_service import list_nodes
            locs = list_nodes("Location")
            assert len(locs) == 2
            names = {l["name"] for l in locs}
            assert names == {"Capital", "Tower"}
            cap = [l for l in locs if l["name"] == "Capital"][0]
            assert cap["location_type"] == "city"

    def test_list_nodes_lore(self):
        from app.core.world_state import WorldState
        state = WorldState(version=1)
        state.add_lore(name="Prophecy", content="Test", category="prophecy", tags=["magic"])
        state.add_lore(name="History", content="History", category="history")
        with patch("app.core.graph_service._s", return_value=state):
            from app.core.graph_service import list_nodes
            lore_list = list_nodes("Lore")
            assert len(lore_list) == 2
            cats = {l["category"] for l in lore_list}
            assert cats == {"prophecy", "history"}

    def test_list_nodes_timeline(self):
        from app.core.world_state import WorldState, TimelineEntry
        state = WorldState(version=1)
        state.timeline.append(TimelineEntry(tick=1, event_names=["Battle"], action_summaries=["Fight"]))
        state.timeline.append(TimelineEntry(tick=2, event_names=["Council"]))
        with patch("app.core.graph_service._s", return_value=state):
            from app.core.graph_service import list_nodes
            tls = list_nodes("Timeline")
            assert len(tls) == 2
            assert tls[0]["tick_number"] == 1 or tls[0]["tick_number"] == 2

    def test_list_nodes_unknown_returns_empty(self):
        from app.core.world_state import WorldState
        state = WorldState(version=1)
        with patch("app.core.graph_service._s", return_value=state):
            from app.core.graph_service import list_nodes
            assert list_nodes("Unknown") == []

    def test_get_graph_context_with_location_relation(self):
        from app.core.world_state import WorldState
        state = WorldState(version=1)
        state.add_character(name="Alice", faction="Rebels", description="Test character")
        state.add_faction(name="Rebels", leader="Alice")
        state.add_location(name="Fortress", location_type="fort")
        state.add_relation(source="Alice", target="Fortress", type="LOCATED_AT")
        with patch("app.core.graph_service._s", return_value=state):
            from app.core.graph_service import get_graph_context
            ctx = get_graph_context("Alice")
            assert "LOCATED_AT" in ctx
            assert "Fortress" in ctx

    def test_get_graph_context_with_lore_relation(self):
        from app.core.world_state import WorldState
        state = WorldState(version=1)
        state.add_character(name="Alice", faction="Rebels", description="Test")
        state.add_faction(name="Rebels")
        state.add_lore(name="Legend", content="Ancient legend", category="legend")
        state.add_relation(source="Alice", target="Legend", type="MENTIONS")
        with patch("app.core.graph_service._s", return_value=state):
            from app.core.graph_service import get_graph_context
            ctx = get_graph_context("Alice")
            assert "MENTIONS" in ctx
            assert "Legend" in ctx
