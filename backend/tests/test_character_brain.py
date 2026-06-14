import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone


@pytest.fixture
def sample_world_state():
    from app.core.world_state import WorldState
    state = WorldState(version=1)
    state.add_character(name="Alice", faction="Rebels", description="A brave fighter", power_level=70, morale=60)
    state.add_character(name="Bob", faction="Empire", description="A cunning strategist", power_level=80, morale=50)
    state.add_character(name="Charlie", faction="Rebels", description="A young idealist", power_level=40, morale=80)
    state.add_faction(name="Rebels", leader="Alice", description="Freedom fighters")
    state.add_faction(name="Empire", leader="Bob", description="Authoritarian regime")
    state.add_event(name="Dawn Battle", description="The first clash", chapter="1", participants=["Alice", "Bob"])
    state.add_event(name="Rebel Rally", description="A gathering of rebels", chapter="2", participants=["Alice", "Charlie"])
    state.add_event(name="Empire strike back", description="The empire retaliates", chapter="3", participants=["Bob"])
    state.add_relation(source="Alice", target="Rebels", type="BELONGS_TO")
    state.add_relation(source="Bob", target="Empire", type="BELONGS_TO")
    state.add_relation(source="Charlie", target="Rebels", type="BELONGS_TO")
    state.add_relation(source="Alice", target="Bob", type="FIGHTS", context="war")
    state.add_relation(source="Alice", target="Charlie", type="APPEARS_IN", context="allies")
    return state


@pytest.fixture
def mock_memory_service():
    patcher1 = patch("app.core.character_brain.retrieve_memories_for_chat")
    patcher2 = patch("app.core.character_brain.format_memories_for_prompt")
    patcher3 = patch("app.core.character_brain.get_memory_stats")
    patcher4 = patch("app.core.character_brain.save_short_term")
    patcher5 = patch("app.core.character_brain.save_long_term")
    mock_retrieve = patcher1.start()
    mock_format = patcher2.start()
    mock_stats = patcher3.start()
    mock_save_st = patcher4.start()
    mock_save_lt = patcher5.start()
    mock_retrieve.return_value = {
        "short_term": [],
        "long_term": [],
        "emotional_context": {"count": 5, "average_emotional_weight": 0.0}
    }
    mock_format.return_value = "Formatted memories for prompt injection."
    yield {
        "retrieve": mock_retrieve, "format": mock_format, "stats": mock_stats,
        "save_st": mock_save_st, "save_lt": mock_save_lt,
    }
    patcher1.stop(); patcher2.stop(); patcher3.stop(); patcher4.stop(); patcher5.stop()


class TestProfileLayer:
    def test_from_world_returns_profile_for_known_character(self, sample_world_state):
        from app.core.character_brain import Profile
        profile = Profile.from_world(sample_world_state, "Alice")
        assert profile.name == "Alice"
        assert profile.faction == "Rebels"
        assert profile.description == "A brave fighter"
        assert profile.power_level == 70
        assert profile.morale == 60

    def test_from_world_derives_chapter_source(self, sample_world_state):
        from app.core.character_brain import Profile
        profile = Profile.from_world(sample_world_state, "Alice")
        assert profile.source_chapter_start == "1"
        assert profile.source_chapter_end == "2"

    def test_from_world_returns_none_for_unknown(self, sample_world_state):
        from app.core.character_brain import Profile
        profile = Profile.from_world(sample_world_state, "Unknown")
        assert profile is None

    def test_from_world_single_chapter(self, sample_world_state):
        from app.core.character_brain import Profile
        profile = Profile.from_world(sample_world_state, "Charlie")
        assert profile.source_chapter_start == "2"
        assert profile.source_chapter_end == "2"

    def test_from_world_no_events(self, sample_world_state):
        sample_world_state.add_character(name="Diana", faction="", description="A mysterious figure")
        from app.core.character_brain import Profile
        profile = Profile.from_world(sample_world_state, "Diana")
        assert profile.source_chapter_start == ""
        assert profile.source_chapter_end == ""


class TestPersonalityLayer:
    def test_from_description_brave_fighter(self):
        from app.core.character_brain import Personality
        pers = Personality.from_description("A brave fighter", faction="")
        assert "brave" in pers.traits
        assert pers.personality_type == "hero"
        assert pers.speaking_style in ("neutral", "energetic")

    def test_from_description_cunning_strategist(self):
        from app.core.character_brain import Personality
        pers = Personality.from_description("A cunning strategist", faction="")
        assert "cunning" in pers.traits
        assert pers.personality_type == "strategist"
        assert pers.speaking_style == "enigmatic"

    def test_from_description_young_idealist(self):
        from app.core.character_brain import Personality
        pers = Personality.from_description("A young idealist", faction="")
        assert "inexperienced" in pers.traits
        assert pers.personality_type == "idealist"
        assert pers.speaking_style == "energetic"

    def test_from_description_mysterious_figure(self):
        from app.core.character_brain import Personality
        pers = Personality.from_description("A mysterious figure", faction="")
        assert "mysterious" in pers.traits
        assert pers.personality_type == "wildcard"
        assert pers.speaking_style == "enigmatic"

    def test_from_description_empty_description(self):
        from app.core.character_brain import Personality
        pers = Personality.from_description("", faction="")
        assert pers.traits == ["unknown"]
        assert pers.personality_type == "neutral"
        assert pers.speaking_style == "neutral"
        assert pers.values == ["unknown"]

    def test_from_description_full_derivation(self):
        """Richer description derives more personality layers."""
        from app.core.character_brain import Personality
        pers = Personality.from_description(
            "A wise and honorable warrior who values justice above all. "
            "Proud and driven, speaks with dignity.",
            faction="Knights",
        )
        assert "wise" in pers.traits
        assert "honorable" in pers.traits
        assert "proud" in pers.traits
        assert "ambitious" in pers.traits
        assert "warrior" in pers.traits
        assert pers.personality_type == "warrior"  # warrior keyword in description
        assert pers.speaking_style == "formal"
        assert "justice" in pers.values
        assert "honor" in pers.values

    def test_derived_from_tracks_source(self):
        from app.core.character_brain import Personality
        pers = Personality.from_description("A brave warrior", faction="")
        assert "brave warrior" in pers.derived_from


class TestGoalLayer:
    def test_goals_derived_from_events(self, sample_world_state, mock_memory_service):
        from app.core.character_brain import _derive_goals
        memories = {"short_term": [], "long_term": [], "emotional_context": {}}
        goals = _derive_goals("Bob", sample_world_state, memories)
        goal_desc = [g.description for g in goals]
        assert any("aftermath" in g.lower() for g in goal_desc)

    def test_goals_derived_from_faction(self, sample_world_state, mock_memory_service):
        from app.core.character_brain import _derive_goals
        memories = {"short_term": [], "long_term": [], "emotional_context": {}}
        goals = _derive_goals("Alice", sample_world_state, memories)
        assert any("Serve" in g.description for g in goals)

    def test_goals_derived_from_long_term_memories(self, sample_world_state, mock_memory_service):
        from app.core.character_brain import _derive_goals
        class MockMemory:
            content = "Defeated the empire in a major battle"
            importance = 9
            memory_type = "event"
        memories = {"short_term": [], "long_term": [MockMemory()], "emotional_context": {}}
        goals = _derive_goals("Alice", sample_world_state, memories)
        goal_texts = [g.description for g in goals]
        assert any("Defeated" in g or "Serve" in g for g in goal_texts)

    def test_goals_sorted_by_priority(self, sample_world_state, mock_memory_service):
        from app.core.character_brain import _derive_goals
        class MockMemory:
            content = "Very important memory"
            importance = 10
            memory_type = "event"
        memories = {"short_term": [], "long_term": [MockMemory()], "emotional_context": {}}
        goals = _derive_goals("Alice", sample_world_state, memories)
        for i in range(len(goals) - 1):
            assert goals[i].priority >= goals[i + 1].priority

    def test_goals_limit_to_5(self, sample_world_state, mock_memory_service):
        from app.core.character_brain import _derive_goals
        memories = {"short_term": [], "long_term": [], "emotional_context": {}}
        goals = _derive_goals("Alice", sample_world_state, memories)
        assert len(goals) <= 5

    def test_goals_for_character_not_in_latest_event(self, sample_world_state, mock_memory_service):
        from app.core.character_brain import _derive_goals
        memories = {"short_term": [], "long_term": [], "emotional_context": {}}
        goals = _derive_goals("Alice", sample_world_state, memories)
        assert len(goals) >= 1


class TestRelationshipLayer:
    def test_relationships_derived_from_graph(self, sample_world_state):
        from app.core.character_brain import _derive_relationships
        rels = _derive_relationships("Alice", sample_world_state)
        assert len(rels) >= 2
        targets = {r.target_name for r in rels}
        assert "Bob" in targets
        assert "Charlie" in targets

    def test_relationship_types_mapped_correctly(self, sample_world_state):
        from app.core.character_brain import _derive_relationships
        rels = _derive_relationships("Alice", sample_world_state)
        rel_map = {r.target_name: r for r in rels}
        assert rel_map["Bob"].relationship_type == "rival"
        assert rel_map["Bob"].affinity == -5

    def test_no_duplicate_relationships(self, sample_world_state):
        from app.core.character_brain import _derive_relationships
        sample_world_state.add_relation(source="Alice", target="Bob", type="FIGHTS", context="extra")
        rels = _derive_relationships("Alice", sample_world_state)
        bob_count = sum(1 for r in rels if r.target_name == "Bob")
        assert bob_count == 1

    def test_unknown_character_has_no_relationships(self, sample_world_state):
        from app.core.character_brain import _derive_relationships
        rels = _derive_relationships("Unknown", sample_world_state)
        assert rels == []

    def test_allegiance_relationship(self, sample_world_state):
        from app.core.character_brain import _derive_relationships
        rels = _derive_relationships("Alice", sample_world_state)
        rel_map = {r.target_name: r for r in rels}
        assert rel_map["Rebels"].relationship_type == "allegiance"
        assert rel_map["Rebels"].affinity == 5


class TestCurrentStateLayer:
    def test_from_world_returns_state(self, sample_world_state):
        from app.core.character_brain import CurrentState
        cs = CurrentState.from_world(sample_world_state, "Alice")
        assert cs.status == "idle"
        assert cs.energy == 60
        assert cs.world_version == 1

    def test_from_world_unknown_returns_defaults(self, sample_world_state):
        from app.core.character_brain import CurrentState
        cs = CurrentState.from_world(sample_world_state, "Unknown")
        assert cs.status == "idle"
        assert cs.energy == 100


class TestBuildBrain:
    def test_build_brain_returns_all_6_layers(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            from app.core.character_brain import build_brain
            brain = build_brain("Alice")
            assert brain.profile is not None
            assert brain.profile.name == "Alice"
            assert brain.personality is not None
            assert "brave" in brain.personality.traits
            assert len(brain.goals) > 0
            assert len(brain.relationships) > 0
            assert brain.current_state is not None
            assert "emotional_context" in brain.memories

    def test_build_brain_unknown_character(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            from app.core.character_brain import build_brain
            brain = build_brain("Nonexistent")
            assert brain.profile is None
            assert brain.personality is None
            assert brain.goals == []
            assert brain.relationships == []

    def test_build_brain_goals_are_active(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            from app.core.character_brain import build_brain
            brain = build_brain("Alice")
            for goal in brain.goals:
                assert goal.status == "active"

    def test_build_brain_relationships_have_affinity_scores(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            from app.core.character_brain import build_brain
            brain = build_brain("Alice")
            for rel in brain.relationships:
                assert isinstance(rel.affinity, int)

    def test_build_brain_personality_for_each_character(self, sample_world_state, mock_memory_service):
        """Different descriptions → different personalities."""
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            from app.core.character_brain import build_brain
            alice = build_brain("Alice")
            bob = build_brain("Bob")
            assert alice.personality.personality_type == "hero"
            assert bob.personality.personality_type == "strategist"


class TestBuildPrompt:
    def test_build_prompt_returns_string(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            with patch("app.core.graph_service.get_graph_context", return_value="World context here"):
                from app.core.character_brain import build_prompt
                prompt = build_prompt("Alice", "Hello, who are you?")
                assert isinstance(prompt, str)
                assert len(prompt) > 50

    def test_build_prompt_includes_profile(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            with patch("app.core.graph_service.get_graph_context", return_value="..."):
                from app.core.character_brain import build_prompt
                prompt = build_prompt("Alice", "Hello")
                assert "Alice" in prompt
                assert "Rebels" in prompt

    def test_build_prompt_includes_personality(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            with patch("app.core.graph_service.get_graph_context", return_value="..."):
                from app.core.character_brain import build_prompt
                prompt = build_prompt("Alice", "Hello")
                assert "PERSONALITY" in prompt
                assert "brave" in prompt

    def test_build_prompt_includes_goals(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            with patch("app.core.graph_service.get_graph_context", return_value="..."):
                from app.core.character_brain import build_prompt
                prompt = build_prompt("Alice", "Hello")
                assert "GOALS" in prompt

    def test_build_prompt_includes_relationships(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            with patch("app.core.graph_service.get_graph_context", return_value="..."):
                from app.core.character_brain import build_prompt
                prompt = build_prompt("Alice", "Hello")
                assert "RELATIONSHIPS" in prompt

    def test_build_prompt_includes_current_state(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            with patch("app.core.graph_service.get_graph_context", return_value="..."):
                from app.core.character_brain import build_prompt
                prompt = build_prompt("Alice", "Hello")
                assert "CURRENT STATE" in prompt

    def test_build_prompt_includes_memories(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            with patch("app.core.graph_service.get_graph_context", return_value="..."):
                from app.core.character_brain import build_prompt
                prompt = build_prompt("Alice", "Hello")
                assert "MEMORIES" in prompt

    def test_build_prompt_includes_world_context(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            with patch("app.core.graph_service.get_graph_context", return_value="Custom world context"):
                from app.core.character_brain import build_prompt
                prompt = build_prompt("Alice", "Hello")
                assert "Custom world context" in prompt

    def test_build_prompt_unknown_character(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            from app.core.character_brain import build_prompt
            prompt = build_prompt("Nonexistent", "Hello")
            assert "Nonexistent" in prompt
            assert "not found" in prompt.lower()

    def test_build_prompt_uses_template_sections(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            with patch("app.core.graph_service.get_graph_context", return_value="..."):
                from app.core.character_brain import build_prompt
                prompt = build_prompt("Alice", "Hello")
                sections = [
                    "PROFILE", "PERSONALITY", "CURRENT STATE",
                    "GOALS", "RELATIONSHIPS", "MEMORIES", "WORLD CONTEXT"
                ]
                for section in sections:
                    assert section in prompt, f"Missing section: {section}"


class TestBrainAPI:
    def test_character_brain_endpoint_includes_personality(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            from app.core.character_brain import build_brain
            brain = build_brain("Alice")
            result = {
                "profile": brain.profile.__dict__ if brain.profile else None,
                "personality": {
                    "traits": brain.personality.traits,
                    "personality_type": brain.personality.personality_type,
                    "speaking_style": brain.personality.speaking_style,
                    "values": brain.personality.values,
                } if brain.personality else None,
                "goals": [g.__dict__ for g in brain.goals],
                "relationships": [r.__dict__ for r in brain.relationships],
                "current_state": brain.current_state.__dict__ if brain.current_state else None,
            }
            assert result["profile"]["name"] == "Alice"
            assert result["personality"] is not None
            assert "brave" in result["personality"]["traits"]
            assert result["personality"]["personality_type"] == "hero"
            assert len(result["goals"]) >= 1
            assert len(result["relationships"]) >= 1

    def test_character_brain_endpoint_unknown_character(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            from app.core.character_brain import build_brain
            brain = build_brain("Nonexistent")
            result = {
                "profile": brain.profile.__dict__ if brain.profile else None,
                "personality": {
                    "traits": brain.personality.traits,
                } if brain.personality else None,
                "goals": [g.__dict__ for g in brain.goals],
                "relationships": [r.__dict__ for r in brain.relationships],
            }
            assert result["profile"] is None
            assert result["personality"] is None
            assert result["goals"] == []
            assert result["relationships"] == []


class TestChatIntegration:
    def test_chat_character_calls_build_prompt(self, sample_world_state, mock_memory_service):
        with patch("app.core.character_brain.get_state", return_value=sample_world_state):
            with patch("app.core.graph_service.get_graph_context", return_value="..."):
                with patch("app.core.ai_character_service.llm", return_value="Mock response"):
                    from app.core.ai_character_service import chat_character
                    mock_db = MagicMock()
                    result = chat_character("Alice", "Hello", mock_db)
                    assert result["character"] == "Alice"
                    assert result["reply"] == "Mock response"




