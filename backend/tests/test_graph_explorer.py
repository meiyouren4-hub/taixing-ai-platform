"""Tests for the Graph Explorer API."""
import pytest


@pytest.fixture
def sample_state():
    from app.core.world_state import WorldState, TimelineEntry
    from app.core.world_engine import set_state, get_state
    # Reset cache so get_state() will use our injected state
    state = WorldState(version=5)
    state.add_character(name="Alice", faction="Rebels", description="A brave fighter", power_level=70, morale=60)
    state.add_character(name="Bob", faction="Empire", description="A cunning strategist", power_level=80, morale=50)
    state.add_character(name="Charlie", faction="Rebels", description="A young idealist", power_level=40, morale=80)
    state.add_faction(name="Rebels", leader="Alice", description="Freedom fighters")
    state.add_faction(name="Empire", leader="Bob", description="Authoritarian regime")
    state.add_event(name="Dawn Battle", description="The first clash", chapter="1", participants=["Alice", "Bob"])
    state.add_event(name="Rebel Rally", description="A gathering of rebels", chapter="2", participants=["Alice", "Charlie"])
    state.add_relation(source="Alice", target="Rebels", type="BELONGS_TO")
    state.add_relation(source="Bob", target="Empire", type="BELONGS_TO")
    state.add_relation(source="Charlie", target="Rebels", type="BELONGS_TO")
    state.add_relation(source="Alice", target="Bob", type="FIGHTS", context="war")
    state.add_relation(source="Alice", target="Charlie", type="APPEARS_IN", context="allies")
    state.timeline.append(TimelineEntry(tick=1, event_names=["Dawn Battle"]))
    # Inject into engine and also patch load_latest to prevent DB access
    from unittest.mock import patch
    with patch("app.core.world_engine.load_latest", return_value=state):
        set_state(None)
        injected = get_state()
        yield injected


class TestExplorerNetwork:
    def test_network_returns_all_nodes(self, sample_state):
        from app.api.graph_explorer import get_explorer_network
        result = get_explorer_network(q="", type_filter="")
        assert result["total_nodes"] >= 5
        assert result["total_edges"] >= 4

    def test_network_character_filter(self, sample_state):
        from app.api.graph_explorer import get_explorer_network
        result = get_explorer_network(q="", type_filter="Character")
        assert all(n["type"] == "Character" for n in result["nodes"])

    def test_network_faction_filter(self, sample_state):
        from app.api.graph_explorer import get_explorer_network
        result = get_explorer_network(q="", type_filter="Faction")
        assert all(n["type"] == "Faction" for n in result["nodes"])

    def test_network_event_filter(self, sample_state):
        from app.api.graph_explorer import get_explorer_network
        result = get_explorer_network(q="", type_filter="Event")
        assert all(n["type"] == "Event" for n in result["nodes"])

    def test_network_search(self, sample_state):
        from app.api.graph_explorer import get_explorer_network
        result = get_explorer_network(q="Alice", type_filter="")
        assert any("Alice" in n["id"] for n in result["nodes"])

    def test_network_nodes_have_color_and_type(self, sample_state):
        from app.api.graph_explorer import get_explorer_network
        result = get_explorer_network(q="", type_filter="")
        for node in result["nodes"]:
            assert "color" in node and node["color"].startswith("#")
            assert node["type"] in ("Character", "Faction", "Event", "Location", "Lore")

    def test_network_edges_have_color_and_type(self, sample_state):
        from app.api.graph_explorer import get_explorer_network
        result = get_explorer_network(q="", type_filter="")
        for edge in result["edges"]:
            assert "color" in edge and edge["color"].startswith("#")
            assert edge["type"] in ("BELONGS_TO", "FIGHTS", "APPEARS_IN")


class TestExplorerExpand:
    def test_expand_character_returns_subgraph(self, sample_state):
        from app.api.graph_explorer import expand_entity
        result = expand_entity("Alice", depth=1)
        assert result["center"] == "Alice"
        assert result["center_type"] == "Character"
        assert result["total_nodes"] >= 3

    def test_expand_faction_returns_members(self, sample_state):
        from app.api.graph_explorer import expand_entity
        result = expand_entity("Rebels", depth=1)
        assert result["center"] == "Rebels"
        assert result["center_type"] == "Faction"
        assert result["total_nodes"] >= 2

    def test_expand_unknown_returns_error(self, sample_state):
        from app.api.graph_explorer import expand_entity
        result = expand_entity("Nonexistent", depth=1)
        assert "error" in result

    def test_expand_depth_2_returns_more(self, sample_state):
        from app.api.graph_explorer import expand_entity
        d1 = expand_entity("Alice", depth=1)
        d2 = expand_entity("Alice", depth=2)
        assert d2["total_nodes"] >= d1["total_nodes"]

    def test_expand_center_has_flag(self, sample_state):
        from app.api.graph_explorer import expand_entity
        result = expand_entity("Alice", depth=1)
        center = next(n for n in result["nodes"] if n["id"] == "Alice")
        assert center["is_center"] is True


class TestExplorerTimeline:
    def test_timeline_returns_entries(self, sample_state):
        from app.api.graph_explorer import get_explorer_timeline
        result = get_explorer_timeline(q="")
        assert result["total_entries"] >= 1

    def test_timeline_entry_has_tick_and_events(self, sample_state):
        from app.api.graph_explorer import get_explorer_timeline
        result = get_explorer_timeline(q="")
        for entry in result["timeline"]:
            assert "tick" in entry
            assert "events" in entry

    def test_timeline_search_filters(self, sample_state):
        from app.api.graph_explorer import get_explorer_timeline
        result = get_explorer_timeline(q="Dawn")
        assert any("Dawn" in e["name"] for entry in result["timeline"] for e in entry["events"])

    def test_timeline_has_untimed_events(self, sample_state):
        from app.api.graph_explorer import get_explorer_timeline
        result = get_explorer_timeline(q="")
        assert result["total_untimed"] >= 1

