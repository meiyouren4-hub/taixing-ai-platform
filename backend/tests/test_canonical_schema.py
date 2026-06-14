"""Tests for Canonical Data Schema entities."""
import pytest
from app.core.world_state import (
    WorldState, CharacterData, FactionData, EventData,
    RelationshipData, LocationData, TimelineData, LoreData
)


class TestNewDataclasses:
    def test_location_data_defaults(self):
        loc = LocationData(name="Test City")
        assert loc.name == "Test City"
        assert loc.location_type == ""
        assert loc.parent_location == ""
        assert loc.description == ""
        assert loc.embedding == []

    def test_location_data_full(self):
        loc = LocationData(name="Crown City", location_type="capital", parent_location="Crownlands", description="The capital", embedding=[0.1, 0.2])
        assert loc.location_type == "capital"
        assert loc.parent_location == "Crownlands"
        assert len(loc.embedding) == 2

    def test_timeline_data_defaults(self):
        tl = TimelineData(name="Test Timeline")
        assert tl.name == "Test Timeline"
        assert tl.tick_number == 0
        assert tl.event_references == []

    def test_timeline_data_with_events(self):
        tl = TimelineData(name="Tick 5", tick_number=5, description="Big battle tick", event_references=["Battle", "Council"])
        assert tl.tick_number == 5
        assert len(tl.event_references) == 2
        assert "Battle" in tl.event_references

    def test_lore_data_defaults(self):
        lore = LoreData(name="Test Lore")
        assert lore.name == "Test Lore"
        assert lore.category == "general"
        assert lore.tags == []
        assert lore.content == ""

    def test_lore_data_full(self):
        lore = LoreData(name="Prophecy", content="The prophecy speaks...", category="prophecy", tags=["magic", "ancient"], embedding=[0.5, 0.6])
        assert lore.category == "prophecy"
        assert "magic" in lore.tags
        assert len(lore.embedding) == 2


class TestWorldStateNewEntities:
    def test_add_location(self):
        state = WorldState(version=1)
        loc = state.add_location(name="Crown City", location_type="capital")
        assert loc.name == "Crown City"
        assert loc.location_type == "capital"
        assert "Crown City" in state.locations

    def test_get_location(self):
        state = WorldState(version=1)
        state.add_location(name="Test", location_type="city")
        loc = state.get_location("Test")
        assert loc is not None
        assert loc.name == "Test"
        assert state.get_location("Nonexistent") is None

    def test_add_lore(self):
        state = WorldState(version=1)
        lore = state.add_lore(name="Legend", content="Ancient legend", category="legend")
        assert lore.name == "Legend"
        assert len(state.lore_entries) == 1

    def test_get_locations(self):
        state = WorldState(version=1)
        state.add_location(name="A", location_type="city")
        state.add_location(name="B", location_type="tower")
        locs = state.get_locations()
        assert len(locs) == 2

    def test_serialization_includes_locations(self):
        state = WorldState(version=5)
        state.add_location(name="Capital", location_type="city")
        state.add_lore(name="History", content="The history...", category="history")

        d = state.to_dict()
        assert "locations" in d
        assert "Capital" in d["locations"]
        assert "lore_entries" in d
        assert len(d["lore_entries"]) == 1

        restored = WorldState.from_dict(d)
        assert "Capital" in restored.locations
        assert restored.locations["Capital"].location_type == "city"
        assert len(restored.lore_entries) == 1
        assert restored.lore_entries[0].name == "History"

    def test_clone_includes_new_entities(self):
        state = WorldState(version=1)
        state.add_location(name="Clone City", location_type="city")
        state.add_lore(name="Clone Lore", content="Test")
        cloned = state.clone()
        assert "Clone City" in cloned.locations
        assert len(cloned.lore_entries) == 1
        assert cloned.lore_entries[0].name == "Clone Lore"
        # Original unchanged
        cloned.add_location(name="New City", location_type="village")
        assert "New City" not in state.locations

    def test_to_json_with_new_entities(self):
        state = WorldState(version=1)
        state.add_location(name="JSON City", location_type="city")
        json_str = state.to_json()
        restored = WorldState.from_json(json_str)
        assert "JSON City" in restored.locations
