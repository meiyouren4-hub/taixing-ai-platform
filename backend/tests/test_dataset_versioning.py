"""Tests for the Dataset Version Manager."""
import pytest
import json, sys
from pathlib import Path


@pytest.fixture
def mgr(tmp_path):
    """Create a DatasetVersionManager with a temp versions dir."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "datasets" / "versioning"))
    from dataset_version_service import DatasetVersionManager
    vdir = tmp_path / "versions"
    vdir.mkdir()
    return DatasetVersionManager(versions_dir=vdir)


class TestVersionCreation:
    def test_create_first_version(self, mgr):
        v = mgr.create_version("First version")
        assert v["version_id"] == "v1"
        assert v["total_entities"] > 0
        assert Path(v["snapshot_path"]).exists()

    def test_create_second_version_increments(self, mgr):
        mgr.create_version("v1")
        v2 = mgr.create_version("v2")
        assert v2["version_id"] == "v2"
        assert v2["version_number"] == 2

    def test_default_message(self, mgr):
        v = mgr.create_version()
        assert v["message"] == "Version v1"

    def test_list_versions(self, mgr):
        mgr.create_version("First")
        mgr.create_version("Second")
        versions = mgr.list_versions()
        assert len(versions) == 2
        assert versions[0]["version_id"] == "v1"

    def test_get_version(self, mgr):
        created = mgr.create_version("Test")
        fetched = mgr.get_version("v1")
        assert fetched["version_id"] == "v1"

    def test_get_version_not_found(self, mgr):
        assert mgr.get_version("v999") is None


class TestVersionDiff:
    def test_diff_identical_versions(self, mgr):
        mgr.create_version("Baseline")
        mgr.create_version("Same")
        result = mgr.diff("v1", "v2")
        assert result["summary"]["total_changes"] == 0

    def test_diff_detects_added_entity(self, mgr):
        from dataset_version_service import _load_current_dataset
        mgr.create_version("Before")
        from dataset_version_service import DATASETS_DIR
        char_path = DATASETS_DIR / "characters" / "characters_v1.json"
        with open(char_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        data["characters"].append({"name": "DiffTest", "uuid": "dddddddd-dddd-4000-8000-00000000dddd"})
        with open(char_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        mgr.create_version("After")
        result = mgr.diff("v1", "v2")
        assert result["summary"]["total_added"] >= 1
        data["characters"] = [c for c in data["characters"] if c.get("name") != "DiffTest"]
        with open(char_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def test_diff_has_type_diffs(self, mgr):
        mgr.create_version("v1")
        mgr.create_version("v2")
        result = mgr.diff("v1", "v2")
        for etype in ["characters", "factions", "events", "locations", "timeline", "lore"]:
            assert etype in result["type_diffs"]


class TestVersionRollback:
    def test_rollback_creates_new_version(self, mgr):
        from dataset_version_service import _load_current_dataset
        mgr.create_version("Before")
        from dataset_version_service import DATASETS_DIR
        char_path = DATASETS_DIR / "characters" / "characters_v1.json"
        with open(char_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        data["characters"].append({"name": "RollTest", "uuid": "rrrrrrrr-rrrr-4000-8000-00000000rrrr"})
        with open(char_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        mgr.create_version("After")
        roll = mgr.rollback("v1", message="Rollback test")
        assert roll["version_id"] == "v3"
        chars = _load_current_dataset("characters")
        names = [c.get("name") for c in chars]
        assert "RollTest" not in names
        data["characters"] = [c for c in data["characters"] if c.get("name") != "RollTest"]
        with open(char_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def test_rollback_unknown_version(self, mgr):
        with pytest.raises(ValueError, match="not found"):
            mgr.rollback("v999")


class TestDiffCurrent:
    def test_diff_current_no_changes(self, mgr):
        v = mgr.create_version("Baseline")
        result = mgr.diff_current(v["version_id"])
        assert result["summary"]["total_changes"] == 0

    def test_diff_current_has_summary(self, mgr):
        v = mgr.create_version("Baseline")
        result = mgr.diff_current(v["version_id"])
        for k in ["total_added", "total_removed", "total_changed", "total_changes"]:
            assert k in result["summary"]
