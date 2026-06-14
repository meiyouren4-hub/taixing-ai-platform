"""Tests for WorldState - the single source of truth."""
import pytest
from app.core.world_state import WorldState, CharacterData, EventData, FactionData, RelationshipData


class TestWorldStateBasics:
    def test_empty_state(self):
        """A newly created WorldState should be empty."""
        state = WorldState()
        assert state.version == 0
        assert len(state.characters) == 0
        assert len(state.factions) == 0
        assert len(state.events) == 0
        assert len(state.relationships) == 0
        assert len(state.timeline) == 0
        assert state.parent_version is None

    def test_add_character(self):
        state = WorldState()
        c = state.add_character(name="Alice", faction="Rebels", description="Leader")
        assert c.name == "Alice"
        assert c.faction == "Rebels"
        assert c.power_level == 50  # default
        assert state.characters["Alice"] is c

    def test_add_faction(self):
        state = WorldState()
        f = state.add_faction(name="Rebels", leader="Alice")
        assert f.name == "Rebels"
        assert f.leader == "Alice"

    def test_add_event(self):
        state = WorldState()
        e = state.add_event(name="Battle", description="A big battle", chapter="1", participants=["Alice"])
        assert e.name == "Battle"
        assert "Alice" in e.participants

    def test_add_relation(self):
        state = WorldState()
        r = state.add_relation(source="Alice", target="Bob", type="FIGHTS", context="rivalry")
        assert r.source == "Alice"
        assert r.target == "Bob"
        assert r.type == "FIGHTS"

    def test_get_character(self):
        state = WorldState()
        state.add_character(name="Alice")
        c = state.get_character("Alice")
        assert c is not None
        assert c.name == "Alice"
        assert state.get_character("Nonexistent") is None

    def test_get_relations_for(self, sample_world_state):
        state = sample_world_state
        rels = state.get_relations_for("Alice")
        assert len(rels) == 2  # BELONGS_TO + FIGHTS
        assert any(r.type == "FIGHTS" for r in rels)

    def test_get_events_for(self, sample_world_state):
        state = sample_world_state
        evs = state.get_events_for("Alice")
        assert len(evs) == 1
        assert evs[0].name == "Battle of Dawn"


class TestWorldStateSerialization:
    def test_to_dict_roundtrip(self):
        state = WorldState(version=5)
        state.add_character(name="Alice")
        state.add_faction(name="Rebels")
        state.add_event(name="Event1")
        state.add_relation(source="Alice", target="Rebels", type="BELONGS_TO")

        d = state.to_dict()
        assert d["version"] == 5
        assert "Alice" in d["characters"]

        restored = WorldState.from_dict(d)
        assert restored.version == 5
        assert "Alice" in restored.characters
        assert restored.characters["Alice"].name == "Alice"

    def test_to_json_roundtrip(self):
        state = WorldState(version=3)
        state.add_character(name="Alice")
        json_str = state.to_json()
        restored = WorldState.from_json(json_str)
        assert restored.version == 3
        assert "Alice" in restored.characters

    def test_clone_is_independent(self):
        state = WorldState(version=1)
        state.add_character(name="Alice")
        cloned = state.clone()
        assert cloned.version == 1
        assert "Alice" in cloned.characters

        cloned.add_character(name="Bob")
        assert "Bob" in cloned.characters
        assert "Bob" not in state.characters  # original unchanged

    def test_embedding_fields(self):
        c = CharacterData(name="Test", embedding=[0.1, 0.2, 0.3])
        assert len(c.embedding) == 3

        e = EventData(name="Test", embedding=[0.5, 0.6])
        assert len(e.embedding) == 2


class TestWorldStateVersioning:
    def test_version_increment(self):
        state = WorldState(version=10)
        cloned = state.clone()
        cloned.version = 11
        cloned.parent_version = 10
        assert cloned.version == 11
        assert cloned.parent_version == 10
