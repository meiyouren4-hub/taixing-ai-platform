"""Parse source files (TXT, CSV, JSON) into raw entity records."""
import csv, json
from typing import Any

def parse_txt(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    return {"raw_text": text, "format": "txt", "source": path}

def parse_csv(path: str) -> dict[str, Any]:
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return {"rows": rows, "format": "csv", "source": path}

def parse_json(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {"data": data, "format": "json", "source": path}

def parse(source: str) -> dict[str, Any]:
    if source.endswith(".txt"):
        return parse_txt(source)
    elif source.endswith(".csv"):
        return parse_csv(source)
    elif source.endswith(".json"):
        return parse_json(source)
    raise ValueError(f"Unsupported format: {source}")
