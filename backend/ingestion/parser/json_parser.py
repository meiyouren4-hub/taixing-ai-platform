"""JSON file parser for entity data."""
import json


def parse_json(filepath: str) -> dict:
    """Parse a JSON file with entity data."""
    with open(filepath, "r", encoding="utf-8") as f:
        return parse_json_data(json.load(f))


def parse_json_data(data: dict) -> dict:
    """Parse a dict already loaded from JSON."""
    result = {"characters": [], "factions": [], "events": [],
              "relations": [], "locations": [], "lore": []}
    for key, items in data.items():
        key_lower = key.lower()
        if key_lower in result and isinstance(items, list):
            result[key_lower] = items
    return result
