"""Pipeline orchestrator — parse -> normalize -> deduplicate -> resolve -> load."""
from typing import Any

def run_ingestion(source: str = "", data: dict = None, save_to_db: bool = True, save_to_graph: bool = True) -> dict:
    steps = []
    counts = {}
    if source:
        from ingestion.parser import parse
        raw = parse(source)
    elif data:
        raw = {"data": data, "format": "json", "source": "memory"}
    else:
        return {"status": "error", "steps": [{"step": "parse", "status": "failed", "error": "No source or data"}]}
    steps.append({"step": "parse", "status": "ok", "format": raw.get("format")})
    from ingestion.normalizer import normalize_character, normalize_event, normalize_faction
    norm = []
    fmt = raw.get("format", "")
    if fmt == "csv":
        for row in raw.get("rows", []):
            norm.append(normalize_character(row))
    elif fmt in ("txt", "json"):
        d = raw.get("data") or {}
        if isinstance(d, dict):
            for c in d.get("characters", []):
                norm.append(normalize_character(c))
            for e in d.get("events", []):
                norm.append(normalize_event(e))
            for f in d.get("factions", []):
                norm.append(normalize_faction(f))
    steps.append({"step": "normalize", "status": "ok", "count": len(norm)})
    counts["normalized"] = len(norm)
    from ingestion.resolver import deduplicate
    deduped = deduplicate(norm)
    removed = len(norm) - len(deduped)
    steps.append({"step": "deduplicate", "status": "ok", "removed": removed})
    counts["deduped"] = len(deduped)
    if save_to_db and deduped:
        try:
            from ingestion.loaders import load_to_postgres
            from app.core.db import SessionLocal
            db = SessionLocal()
            loaded = load_to_postgres(deduped, "character", db)
            db.commit()
            db.close()
            steps.append({"step": "load_db", "status": "ok", "count": len(loaded)})
        except Exception as e:
            steps.append({"step": "load_db", "status": "failed", "error": str(e)})
    if save_to_graph and deduped:
        try:
            for e in deduped:
                from app.core.graph_service import import_character
                import_character(e["name"], e.get("faction", ""), e.get("description", ""))
            steps.append({"step": "load_graph", "status": "ok", "count": len(deduped)})
        except Exception as e:
            steps.append({"step": "load_graph", "status": "failed", "error": str(e)})
    return {"status": "ok", "steps": steps, "total_entities": counts}
