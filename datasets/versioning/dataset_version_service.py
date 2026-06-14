#!/usr/bin/env python3
"""Dataset Version Manager — version creation, rollback, diff.

Usage:
    from dataset_version_service import DatasetVersionManager
    mgr = DatasetVersionManager()
    mgr.create_version("Initial commit")
    mgr.create_version("Added Lu Yin backstory")
    diff = mgr.diff("v1", "v2")
    mgr.rollback("v1")
"""
import json, os, shutil, copy
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional


# ============================================================
# Constants
# ============================================================

DATASETS_DIR = Path(__file__).resolve().parent.parent  # datasets/
VERSIONS_DIR = DATASETS_DIR / "versioning" / "versions"
METADATA_FILE = VERSIONS_DIR / "_metadata.json"

ENTITY_TYPES = ["characters", "factions", "events", "locations", "timeline", "lore"]


# ============================================================
# Helpers
# ============================================================

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _load_current_dataset(entity_type: str) -> list[dict]:
    """Load the current dataset file for an entity type."""
    path = DATASETS_DIR / entity_type / (entity_type + "_v1.json")
    data = _load_json(path)
    key = entity_type  # "characters", "factions", etc.
    if key == "timeline":
        key = "timeline"
    return data.get(key, data.get("timeline", []))


def _entity_key(e: dict) -> str:
    """Get a stable key for an entity (name or uuid)."""
    return e.get("name", e.get("uuid", ""))


def _diff_list(old_list: list[dict], new_list: list[dict]) -> dict:
    """Compare two lists of entities by name key.

    Returns:
        added:   entities in new but not old
        removed: entities in old but not new
        changed: entities in both but with different content
    """
    old_map = {_entity_key(e): e for e in old_list}
    new_map = {_entity_key(e): e for e in new_list}

    old_keys = set(old_map.keys())
    new_keys = set(new_map.keys())

    added_keys = new_keys - old_keys
    removed_keys = old_keys - new_keys
    common_keys = old_keys & new_keys

    added = [new_map[k] for k in sorted(added_keys)]
    removed = [old_map[k] for k in sorted(removed_keys)]

    changed = []
    for key in sorted(common_keys):
        if json.dumps(old_map[key], sort_keys=True) != json.dumps(new_map[key], sort_keys=True):
            changed.append({
                "name": key,
                "old": old_map[key],
                "new": new_map[key],
            })

    return {
        "added": added,
        "removed": removed,
        "changed": changed,
        "stats": {
            "added": len(added),
            "removed": len(removed),
            "changed": len(changed),
        },
    }


# ============================================================
# DatasetVersionManager
# ============================================================

class DatasetVersionManager:
    """Manages versioned snapshots of canonical datasets."""

    def __init__(self, versions_dir: Optional[Path] = None):
        self.versions_dir = Path(versions_dir) if versions_dir else VERSIONS_DIR
        self.versions_dir.mkdir(parents=True, exist_ok=True)
        self._metadata = self._load_metadata()

    # --------------- Metadata ---------------

    def _load_metadata(self) -> list[dict]:
        metadata_path = self.versions_dir / "_metadata.json"
        return _load_json(metadata_path).get("versions", [])

    def _save_metadata(self) -> None:
        metadata_path = self.versions_dir / "_metadata.json"
        _save_json(metadata_path, {"versions": self._metadata})

    def list_versions(self) -> list[dict]:
        """Return all versions with metadata."""
        return list(self._metadata)

    def get_version(self, version_id: str) -> Optional[dict]:
        """Get metadata for a specific version."""
        for v in self._metadata:
            if v["version_id"] == version_id:
                return v
        return None

    # --------------- Version Creation ---------------

    def create_version(self, message: str = "") -> dict:
        """Snapshot all current datasets into a new version.

        Returns version metadata dict including version_id, timestamp,
        entity counts, and snapshot path.
        """
        # Determine next version number
        if self._metadata:
            last_id = self._metadata[-1]["version_id"]
            prev_num = int(last_id.lstrip("v"))
            version_num = prev_num + 1
        else:
            version_num = 1

        version_id = "v%d" % version_num

        # Snapshot entity counts
        counts = {}
        snapshots = {}
        for etype in ENTITY_TYPES:
            entities = _load_current_dataset(etype)
            counts[etype] = len(entities)
            snapshots[etype] = copy.deepcopy(entities)

        # Build metadata
        meta = {
            "version_id": version_id,
            "version_number": version_num,
            "created_at": _now(),
            "message": message or "Version %s" % version_id,
            "entity_counts": counts,
            "total_entities": sum(counts.values()),
            "snapshot_path": str(self.versions_dir / ("snapshot_%s.json" % version_id)),
        }

        # Save snapshot
        _save_json(Path(meta["snapshot_path"]), {
            "version_id": version_id,
            "created_at": meta["created_at"],
            "message": meta["message"],
            "entity_counts": counts,
            "datasets": snapshots,
        })

        # Append metadata
        self._metadata.append(meta)
        self._save_metadata()

        return meta

    # --------------- Rollback ---------------

    def rollback(self, version_id: str, message: str = "") -> dict:
        """Restore datasets to a previous version's state.

        Creates a NEW version (not destructive) with the restored data,
        then writes it to the canonical dataset files.

        Args:
            version_id: The version to restore from.
            message:    Optional commit message for the rollback.

        Returns:
            Metadata dict of the newly created rollback version.
        """
        target = self.get_version(version_id)
        if not target:
            raise ValueError("Version '%s' not found" % version_id)

        # Load snapshot
        snap_path = Path(target["snapshot_path"])
        if not snap_path.exists():
            raise ValueError("Snapshot file for version '%s' not found at %s" % (version_id, snap_path))

        snapshot = _load_json(snap_path)
        datasets = snapshot.get("datasets", {})

        if not datasets:
            raise ValueError("Snapshot for version '%s' contains no dataset data" % version_id)

        # Write to canonical dataset files
        rollback_counts = {}
        for etype in ENTITY_TYPES:
            entities = datasets.get(etype, [])
            rollback_counts[etype] = len(entities)

            # Read current file to preserve wrapping metadata
            file_path = DATASETS_DIR / etype / (etype + "_v1.json")
            if file_path.exists():
                current = _load_json(file_path)
                current[etype if etype != "timeline" else "timeline"] = entities
                _save_json(file_path, current)
            else:
                # Create new file
                _save_json(file_path, {
                    "version": "1.0",
                    "entity_type": etype.capitalize() if etype != "timeline" else "Timeline",
                    "count": len(entities),
                    etype: entities,
                })

        # Create new version recording this rollback
        rollback_message = message or "Rollback to %s" % version_id
        new_version = self.create_version(message=rollback_message)

        return new_version

    # --------------- Diff ---------------

    def diff(self, version_a: str, version_b: str) -> dict:
        """Compare two versions and return structured diff.

        For each entity type, shows:
          - added:   entities present in B but not A
          - removed: entities present in A but not B
          - changed: entities present in both but with different data

        Returns:
            Dict with per-type diffs and summary stats.
        """
        snap_a = self._load_snapshot(version_a)
        snap_b = self._load_snapshot(version_b)

        if snap_a is None:
            raise ValueError("Snapshot for version '%s' not found" % version_a)
        if snap_b is None:
            raise ValueError("Snapshot for version '%s' not found" % version_b)

        ds_a = snap_a.get("datasets", {})
        ds_b = snap_b.get("datasets", {})

        type_diffs = {}
        total_added = 0
        total_removed = 0
        total_changed = 0

        for etype in ENTITY_TYPES:
            old_list = ds_a.get(etype, [])
            new_list = ds_b.get(etype, [])
            diff_result = _diff_list(old_list, new_list)
            type_diffs[etype] = diff_result
            total_added += diff_result["stats"]["added"]
            total_removed += diff_result["stats"]["removed"]
            total_changed += diff_result["stats"]["changed"]

        return {
            "version_a": version_a,
            "version_b": version_b,
            "timestamp": _now(),
            "type_diffs": type_diffs,
            "summary": {
                "total_added": total_added,
                "total_removed": total_removed,
                "total_changed": total_changed,
                "total_changes": total_added + total_removed + total_changed,
            },
        }

    def _load_snapshot(self, version_id: str) -> Optional[dict]:
        """Load snapshot data for a version."""
        meta = self.get_version(version_id)
        if not meta:
            return None
        snap_path = Path(meta["snapshot_path"])
        if not snap_path.exists():
            return None
        return _load_json(snap_path)

    # --------------- Helper: compare current to version ---------------

    def diff_current(self, version_id: str) -> dict:
        """Compare current datasets against a specific version."""
        snap = self._load_snapshot(version_id)
        if snap is None:
            raise ValueError("Snapshot for version '%s' not found" % version_id)

        # Build a temporary "current" snapshot
        current_snap = {
            "datasets": {},
        }
        for etype in ENTITY_TYPES:
            current_snap["datasets"][etype] = _load_current_dataset(etype)

        ds_a = snap.get("datasets", {})
        ds_b = current_snap["datasets"]

        type_diffs = {}
        total_added = 0
        total_removed = 0
        total_changed = 0

        for etype in ENTITY_TYPES:
            old_list = ds_a.get(etype, [])
            new_list = ds_b.get(etype, [])
            diff_result = _diff_list(old_list, new_list)
            type_diffs[etype] = diff_result
            total_added += diff_result["stats"]["added"]
            total_removed += diff_result["stats"]["removed"]
            total_changed += diff_result["stats"]["changed"]

        return {
            "version_a": version_id,
            "version_b": "current",
            "timestamp": _now(),
            "type_diffs": type_diffs,
            "summary": {
                "total_added": total_added,
                "total_removed": total_removed,
                "total_changed": total_changed,
                "total_changes": total_added + total_removed + total_changed,
            },
        }


# ============================================================
# CLI
# ============================================================

def print_diff(diff_result: dict) -> None:
    """Pretty-print a diff result to console."""
    s = diff_result["summary"]
    print("")
    print("=" * 50)
    print("DIFF: %s vs %s" % (diff_result["version_a"], diff_result["version_b"]))
    print("=" * 50)
    print("Summary: %d added, %d removed, %d changed" % (
        s["total_added"], s["total_removed"], s["total_changed"]))
    print("")

    for etype, diff_data in sorted(diff_result["type_diffs"].items()):
        st = diff_data["stats"]
        if st["added"] or st["removed"] or st["changed"]:
            print("  %s:" % etype.capitalize())
            if st["added"]:
                print("    + Added (%d): %s" % (st["added"],
                      ", ".join(e.get("name", "?") for e in diff_data["added"])))
            if st["removed"]:
                print("    - Removed (%d): %s" % (st["removed"],
                      ", ".join(e.get("name", "?") for e in diff_data["removed"])))
            if st["changed"]:
                for c in diff_data["changed"]:
                    print("    ~ Changed: %s" % c["name"])
            print("")


if __name__ == "__main__":
    import sys
    mgr = DatasetVersionManager()

    if len(sys.argv) < 2:
        print("Usage: python dataset_version_service.py <command> [args]")
        print("")
        print("Commands:")
        print("  create [message]    Create new version snapshot")
        print("  list                List all versions")
        print("  info <version>      Show version info")
        print("  diff <vA> <vB>      Diff two versions")
        print("  diff-current <v>    Diff current vs version")
        print("  rollback <version>  Rollback to version")
        sys.exit(0)

    cmd = sys.argv[1]

    if cmd == "create":
        msg = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else ""
        v = mgr.create_version(message=msg)
        print("Created version: %s" % v["version_id"])
        print("  Total entities: %d" % v["total_entities"])
        print("  Message: %s" % v["message"])
        print("  Path: %s" % v["snapshot_path"])

    elif cmd == "list":
        versions = mgr.list_versions()
        if not versions:
            print("No versions found. Create one with: python dataset_version_service.py create")
        else:
            print("Versions:")
            for v in versions:
                print("  %s  %s  [%d entities]  %s" % (
                    v["version_id"], v["created_at"][:19],
                    v["total_entities"], v["message"]))

    elif cmd == "info":
        if len(sys.argv) < 3:
            print("Usage: python dataset_version_service.py info <version>")
            sys.exit(1)
        vid = sys.argv[2]
        v = mgr.get_version(vid)
        if not v:
            print("Version '%s' not found" % vid)
        else:
            print("Version: %s" % v["version_id"])
            print("  Created: %s" % v["created_at"])
            print("  Message: %s" % v["message"])
            print("  Entities: %s" % json.dumps(v["entity_counts"]))
            print("  Total:   %d" % v["total_entities"])
            print("  Snapshot: %s" % v["snapshot_path"])

    elif cmd == "diff":
        if len(sys.argv) < 4:
            print("Usage: python dataset_version_service.py diff <vA> <vB>")
            sys.exit(1)
        va, vb = sys.argv[2], sys.argv[3]
        result = mgr.diff(va, vb)
        print_diff(result)

    elif cmd == "diff-current":
        if len(sys.argv) < 3:
            print("Usage: python dataset_version_service.py diff-current <version>")
            sys.exit(1)
        vid = sys.argv[2]
        result = mgr.diff_current(vid)
        print_diff(result)

    elif cmd == "rollback":
        if len(sys.argv) < 3:
            print("Usage: python dataset_version_service.py rollback <version>")
            sys.exit(1)
        vid = sys.argv[2]
        msg = " ".join(sys.argv[3:]) if len(sys.argv) > 3 else ""
        v = mgr.rollback(vid, message=msg)
        print("Rollback complete: created %s" % v["version_id"])
        print("  Datasets restored to state of %s" % vid)
        print("  Message: %s" % v["message"])

    else:
        print("Unknown command: %s" % cmd)
        sys.exit(1)
