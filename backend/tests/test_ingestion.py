"""Tests for ingestion pipeline."""
import pytest
from ingestion.parser.txt_parser import parse_txt_stream, parse_txt
from ingestion.parser.csv_parser import parse_csv_stream, parse_csv
from ingestion.parser.json_parser import parse_json_data, parse_json
from ingestion.normalizer import normalize
from ingestion.resolver.deduplicator import deduplicate
from ingestion.resolver.entity_resolver import resolve_entities
from ingestion.pipeline import run_pipeline


class TestTxtParser:
    def test_parse_characters(self):
        lines = iter(["[Character] Alice | Rebels | Brave leader | 80"])
        result = parse_txt_stream(lines)
        assert len(result["characters"]) == 1
        assert result["characters"][0]["name"] == "Alice"
        assert result["characters"][0]["faction"] == "Rebels"
        assert result["characters"][0]["power_level"] == 80

    def test_parse_factions(self):
        lines = iter(["[Faction] Rebels | Alice | Freedom fighters"])
        result = parse_txt_stream(lines)
        assert result["factions"][0]["name"] == "Rebels"
        assert result["factions"][0]["leader"] == "Alice"

    def test_parse_events(self):
        lines = iter(["[Event] Battle | 1 | First clash | Alice,Bob"])
        result = parse_txt_stream(lines)
        e = result["events"][0]
        assert e["name"] == "Battle"
        assert e["chapter"] == "1"
        assert "Alice" in e["participants"]

    def test_parse_relations(self):
        lines = iter(["[Relation] Alice | Rebels | BELONGS_TO | "])
        result = parse_txt_stream(lines)
        r = result["relations"][0]
        assert r["source"] == "Alice"
        assert r["target"] == "Rebels"
        assert r["type"] == "BELONGS_TO"

    def test_parse_locations(self):
        lines = iter(["[Location] Capital | city | Crownlands | The royal city"])
        result = parse_txt_stream(lines)
        loc = result["locations"][0]
        assert loc["name"] == "Capital"
        assert loc["location_type"] == "city"
        assert loc["parent_location"] == "Crownlands"

    def test_parse_lore(self):
        lines = iter(["[Lore] Prophecy | The prophecy says | prophecy"])
        result = parse_txt_stream(lines)
        l = result["lore"][0]
        assert l["name"] == "Prophecy"
        assert l["category"] == "prophecy"

    def test_empty_lines_ignored(self):
        lines = iter(["", "   ", "# comment", "[Character] Alice | Rebels | Desc"])
        result = parse_txt_stream(lines)
        assert len(result["characters"]) == 1


class TestCsvParser:
    def test_parse_characters(self):
        csv_data = "type,name,faction,description,power_level\ncharacter,Alice,Rebels,Leader,80"
        result = parse_csv_stream(csv_data)
        assert len(result["characters"]) == 1
        assert result["characters"][0]["name"] == "Alice"


class TestJsonParser:
    def test_parse_characters(self):
        data = {"characters": [{"name": "Alice", "faction": "Rebels"}]}
        result = parse_json_data(data)
        assert len(result["characters"]) == 1


class TestNormalizer:
    def test_normalize_character_defaults(self):
        data = {"characters": [{"name": "  alice  "}], "factions": [], "events": [], "relations": [], "locations": [], "lore": []}
        result = normalize(data)
        c = result["characters"][0]
        assert c["name"] == "Alice"
        assert c["power_level"] == 50
        assert c["morale"] == 50


class TestDeduplicator:
    def test_dedup_by_name(self):
        data = {"characters": [{"name": "Alice"}, {"name": "Alice"}], "factions": [], "events": [], "relations": [], "locations": [], "lore": []}
        result = deduplicate(data)
        assert len(result["characters"]) == 1

    def test_dedup_relations_by_key(self):
        data = {"characters": [], "factions": [], "events": [], "locations": [], "lore": [],
                "relations": [
                    {"source": "Alice", "target": "Rebels", "type": "BELONGS_TO"},
                    {"source": "Alice", "target": "Rebels", "type": "BELONGS_TO"},
                ]}
        result = deduplicate(data)
        assert len(result["relations"]) == 1


class TestEntityResolver:
    def test_resolve_known_participants(self):
        data = {"characters": [{"name": "Alice"}], "factions": [{"name": "Rebels"}], "events": [{"name": "Battle", "participants": ["Alice"]}], "relations": [], "locations": [], "lore": []}
        result = resolve_entities(data)
        assert len(result["events"][0]["participants"]) == 1


class TestPipeline:
    def test_full_pipeline_no_db(self):
        data = {"characters": [{"name": "Alice"}], "factions": [{"name": "Rebels"}], "events": [], "relations": [], "locations": [], "lore": []}
        result = run_pipeline(data=data, save_to_db=False, save_to_graph=False)
        assert result["status"] == "ok"
        assert len(result["steps"]) == 7

    def test_full_pipeline_with_txt(self):
        lines = iter(["[Character] Alice | Rebels | Leader | 80"])
        result = run_pipeline(source_lines=lines, save_to_db=False, save_to_graph=False)
        assert result["status"] == "ok"
        assert result["steps"][0]["source"] == "txt_stream"
