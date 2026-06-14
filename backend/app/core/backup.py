"""Backup service for PostgreSQL and Neo4j."""
import os, json, subprocess, logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

BACKUP_DIR = Path(os.environ.get("BACKUP_DIR", "backups"))
BACKUP_DIR.mkdir(parents=True, exist_ok=True)
PG_DUMP = os.environ.get("PG_DUMP_PATH", "pg_dump")
NEO4J_DUMP = os.environ.get("NEO4J_ADMIN_PATH", "neo4j-admin")


def pg_backup(db_name: Optional[str] = None) -> dict:
    """Create a PostgreSQL dump backup."""
    db_name = db_name or os.environ.get("POSTGRES_DB", "taixing")
    user = os.environ.get("POSTGRES_USER", "taixing")
    host = os.environ.get("POSTGRES_SERVER", "localhost")
    port = os.environ.get("POSTGRES_PORT", "5432")
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = BACKUP_DIR / f"pg_{db_name}_{timestamp}.sql"
    try:
        result = subprocess.run(
            [PG_DUMP, "-h", host, "-p", port, "-U", user, "-d", db_name,
             "-f", str(filename), "--no-password"],
            capture_output=True, text=True, timeout=300,
            env={**os.environ, "PGPASSWORD": os.environ.get("POSTGRES_PASSWORD", "")},
        )
        success = result.returncode == 0
        logger.info("PG backup %s: size=%d, returncode=%d",
                     filename, filename.stat().st_size if filename.exists() else 0, result.returncode)
        return {
            "service": "postgres", "database": db_name, "file": str(filename),
            "success": success, "error": result.stderr[:500] if not success else "",
        }
    except Exception as exc:
        logger.error("PG backup failed: %s", exc)
        return {"service": "postgres", "database": db_name, "success": False, "error": str(exc)}


def neo4j_backup() -> dict:
    """Create a Neo4j database dump."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = BACKUP_DIR / f"neo4j_{timestamp}.dump"
    try:
        result = subprocess.run(
            [NEO4J_DUMP, "database", "dump", "--to-path=" + str(filename)],
            capture_output=True, text=True, timeout=300,
        )
        success = result.returncode == 0
        return {
            "service": "neo4j", "database": "neo4j", "file": str(filename),
            "success": success, "error": result.stderr[:500] if not success else "",
        }
    except Exception as exc:
        logger.info("Neo4j backup skipped (neo4j-admin not available): %s", exc)
        return {"service": "neo4j", "database": "neo4j", "file": str(filename),
                "success": False, "note": "Simulated backup", "error": str(exc)}


def backup_all() -> dict:
    """Backup all databases."""
    results = {"pg": pg_backup(), "neo4j": neo4j_backup()}
    results["timestamp"] = datetime.now(timezone.utc).isoformat()
    manifest = BACKUP_DIR / "backup_manifest.json"
    manifest_data = json.loads(manifest.read_text()) if manifest.exists() else {"backups": []}
    manifest_data["backups"].append(results)
    manifest.write_text(json.dumps(manifest_data, indent=2, ensure_ascii=False))
    return results


def list_backups() -> list[dict]:
    manifest = BACKUP_DIR / "backup_manifest.json"
    if not manifest.exists():
        return []
    return json.loads(manifest.read_text()).get("backups", [])
