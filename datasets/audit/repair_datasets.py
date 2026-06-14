#!/usr/bin/env python3
"""Repair datasets - fixes orphan references and missing relationships.
Usage: python datasets/audit/repair_datasets.py
"""
import json, shutil
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent / "datasets"

def backup(path):
    bak = path.with_suffix(path.suffix + ".bak")
    if not bak.exists():
        shutil.copy2(path, bak)
        print(f"  Backup: {bak}")

def load(name):
    p = BASE / name / (name + "_v1.json")
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    for v in d.values():
        if isinstance(v, list):
            return d, v, p
    return d, [], p

def save(d, p):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2, ensure_ascii=False)
    print(f"  Saved: {p}")

print("=== DATASET REPAIR SCRIPT ===")
print()

print("[1/3] Adding missing locations...")
ld, locs, lp = load("locations")
existing = {l["name"] for l in locs}
new_items = [
    {"uuid": "d4e5f6a7-0101-4000-8000-000000000101", "name": "Central Planet",
     "aliases": ["Central World"], "location_type": "planet",
     "description": "The central planet of the known galaxy.",
     "source_chapter_start": "1", "source_chapter_end": "ongoing",
     "parent_location": "", "references": {"characters":["Lu Yin","Master Wei"],"factions":["Star Academy"],"events":[]},
     "tags": ["planet","central","academy"]},
    {"uuid": "d4e5f6a7-0102-4000-8000-000000000102", "name": "Asteroid Belt K7",
     "aliases": ["K7 Belt"], "location_type": "space",
     "description": "A dense asteroid belt hiding the Rebel base.",
     "source_chapter_start": "1", "source_chapter_end": "ongoing",
     "parent_location": "", "references": {"characters":["Alice","Charlie"],"factions":["Rebels"],"events":["Rebel Rally"]},
     "tags": ["asteroid","belt","hidden"]},
    {"uuid": "d4e5f6a7-0103-4000-8000-000000000103", "name": "Frontier Planet",
     "aliases": ["Border World"], "location_type": "planet",
     "description": "A remote frontier planet on edge of Empire territory.",
     "source_chapter_start": "1", "source_chapter_end": "ongoing",
     "parent_location": "", "references": {"characters":["Alice","Bob"],"factions":["Empire","Rebels"],"events":["Dawn Battle"]},
     "tags": ["planet","frontier","battlefield"]},
    {"uuid": "d4e5f6a7-0104-4000-8000-000000000104", "name": "Neutral Zone Station",
     "aliases": ["Neutral Station"], "location_type": "station",
     "description": "A neutral space station used for diplomatic meetings.",
     "source_chapter_start": "3", "source_chapter_end": "ongoing",
     "parent_location": "", "references": {"characters":["Master Wei"],"factions":["Council of Elders"],"events":["Council Convenes"]},
     "tags": ["station","neutral","diplomatic"]}
]
for item in new_items:
    if item["name"] not in existing:
        locs.append(item)
        existing.add(item["name"])
        print(f"  Added: {item['name']}")
ld["count"] = len(locs)
for k in ld:
    if isinstance(ld[k], list): ld[k] = locs; break
backup(lp); save(ld, lp)
print(f"  Locations now: {len(locs)}")

print("[2/3] Fixing Dawn Battle...")
ed, events, ep = load("events")
for ev in events:
    if ev["name"] == "Dawn Battle":
        if "Lu Yin" not in ev.get("participants", []):
            ev["participants"].append("Lu Yin")
        refs = ev.setdefault("references", {})
        chars_ref = refs.setdefault("characters", [])
        if "Lu Yin" not in chars_ref:
            chars_ref.append("Lu Yin")
        print(f"  Added Lu Yin to Dawn Battle")
        break
backup(ep); save(ed, ep)

print("[3/3] Fixing Council of Elders members...")
cd, chars, cp = load("characters")
for c in chars:
    if c["name"] == "Master Wei":
        refs = c.setdefault("references", {})
        facs = refs.setdefault("factions", [])
        if "Council of Elders" not in facs:
            facs.append("Council of Elders")
            print(f"  Added Council of Elders to Master Wei")
        break
backup(cp); save(cd, cp)

print()
print("=== ALL REPAIRS COMPLETE ===")
