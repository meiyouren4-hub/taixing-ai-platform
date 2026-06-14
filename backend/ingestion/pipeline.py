"""Ingestion pipeline orchestrator."""
import logging
from typing import Optional
from ingestion.parser.txt_parser import parse_txt, parse_txt_stream
from ingestion.parser.csv_parser import parse_csv, parse_csv_stream
from ingestion.parser.json_parser import parse_json, parse_json_data
from ingestion.normalizer import normalize
from ingestion.resolver.deduplicator import deduplicate
from ingestion.resolver.entity_resolver import resolve_entities
from ingestion.loaders.postgres_loader import save_to_postgres
from ingestion.loaders.neo4j_loader import save_relations_to_neo4j
from ingestion.loaders.world_loader import load_to_worldstate
logger = logging.getLogger(__name__)


def run_pipeline(filepath: str = "", file_format: str = "",
                 data: Optional[dict] = None, source_lines=None,
                 save_to_db: bool = True, save_to_graph: bool = True) -> dict:
    """Run the full ingestion pipeline. Parse -> Normalize -> Dedup -> Resolve -> Save."""
    results = {"steps": [], "errors": []}
    if data is not None:
        parsed = data
        results["steps"].append({"step": "parse", "source": "direct", "status": "skipped"})
    elif source_lines is not None:
        parsed = parse_txt_stream(source_lines)
        results["steps"].append({"step": "parse", "source": "txt_stream", "status": "ok", "counts": _count_entities(parsed)})
    elif filepath:
        fmt = file_format or _detect_format(filepath)
        parsers = {"txt": parse_txt, "csv": parse_csv, "json": parse_json}
        parser = parsers.get(fmt)
        if not parser: raise ValueError(f"Unsupported format: {fmt}")
        parsed = parser(filepath)
        results["steps"].append({"step": "parse", "format": fmt, "status": "ok", "counts": _count_entities(parsed)})
    else:
        raise ValueError("Provide filepath, data dict, or source_lines")
    normalized = normalize(parsed)
    results["steps"].append({"step": "normalize", "status": "ok", "counts": _count_entities(normalized)})
    deduplicated = deduplicate(normalized)
    dedup_counts = _count_entities(deduplicated)
    original_counts = _count_entities(normalized)
    removed = {k: original_counts.get(k, 0) - dedup_counts.get(k, 0) for k in dedup_counts}
    results["steps"].append({"step": "deduplicate", "status": "ok", "counts": dedup_counts, "removed": removed})
    resolved = resolve_entities(deduplicated)
    results["steps"].append({"step": "resolve", "status": "ok", "counts": _count_entities(resolved)})
    if save_to_db:
        try:
            db_stats = save_to_postgres(resolved)
            results["steps"].append({"step": "save_postgres", "status": "ok", "stats": db_stats})
        except Exception as exc:
            logger.error("Postgres save failed: %s", exc)
            results["steps"].append({"step": "save_postgres", "status": "error", "error": str(exc)})
            results["errors"].append(str(exc))
    else:
        results["steps"].append({"step": "save_postgres", "status": "skipped"})
    if save_to_graph:
        try:
            graph_stats = save_relations_to_neo4j(resolved)
            results["steps"].append({"step": "save_neo4j", "status": "ok", "stats": graph_stats})
        except Exception as exc:
            logger.error("Neo4j save failed: %s", exc)
            results["steps"].append({"step": "save_neo4j", "status": "error", "error": str(exc)})
            results["errors"].append(str(exc))
    else:
        results["steps"].append({"step": "save_neo4j", "status": "skipped"})

    # --- Step 7: Load into WorldState (for GraphRAG, Chat, World Engine) ---
    try:
        ws_stats = load_to_worldstate(resolved)
        results["steps"].append({"step": "load_worldstate", "status": "ok", "stats": ws_stats})
    except Exception as exc:
        logger.error("WorldState load failed: %s", exc)
        results["steps"].append({"step": "load_worldstate", "status": "error", "error": str(exc)})
        results["errors"].append(str(exc))
    results["status"] = "error" if results["errors"] else "ok"
    results["total_entities"] = _count_entities(resolved)
    return results


def run_pipeline_from_data(data: dict, save_to_db=True, save_to_graph=True) -> dict:
    return run_pipeline(data=data, save_to_db=save_to_db, save_to_graph=save_to_graph)


def _detect_format(filepath: str) -> str:
    ext = filepath.rsplit(".", 1)[-1].lower() if "." in filepath else ""
    return ext if ext in ("txt", "csv", "json") else ext


def _count_entities(data: dict) -> dict:
    return {k: len(v) for k, v in data.items() if isinstance(v, list)}
