#!/usr/bin/env python3
"""Data Quality Framework — Taixing AI Platform.

Checks:
  1. Duplicate characters / factions
  2. Missing relations (isolated nodes)
  3. Timeline conflicts (gaps, ordering)
  4. Chapter conflicts (range overlap)
  5. Generates quality_report.json

Usage:
    python datasets/quality/quality_checks.py
    python datasets/quality/quality_checks.py --with-worldstate
"""
import json, sys, os
from pathlib import Path
from collections import defaultdict

BASE = Path(__file__).resolve().parent.parent

# ============================================================
# Data Loaders
# ============================================================

def load_canonical(name):
    """Load a canonical dataset from datasets/<name>/<name>_v1.json"""
    p = BASE / name / (name + "_v1.json")
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    # handle both "characters": [...] and "timeline": [...] key names
    return data.get(name, data.get("timeline", []))

def load_worldstate():
    """Load backend WorldState (in-memory) as a supplemental data source."""
    try:
        sys.path.insert(0, str(BASE.parent / "backend"))
        os.environ.setdefault("ENVIRONMENT", "test")
        from app.core.world_engine import get_state
        return get_state()
    except Exception as e:
        print("  [WARN] Could not load WorldState: %s" % e)
        return None

# ============================================================
# Check 1: Duplicate Detection
# ============================================================

def check_duplicates(characters, factions):
    """Find potential duplicate entities by name similarity."""
    issues = []

    # Exact name duplicates
    char_names = [c.get("name", "") for c in characters]
    fac_names = [f.get("name", "") for f in factions]

    seen_chars = {}
    for c in characters:
        name = c.get("name", "")
        if name:
            if name in seen_chars:
                issues.append({
                    "check": "duplicate_characters",
                    "severity": "error",
                    "detail": "Duplicate character name '%s' (UUIDs: %s, %s)" % (
                        name, seen_chars[name].get("uuid",""), c.get("uuid","")),
                    "entities": [seen_chars[name].get("uuid",""), c.get("uuid","")],
                })
            else:
                seen_chars[name] = c

    seen_facs = {}
    for f in factions:
        name = f.get("name", "")
        if name:
            if name in seen_facs:
                issues.append({
                    "check": "duplicate_factions",
                    "severity": "error",
                    "detail": "Duplicate faction name '%s'" % name,
                    "entities": [f.get("uuid","")],
                })
            else:
                seen_facs[name] = f

    # Fuzzy name similarity (case-insensitive, within edit distance 2)
    def fuzzy_duplicates(names, entity_type, check_name):
        n_lower = [(n, i) for i, n in enumerate(names) if n]
        for i in range(len(n_lower)):
            for j in range(i + 1, len(n_lower)):
                a, ai = n_lower[i]
                b, bj = n_lower[j]
                if a != b and _levenshtein(a.lower(), b.lower()) <= 2:
                    issues.append({
                        "check": check_name,
                        "severity": "warning",
                        "detail": "Potential duplicate %s: '%s' ~ '%s'" % (entity_type, a, b),
                        "entities": [],
                    })

    fuzzy_duplicates(char_names, "characters", "fuzzy_duplicate_characters")
    fuzzy_duplicates(fac_names, "factions", "fuzzy_duplicate_factions")

    # Alias overlap check
    all_aliases_chars = defaultdict(list)
    for c in characters:
        for a in c.get("aliases", []):
            all_aliases_chars[a.lower()].append(c.get("name", ""))
    for alias, names in all_aliases_chars.items():
        if len(names) > 1:
            issues.append({
                "check": "alias_overlap",
                "severity": "warning",
                "detail": "Alias '%s' shared by characters: %s" % (alias, ", ".join(names)),
                "entities": [],
            })

    return issues


def _levenshtein(a, b):
    """Compute Levenshtein distance between two strings."""
    m, n = len(a), len(b)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[0]
        dp[0] = i
        for j in range(1, n + 1):
            temp = dp[j]
            dp[j] = min(prev + (0 if a[i-1] == b[j-1] else 1), dp[j] + 1, dp[j-1] + 1)
            prev = temp
    return dp[n]

# ============================================================
# Check 2: Missing Relations
# ============================================================

def check_missing_relations(characters, factions, events, locations, timeline, lore, state):
    """Find entities with no connections to other entities."""
    issues = []

    char_names = {c.get("name", "") for c in characters}
    fac_names = {f.get("name", "") for f in factions}
    event_names = {e.get("name", "") for e in events}
    timeline_event_refs = set()
    for te in timeline:
        for ref in te.get("event_references", []):
            timeline_event_refs.add(ref)

    # Characters not in any event
    char_in_events = set()
    for e in events:
        for p in e.get("participants", []):
            char_in_events.add(p)
    for c in characters:
        name = c.get("name", "")
        if name and name not in char_in_events:
            issues.append({
                "check": "missing_relations",
                "severity": "warning",
                "detail": "Character '%s' has no event participation" % name,
                "entity": c.get("uuid", ""),
            })

    # Characters with no relations at all
    if state:
        for c in characters:
            name = c.get("name", "")
            if name:
                rels = state.get_relations_for(name)
                if not rels:
                    issues.append({
                        "check": "missing_relations",
                        "severity": "info",
                        "detail": "Character '%s' has no graph relations in WorldState" % name,
                        "entity": c.get("uuid", ""),
                    })

    # Factions with no members
    fac_members = defaultdict(list)
    for c in characters:
        fac = c.get("faction", "")
        if fac:
            fac_members[fac].append(c.get("name", ""))
    for f in factions:
        name = f.get("name", "")
        if name and name not in fac_members:
            issues.append({
                "check": "missing_relations",
                "severity": "warning",
                "detail": "Faction '%s' has no members" % name,
                "entity": f.get("uuid", ""),
            })

    # Events with no participants
    for e in events:
        if not e.get("participants"):
            issues.append({
                "check": "missing_relations",
                "severity": "warning",
                "detail": "Event '%s' has no participants" % e.get("name", ""),
                "entity": e.get("uuid", ""),
            })

    # Timeline events not in events dataset
    for ref in timeline_event_refs:
        if ref and ref not in event_names:
            issues.append({
                "check": "missing_relations",
                "severity": "error",
                "detail": "Timeline references unknown event '%s'" % ref,
                "entity": "",
            })

    # Events not referenced by any timeline entry
    for e in events:
        name = e.get("name", "")
        if name and name not in timeline_event_refs:
            issues.append({
                "check": "missing_relations",
                "severity": "info",
                "detail": "Event '%s' not placed in any timeline entry" % name,
                "entity": e.get("uuid", ""),
            })

    # Locations not referenced
    location_refs = set()
    for ds in [characters, factions, events, lore]:
        for entity in ds:
            for refs in entity.get("references", {}).values():
                if isinstance(refs, list):
                    for r in refs:
                        location_refs.add(r)
    for loc in locations:
        name = loc.get("name", "")
        if name and name not in location_refs:
            issues.append({
                "check": "missing_relations",
                "severity": "info",
                "detail": "Location '%s' not referenced by any entity" % name,
                "entity": loc.get("uuid", ""),
            })

    return issues

# ============================================================
# Check 3: Timeline Conflicts
# ============================================================

def check_timeline(timeline, events):
    """Check timeline for ordering issues, gaps, and conflicts."""
    issues = []

    entries = sorted(timeline, key=lambda x: x.get("tick", 0))
    event_chapters = {e.get("name", ""): e.get("chapter", "") for e in events}

    for i, te in enumerate(entries):
        tick = te.get("tick", 0)

        # Check tick numbering
        if i > 0:
            expected = entries[i-1].get("tick", 0) + 1
            if tick != expected:
                issues.append({
                    "check": "timeline_conflicts",
                    "severity": "error",
                    "detail": "Timeline tick gap: expected %d, got %d (%s)" % (
                        expected, tick, te.get("name", "")),
                    "tick": tick,
                })

        # Check event ordering vs chapter ordering
        for ref_name in te.get("event_references", []):
            ev_chapter = event_chapters.get(ref_name, "")
            te_chapter = te.get("source_chapter", "")
            if ev_chapter and te_chapter and ev_chapter != te_chapter:
                issues.append({
                    "check": "timeline_conflicts",
                    "severity": "warning",
                    "detail": "Event '%s' chapter %s differs from timeline entry chapter %s (tick %d)" % (
                        ref_name, ev_chapter, te_chapter, tick),
                    "tick": tick,
                })

        # Check chapter progression
        if i > 0:
            prev_ch = entries[i-1].get("source_chapter", "")
            curr_ch = te.get("source_chapter", "")
            if prev_ch and curr_ch:
                try:
                    if int(curr_ch) < int(prev_ch):
                        issues.append({
                            "check": "timeline_conflicts",
                            "severity": "error",
                            "detail": "Timeline chapter regression: tick %d (ch %s) -> tick %d (ch %s)" % (
                                entries[i-1].get("tick", 0), prev_ch, tick, curr_ch),
                            "tick": tick,
                        })
                except ValueError:
                    pass

    return issues

# ============================================================
# Check 4: Chapter Conflicts
# ============================================================

def check_chapters(characters, factions, events, locations, lore):
    """Check for chapter range inconsistencies."""
    issues = []

    all_entities = []
    for ds, etype in [(characters, "Character"), (factions, "Faction"),
                       (events, "Event"), (locations, "Location"), (lore, "Lore")]:
        for e in ds:
            all_entities.append((etype, e))

    # Check each entity's chapter range
    for etype, e in all_entities:
        start = e.get("source_chapter_start", "")
        end = e.get("source_chapter_end", "")
        if start and end and end != "ongoing" and start != "ongoing":
            try:
                s = int(start)
                en = int(end)
                if s > en:
                    issues.append({
                        "check": "chapter_conflicts",
                        "severity": "error",
                        "detail": "%s '%s' chapter range start (%s) > end (%s)" % (
                            etype, e.get("name", ""), start, end),
                        "entity": e.get("uuid", ""),
                    })
                if en - s > 50:
                    issues.append({
                        "check": "chapter_conflicts",
                        "severity": "info",
                        "detail": "%s '%s' has very wide chapter range (%s-%s)" % (
                            etype, e.get("name", ""), start, end),
                        "entity": e.get("uuid", ""),
                    })
            except ValueError:
                issues.append({
                    "check": "chapter_conflicts",
                    "severity": "warning",
                    "detail": "%s '%s' has non-numeric chapter: '%s' or '%s'" % (
                        etype, e.get("name", ""), start, end),
                    "entity": e.get("uuid", ""),
                })

    # Check for event chapter clustering issues
    chapters_to_events = defaultdict(list)
    for e in events:
        ch = e.get("chapter", "")
        if ch:
            chapters_to_events[ch].append(e.get("name", ""))
    for ch, ev_names in chapters_to_events.items():
        if len(ev_names) > 3:
            issues.append({
                "check": "chapter_conflicts",
                "severity": "info",
                "detail": "Chapter %s has %d events (clustering)" % (ch, len(ev_names)),
                "chapter": ch,
            })

    # Check character first appearance vs event chapter
    for c in characters:
        first_ch = c.get("source_chapter_start", "")
        events_in = [e for e in events if c.get("name", "") in e.get("participants", [])]
        for e in events_in:
            ev_ch = e.get("chapter", "")
            if first_ch and ev_ch and first_ch != "ongoing" and ev_ch != "ongoing":
                try:
                    if int(ev_ch) < int(first_ch):
                        issues.append({
                            "check": "chapter_conflicts",
                            "severity": "error",
                            "detail": "Character '%s' appears in event '%s' (ch %s) before first appearance (ch %s)" % (
                                c.get("name", ""), e.get("name", ""), ev_ch, first_ch),
                            "entity": c.get("uuid", ""),
                        })
                except ValueError:
                    pass

    return issues

# ============================================================
# Check 5: WorldState Sync (if available)
# ============================================================

def check_worldstate_sync(state, characters, factions, events):
    """Compare canonical datasets against live WorldState."""
    issues = []
    if not state:
        return issues

    # Characters in dataset but not in WorldState
    ws_char_names = set(state.characters.keys())
    ds_char_names = {c.get("name", "") for c in characters}
    missing_in_ws = ds_char_names - ws_char_names
    for name in missing_in_ws:
        issues.append({
            "check": "worldstate_sync",
            "severity": "warning",
            "detail": "Character '%s' in dataset but missing from WorldState" % name,
        })
    extra_in_ws = ws_char_names - ds_char_names
    for name in extra_in_ws:
        issues.append({
            "check": "worldstate_sync",
            "severity": "info",
            "detail": "Character '%s' in WorldState but missing from canonical dataset" % name,
        })

    # Factions
    ws_fac_names = set(state.factions.keys())
    ds_fac_names = {f.get("name", "") for f in factions}
    for name in ds_fac_names - ws_fac_names:
        issues.append({
            "check": "worldstate_sync",
            "severity": "warning",
            "detail": "Faction '%s' in dataset but missing from WorldState" % name,
        })

    return issues

# ============================================================
# Main
# ============================================================

def run_quality_checks(with_worldstate=False):
    """Run all quality checks and return the report dict."""
    print("Loading canonical datasets...")
    characters = load_canonical("characters")
    factions = load_canonical("factions")
    events = load_canonical("events")
    locations = load_canonical("locations")
    timeline = load_canonical("timeline")
    lore = load_canonical("lore")

    print("  characters: %d" % len(characters))
    print("  factions:   %d" % len(factions))
    print("  events:     %d" % len(events))
    print("  locations:  %d" % len(locations))
    print("  timeline:   %d" % len(timeline))
    print("  lore:       %d" % len(lore))

    state = None
    if with_worldstate:
        print("Loading WorldState...")
        state = load_worldstate()

    all_issues = []

    print("Check 1/5: Duplicate detection...")
    all_issues.extend(check_duplicates(characters, factions))

    print("Check 2/5: Missing relations...")
    all_issues.extend(check_missing_relations(characters, factions, events, locations, timeline, lore, state))

    print("Check 3/5: Timeline conflicts...")
    all_issues.extend(check_timeline(timeline, events))

    print("Check 4/5: Chapter conflicts...")
    all_issues.extend(check_chapters(characters, factions, events, locations, lore))

    print("Check 5/5: WorldState sync...")
    all_issues.extend(check_worldstate_sync(state, characters, factions, events))

    # Build summary
    by_severity = defaultdict(int)
    by_check = defaultdict(int)
    for issue in all_issues:
        by_severity[issue.get("severity", "info")] += 1
        by_check[issue.get("check", "unknown")] += 1

    report = {
        "report_version": "1.0",
        "generated_at": "",
        "datasets_scanned": {
            "characters": len(characters),
            "factions": len(factions),
            "events": len(events),
            "locations": len(locations),
            "timeline": len(timeline),
            "lore": len(lore),
        },
        "worldstate_scanned": state is not None,
        "summary": {
            "total_issues": len(all_issues),
            "by_severity": dict(by_severity),
            "by_check": dict(by_check),
            "quality_score": _compute_score(by_severity),
        },
        "issues": all_issues,
    }

    return report


def _compute_score(by_severity):
    """Compute a 0-100 quality score."""
    weights = {"error": 10, "warning": 3, "info": 1}
    total = 0
    for sev, count in by_severity.items():
        total += weights.get(sev, 1) * count
    score = max(0, 100 - total)
    return score


def save_report(report, path=None):
    """Save quality report to JSON file."""
    from datetime import datetime, timezone
    report["generated_at"] = datetime.now(timezone.utc).isoformat()
    if path is None:
        path = BASE / "quality" / "quality_report.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print("Report saved to: %s" % path)
    return path


def print_summary(report):
    """Print a human-readable summary."""
    s = report["summary"]
    print("")
    print("=" * 50)
    print("DATA QUALITY REPORT")
    print("=" * 50)
    print("Quality Score: %d/100" % s["quality_score"])
    print("Total Issues:  %d" % s["total_issues"])
    print("")
    print("By Severity:")
    for sev in ["error", "warning", "info"]:
        count = s["by_severity"].get(sev, 0)
        label = {"error": "ERRORS", "warning": "WARNINGS", "info": "INFO"}[sev]
        print("  %d %s" % (count, label))
    print("")
    print("By Check:")
    for check, count in sorted(s["by_check"].items()):
        print("  %s: %d" % (check, count))
    print("")
    if report["issues"]:
        print("Top Issues:")
        for issue in report["issues"][:10]:
            print("  [%s] %s: %s" % (
                issue.get("severity", "?").upper(),
                issue.get("check", "?"),
                issue.get("detail", "")[:120],
            ))
    print("=" * 50)


if __name__ == "__main__":
    with_ws = "--with-worldstate" in sys.argv
    report = run_quality_checks(with_worldstate=with_ws)
    save_report(report)
    print_summary(report)

