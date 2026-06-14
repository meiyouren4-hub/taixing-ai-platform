"""TXT file parser for character/faction/event data."""
from typing import Iterator


def parse_txt(filepath: str) -> dict:
    """Parse a structured .txt file into entities."""
    with open(filepath, 'r', encoding='utf-8') as f:
        return parse_txt_stream(iter(f.readlines()))


def parse_txt_stream(lines: Iterator[str]) -> dict:
    """Parse lines from an iterator (e.g. uploaded file)."""
    result = {"characters": [], "factions": [], "events": [],
              "relations": [], "locations": [], "lore": []}
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('[Character]'):
            parts = line[11:].strip().split('|')
            if parts:
                result["characters"].append({
                    "name": parts[0].strip(),
                    "faction": parts[1].strip() if len(parts) > 1 else "",
                    "description": parts[2].strip() if len(parts) > 2 else "",
                    "power_level": _to_int(parts[3]) if len(parts) > 3 else 50,
                })
        elif line.startswith('[Faction]'):
            parts = line[9:].strip().split('|')
            if parts:
                result["factions"].append({
                    "name": parts[0].strip(),
                    "leader": parts[1].strip() if len(parts) > 1 else "",
                    "description": parts[2].strip() if len(parts) > 2 else "",
                })
        elif line.startswith('[Event]'):
            parts = line[7:].strip().split('|')
            if parts:
                result["events"].append({
                    "name": parts[0].strip(),
                    "chapter": parts[1].strip() if len(parts) > 1 else "",
                    "description": parts[2].strip() if len(parts) > 2 else "",
                    'participants': [p.strip() for p in parts[3].split(',')] if len(parts) > 3 else [],
                })
        elif line.startswith('[Relation]'):
            parts = line[10:].strip().split('|')
            if parts and len(parts) >= 3:
                result["relations"].append({
                    "source": parts[0].strip(),
                    "target": parts[1].strip(),
                    "type": parts[2].strip().upper(),
                    "context": parts[3].strip() if len(parts) > 3 else "",
                })
        elif line.startswith('[Location]'):
            parts = line[10:].strip().split('|')
            if parts:
                result["locations"].append({
                    "name": parts[0].strip(),
                    "location_type": parts[1].strip() if len(parts) > 1 else "",
                    "parent_location": parts[2].strip() if len(parts) > 2 else "",
                    "description": parts[3].strip() if len(parts) > 3 else "",
                })
        elif line.startswith('[Lore]'):
            parts = line[6:].strip().split('|')
            if parts:
                result["lore"].append({
                    "name": parts[0].strip(),
                    "content": parts[1].strip() if len(parts) > 1 else "",
                    "category": parts[2].strip() if len(parts) > 2 else "general",
                })
    return result


def _to_int(val) -> int:
    try:
        return int(val)
    except (ValueError, TypeError):
        return 50
