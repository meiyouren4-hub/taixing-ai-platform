"""CSV file parser for entity data."""
import csv
import io


def parse_csv(filepath: str) -> dict:
    """Parse a CSV file with entity type column."""
    with open(filepath, 'r', encoding='utf-8') as f:
        return parse_csv_stream(f)


def parse_csv_stream(source) -> dict:
    """Parse CSV from a file-like object or line iterator."""
    if isinstance(source, str):
        source = io.StringIO(source)
    reader = csv.DictReader(source)
    result = {"characters": [], "factions": [], "events": [], "relations": [], "locations": [], "lore": []}
    for row in reader:
        row = {k.strip().lower(): v.strip() for k, v in row.items() if k}
        etype = row.get('type', '').lower()
        if etype == 'character':
            result['characters'].append({'name': row.get('name',''), 'faction': row.get('faction',''),
                'description': row.get('description',''), 'power_level': _to_int(row.get('power_level','50')),
                'morale': _to_int(row.get('morale','50')), 'status': row.get('status','idle')})
        elif etype == 'faction':
            result['factions'].append({'name': row.get('name',''), 'leader': row.get('leader',''),
                'description': row.get('description',''), 'faction_type': row.get('faction_type','')})
        elif etype == 'event':
            result['events'].append({'name': row.get('name',''), 'chapter': row.get('chapter',''),
                'description': row.get('description',''),
                'participants': [p.strip() for p in row.get('participants','').split(';') if p.strip()]})
        elif etype == 'relation':
            result['relations'].append({'source': row.get('source',''), 'target': row.get('target',''),
                'type': row.get('relation_type','').upper(), 'context': row.get('context','')})
        elif etype == 'location':
            result['locations'].append({'name': row.get('name',''), 'location_type': row.get('location_type',''),
                'parent_location': row.get('parent_location',''), 'description': row.get('description','')})
        elif etype == 'lore':
            result['lore'].append({'name': row.get('name',''), 'content': row.get('content',''),
                'category': row.get('category','general'),
                'tags': [t.strip() for t in row.get('tags','').split(';') if t.strip()]})
    return result


def _to_int(val) -> int:
    try:
        return int(val)
    except (ValueError, TypeError):
        return 50
