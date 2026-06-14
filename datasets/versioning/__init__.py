"""Taixing Dataset Version Manager.

Features:
  - Version creation (snapshot all canonical datasets)
  - Rollback to any previous version
  - Diff between versions (added, removed, changed entities)

Usage:
    from dataset_version_service import DatasetVersionManager
    mgr = DatasetVersionManager()
    v1 = mgr.create_version("Initial dataset")
    v2 = mgr.create_version("Added new characters")
    diff = mgr.diff(v1["version_id"], v2["version_id"])
    mgr.rollback(v1["version_id"])
"""
