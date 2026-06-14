#!/usr/bin/env python3
"""Canonical dataset validator — cross-entity reference checker."""
import json, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

def load(name):
    p = BASE / name / (name + "_v1.json")
    if p.exists():
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return {}

def main():
    datasets = {}
    for t in ["characters","factions","events","locations","timeline","lore"]:
        d = load(t)
        datasets[t] = d.get(t, d.get("timeline", []))  # timeline uses "timeline" key
    
    errors = []
    
    # Build name index
    all_names = {}
    for t, ds in datasets.items():
        all_names[t] = {e["name"] for e in ds if "name" in e}
    
    # Check UUID uniqueness
    all_uuids = {}
    for t, ds in datasets.items():
        for e in ds:
            uid = e.get("uuid")
            if uid:
                if uid in all_uuids:
                    errors.append("[ERROR] G001: Duplicate UUID %s: %s and %s:%s" % (uid, all_uuids[uid], t, e.get("name")))
                all_uuids[uid] = "%s:%s" % (t, e.get("name"))
    
    # Cross-reference checks
    for t, ds in datasets.items():
        for e in ds:
            name = e.get("name", "")
            # faction reference
            faction = e.get("faction", "")
            if faction and faction not in all_names.get("factions", set()):
                errors.append("[ERROR] XR001: %s:%s references unknown faction '%s'" % (t, name, faction))
            # participants reference
            for p in e.get("participants", []):
                if p and p not in all_names.get("characters", set()):
                    errors.append("[WARN] XR: %s:%s unknown participant '%s'" % (t, name, p))
            # event references in timeline
            for ref in e.get("event_references", []):
                if ref and ref not in all_names.get("events", set()):
                    errors.append("[ERROR] XR: %s:%s unknown event ref '%s'" % (t, name, ref))
    
    # Chapter ordering
    for t, ds in datasets.items():
        for e in ds:
            s = e.get("source_chapter_start", "")
            en = e.get("source_chapter_end", "")
            if s and en and en != "ongoing" and s != "ongoing":
                try:
                    if int(s) > int(en):
                        errors.append("[WARN] G003: %s:%s chapter %s > %s" % (t, e.get("name"), s, en))
                except ValueError:
                    pass
    
    if not errors:
        print("VALIDATION PASSED: No issues found.")
        return 0
    
    has_error = any(e.startswith("[ERROR]") for e in errors)
    print("VALIDATION: %d issues%s" % (len(errors), " (FATAL)" if has_error else ""))
    for e in errors:
        print("  " + e)
    return 1 if has_error else 0

if __name__ == "__main__":
    sys.exit(main())
