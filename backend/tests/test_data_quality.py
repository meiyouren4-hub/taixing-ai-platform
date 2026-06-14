"""Tests for the Data Quality Framework."""
import pytest
import json, os, sys
from pathlib import Path

DATASETS_DIR = Path(__file__).resolve().parent.parent.parent / "datasets"
sys.path.insert(0, str(DATASETS_DIR / "quality"))


def load_test_data():
    """Load canonical datasets for testing."""
    from quality_checks import load_canonical
    return {
        "characters": load_canonical("characters"),
        "factions": load_canonical("factions"),
        "events": load_canonical("events"),
        "locations": load_canonical("locations"),
        "timeline": load_canonical("timeline"),
        "lore": load_canonical("lore"),
    }


class TestDuplicateChecks:
    def test_no_exact_duplicates(self):
        from quality_checks import check_duplicates
        data = load_test_data()
        issues = check_duplicates(data["characters"], data["factions"])
        dupes = [i for i in issues if i["check"] in ("duplicate_characters", "duplicate_factions")]
        assert len(dupes) == 0

    def test_detects_exact_duplicate_characters(self):
        from quality_checks import check_duplicates
        chars = [
            {"name": "Alice", "uuid": "001"},
            {"name": "Alice", "uuid": "002"},
        ]
        issues = check_duplicates(chars, [])
        assert any(i["check"] == "duplicate_characters" for i in issues)
        assert any(i["severity"] == "error" for i in issues)

    def test_detects_fuzzy_duplicates(self):
        from quality_checks import check_duplicates
        chars = [
            {"name": "Alicia", "uuid": "001"},
            {"name": "Alice",  "uuid": "002"},
        ]
        issues = check_duplicates(chars, [])
        fuzzy = [i for i in issues if i["check"] == "fuzzy_duplicate_characters"]
        assert len(fuzzy) >= 1

    def test_levenshtein_distance(self):
        from quality_checks import _levenshtein
        assert _levenshtein("Alice", "Alice") == 0
        assert _levenshtein("Alice", "Alicia") == 2  # Alice -> Alici (subst) -> Alicia (ins)
        assert _levenshtein("", "abc") == 3


class TestMissingRelations:
    def test_detects_character_not_in_events(self):
        from quality_checks import check_missing_relations
        chars = [{"name": "Lonely", "uuid": "001"}]
        issues = check_missing_relations(chars, [], [], [], [], [], None)
        lonely = [i for i in issues if i["detail"].startswith("Character 'Lonely'")]
        assert len(lonely) >= 1

    def test_detects_faction_no_members(self):
        from quality_checks import check_missing_relations
        factions = [{"name": "EmptyFaction", "uuid": "f001"}]
        issues = check_missing_relations([], factions, [], [], [], [], None)
        empty = [i for i in issues if "EmptyFaction" in i.get("detail", "")]
        assert len(empty) >= 1

    def test_detects_event_no_participants(self):
        from quality_checks import check_missing_relations
        events = [{"name": "EmptyEvent", "uuid": "e001"}]
        issues = check_missing_relations([], [], events, [], [], [], None)
        empty = [i for i in issues if "EmptyEvent" in i.get("detail", "")]
        assert len(empty) >= 1

    def test_detects_timeline_references_unknown_event(self):
        from quality_checks import check_missing_relations
        timeline = [{"tick": 1, "event_references": ["NonexistentEvent"]}]
        issues = check_missing_relations([], [], [], [], timeline, [], None)
        unknown = [i for i in issues if "NonexistentEvent" in i.get("detail", "")]
        assert len(unknown) >= 1


class TestTimelineConflicts:
    def test_detects_tick_gap(self):
        from quality_checks import check_timeline
        timeline = [
            {"tick": 1, "name": "First", "event_references": [], "source_chapter": "1"},
            {"tick": 3, "name": "Third", "event_references": [], "source_chapter": "3"},
        ]
        issues = check_timeline(timeline, [])
        gaps = [i for i in issues if "tick gap" in i.get("detail", "")]
        assert len(gaps) >= 1

    def test_detects_chapter_regression(self):
        from quality_checks import check_timeline
        timeline = [
            {"tick": 1, "name": "First", "event_references": [], "source_chapter": "5"},
            {"tick": 2, "name": "Second", "event_references": [], "source_chapter": "3"},
        ]
        issues = check_timeline(timeline, [])
        reg = [i for i in issues if "chapter regression" in i.get("detail", "")]
        assert len(reg) >= 1

    def test_valid_timeline_no_issues(self):
        from quality_checks import check_timeline
        timeline = [
            {"tick": 1, "name": "First", "event_references": [], "source_chapter": "1"},
            {"tick": 2, "name": "Second", "event_references": [], "source_chapter": "2"},
            {"tick": 3, "name": "Third", "event_references": [], "source_chapter": "3"},
        ]
        issues = check_timeline(timeline, [])
        assert len(issues) == 0


class TestChapterConflicts:
    def test_detects_chapter_range_inversion(self):
        from quality_checks import check_chapters
        chars = [{"name": "Bad", "uuid": "001", "source_chapter_start": "10", "source_chapter_end": "5"}]
        issues = check_chapters(chars, [], [], [], [])
        inv = [i for i in issues if "start (10) > end (5)" in i.get("detail", "")]
        assert len(inv) >= 1

    def test_detects_character_before_first_appearance(self):
        from quality_checks import check_chapters
        chars = [{"name": "Alice", "uuid": "001", "source_chapter_start": "3"}]
        events = [{"name": "EarlyEvent", "chapter": "1", "participants": ["Alice"]}]
        issues = check_chapters(chars, [], events, [], [])
        early = [i for i in issues if "before first appearance" in i.get("detail", "")]
        assert len(early) >= 1

    def test_detects_wide_chapter_range(self):
        from quality_checks import check_chapters
        chars = [{"name": "Old", "uuid": "001", "source_chapter_start": "1", "source_chapter_end": "99"}]
        issues = check_chapters(chars, [], [], [], [])
        wide = [i for i in issues if "very wide" in i.get("detail", "")]
        assert len(wide) >= 1


class TestQualityReport:
    def test_report_generates(self):
        from quality_checks import run_quality_checks, save_report
        report = run_quality_checks()
        assert "summary" in report
        assert "issues" in report
        assert "quality_score" in report["summary"]
        assert report["summary"]["quality_score"] >= 0

    def test_report_saves_to_json(self, tmp_path):
        from quality_checks import run_quality_checks, save_report
        report = run_quality_checks()
        p = save_report(report, path=str(tmp_path / "test_report.json"))
        with open(p, encoding="utf-8") as f:
            loaded = json.load(f)
        assert loaded["summary"]["total_issues"] == report["summary"]["total_issues"]

    def test_score_calculation(self):
        from quality_checks import _compute_score
        assert _compute_score({}) == 100
        assert _compute_score({"error": 1}) == 90
        assert _compute_score({"error": 1, "warning": 2}) == 84
        assert _compute_score({"info": 5}) == 95

