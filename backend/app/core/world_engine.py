"""
Causal World Simulation Engine ? State ? Motive ? Conflict ? Event ? Result.

Every event is traced back to a character's MOTIVE (goal/drive),
which emerges from their STATE (faction, morale, personality).
Conflicting motives produce events with clear cause ? result ? impact.
No random event generation.
"""
import random
from app.core.world_state import WorldState, CharacterData, FactionData, EventData, RelationshipData, TimelineEntry
from app.core.world_state_store import save_state, load_latest, load_version, list_versions, delete_all
from app.core.world_sync import sync_to_neo4j

random.seed(42)
_current_state = None


# ================================================================
# MOTIVE DERIVATION ? readable from personality description
# ================================================================

MOTIVE_KEYWORDS = {
    "power": ["ambitious", "driven", "determined", "power"],
    "freedom": ["freedom", "free", "liberty", "rebel", "liberate"],
    "conquer": ["cunning", "strategist", "conquer", "sly", "command"],
    "protect": ["loyal", "devoted", "faithful", "protect", "defend"],
    "justice": ["justice", "righteous", "honorable", "noble", "fair"],
    "revenge": ["revenge", "vengeance", "anger", "hate", "cruel"],
    "discover": ["mystery", "truth", "uncover", "seek", "explore", "curious"],
    "ideology": ["idealist", "dreamer", "visionary", "faith", "belief"],
}


def _derive_motive(c: CharacterData, state: WorldState) -> str:
    """Derive a character's current motive from their description + state.

    Motive types:
      power    ? training, improving, chasing strength
      freedom ? fighting oppressive forces
      conquer       ? expanding influence
      protect       ? defending faction or allies
      recover       ? healing from low morale/injury
      discover      ? seeking truth/knowledge
      idle          ? no active drive

    Returns a motive string used for conflict detection.
    """
    desc_lower = (c.description or "").lower()
    for motive_type, keywords in MOTIVE_KEYWORDS.items():
        if any(kw in desc_lower for kw in keywords):
            return motive_type

    # Fallback: faction-based
    if c.faction:
        f = state.factions.get(c.faction)
        if f:
            fdesc = (f.description or "").lower()
            for motive_type, keywords in MOTIVE_KEYWORDS.items():
                if any(kw in fdesc for kw in keywords):
                    return motive_type

    return "idle"


# ================================================================
# CONFLICT DETECTION ? do two motives clash?
# ================================================================

CONFLICT_MATRIX = {
    ("power", "protect"): True,
    ("power", "freedom"): True,
    ("conquer", "protect"): True,
    ("conquer", "freedom"): True,
    ("conquer", "ideology"): True,
    ("freedom", "conquer"): True,
    ("freedom", "protect"): True,  # both protecting different things
    ("ideology", "conquer"): True,
    ("ideology", "freedom"): True,
    ("revenge", "protect"): True,
    ("revenge", "power"): True,
}


def _motives_conflict(m1: str, m2: str) -> bool:
    """Check if two motives are mutually exclusive."""
    if m1 == m2:
        return False
    return CONFLICT_MATRIX.get((m1, m2), False) or CONFLICT_MATRIX.get((m2, m1), False)


def _is_in_different_factions(name_a: str, name_b: str, state: WorldState) -> bool:
    ca, cb = state.characters.get(name_a), state.characters.get(name_b)
    if ca and cb and ca.faction and cb.faction and ca.faction != cb.faction:
        return True
    return False


# ================================================================
# TICK ? State ? Motive ? Conflict ? Event ? Result
# ================================================================

def get_state():
    global _current_state
    if _current_state is None:
        try:
            _current_state = load_latest()
        except Exception:
            import logging
            logging.getLogger(__name__).warning("DB unavailable, using fresh WorldState")
            _current_state = WorldState(version=1)
    return _current_state


def set_state(state):
    global _current_state
    _current_state = state


def ensure_state():
    state = get_state()
    if not state.characters and not state.factions:
        state.version = 1
        save_state(state)
        sync_to_neo4j(state)


def _get_rivals(name: str, state: WorldState) -> list[str]:
    return [
        r.target if r.source == name else r.source
        for r in state.relationships
        if r.type == "FIGHTS" and (r.source == name or r.target == name)
    ]


def _get_faction_members(faction: str, state: WorldState) -> list[str]:
    return [c.name for c in state.characters.values() if c.faction == faction]


def tick():
    """
    5-stage causal tick:

    STAGE 1: STATE  ? assess current WorldState (morale, power, relationships)
    STAGE 2: MOTIVE ? derive each character's driving motive
    STAGE 3: CONFLICT ? detect clashing motives between characters
    STAGE 4: EVENT  ? generate concrete events from conflicts
    STAGE 5: RESULT ? apply impacts and update state
    """
    old_state = get_state().clone()
    new_state = old_state.clone()
    new_state.version = old_state.version + 1
    new_state.parent_version = old_state.version
    events_gen = []
    actions_gen = []

    # ================================================================
    # STAGE 1: STATE ? assess character conditions
    # ================================================================
    state_snapshot = {}
    for cname, c in new_state.characters.items():
        state_snapshot[cname] = {
            "morale": c.morale,
            "power": c.power_level,
            "faction": c.faction,
            "status": c.status,
        }

    # ================================================================
    # STAGE 2: MOTIVE ? derive each character's driving motive
    # ================================================================
    motives = {}
    for cname, c in new_state.characters.items():
        base_motive = _derive_motive(c, new_state)

        # Override based on critical state
        if c.morale < 20:
            motives[cname] = "recover"
        elif c.morale > 80 and _get_rivals(cname, new_state):
            motives[cname] = base_motive  # motivated to act
        elif c.status == "recovering":
            motives[cname] = "recover"
        else:
            motives[cname] = base_motive

        c.motive = motives[cname]

    # ================================================================
    # STAGE 3: CONFLICT ? detect motive clashes
    # ================================================================
    conflicts = []
    for i, (n1, m1) in enumerate(motives.items()):
        for n2, m2 in list(motives.items())[i + 1:]:
            # Check if they have a FIGHTS relationship
            has_fights = any(
                r.type == "FIGHTS"
                and ((r.source == n1 and r.target == n2) or (r.source == n2 and r.target == n1))
                for r in new_state.relationships
            )
            diff_faction = _is_in_different_factions(n1, n2, new_state)
            if _motives_conflict(m1, m2) and (has_fights or diff_faction):
                conflicts.append({
                    "char_a": n1, "motive_a": m1,
                    "char_b": n2, "motive_b": m2,
                    "intensity": abs(
                        (new_state.characters.get(n1).power_level if new_state.characters.get(n1) else 0)
                        - (new_state.characters.get(n2).power_level if new_state.characters.get(n2) else 0)
                    ),
                })

    # Also check FIGHTS relationships even without motive conflict
    for rel in new_state.relationships:
        if rel.type != "FIGHTS":
            continue
        n1, n2 = rel.source, rel.target
        if n1 in motives and n2 in motives and not any(c["char_a"] == n1 and c["char_b"] == n2 for c in conflicts):
            m1, m2 = motives.get(n1, "idle"), motives.get(n2, "idle")
            if _motives_conflict(m1, m2):
                conflicts.append({
                    "char_a": n1, "motive_a": m1,
                    "char_b": n2, "motive_b": m2,
                    "intensity": 0,
                })

    # ================================================================
    # STAGE 4: EVENT ? generate events from conflicts
    # ================================================================
    for conflict in conflicts:
        ca, cb = conflict["char_a"], conflict["char_b"]
        char_a = new_state.characters.get(ca)
        char_b = new_state.characters.get(cb)

        if not char_a or not char_b:
            continue

        ev_name = f"[CONFLICT] {ca} vs {cb}: {conflict['motive_a']} x {conflict['motive_b']}"
        new_state.add_event(
            name=ev_name,
            description=f"{ca} ({conflict['motive_a']}) clashes with {cb} ({conflict['motive_b']}). "
                        f"{ca}: power={char_a.power_level}, morale={char_a.morale} | "
                        f"{cb}: power={char_b.power_level}, morale={char_b.morale}",
            chapter=str(new_state.version),
            participants=[ca, cb],
            cause=f"Motive conflict: {ca} is {conflict['motive_a']}, {cb} is {conflict['motive_b']}. "
                  f"Original states: {json.dumps(state_snapshot.get(ca, state_snapshot.get(cb)), ensure_ascii=False)}",
            result=f"{ca} and {cb} engaged in conflict. Power disparity: {abs(char_a.power_level - char_b.power_level)}",
            impact={
                "type": "motive_conflict",
                "stage": "motive?conflict?event",
                "char_a": ca, "motive_a": conflict["motive_a"],
                "char_b": cb, "motive_b": conflict["motive_b"],
                "power_a": char_a.power_level, "power_b": char_b.power_level,
                "morale_a": char_a.morale, "morale_b": char_b.morale,
                "faction_a": char_a.faction, "faction_b": char_b.faction,
            },
        )
        events_gen.append(ev_name)

        # Apply combat impact
        if char_a.power_level > char_b.power_level:
            char_b.morale = max(0, char_b.morale - 5)
            char_a.morale = min(100, char_a.morale + 2)
        elif char_b.power_level > char_a.power_level:
            char_a.morale = max(0, char_a.morale - 5)
            char_b.morale = min(100, char_b.morale + 2)
        else:
            char_a.morale = max(0, char_a.morale - 2)
            char_b.morale = max(0, char_b.morale - 2)

    # ================================================================
    # STAGE 4b: Motive-driven actions (non-conflict)
    # ================================================================
    for cname, c in new_state.characters.items():
        motive = motives.get(cname, "idle")

        if motive == "recover":
            gain = min(15, 100 - c.morale)
            ev_name = f"[MOTIVE] {cname} recovers from exhaustion"
            new_state.add_event(
                name=ev_name,
                description=f"{cname} (morale: {c.morale}) retreats to recover.",
                chapter=str(new_state.version),
                participants=[cname],
                cause=f"{cname} morale ({c.morale}) critically low ? motive: recover",
                result=f"{cname} recovers {gain} morale points",
                impact={"type": "recovery", "character": cname, "morale_gain": gain},
            )
            events_gen.append(ev_name)
            c.morale = min(100, c.morale + gain)
            c.status = "recovering"

        elif motive in ("power", "discover") and c.morale > 60 and c.power_level < 90:
            gain = min(5, 100 - c.power_level)
            ev_name = f"[MOTIVE] {cname} trains to {motive}"
            new_state.add_event(
                name=ev_name,
                description=f"{cname} driven by {motive} trains to become stronger.",
                chapter=str(new_state.version),
                participants=[cname],
                cause=f"{cname} motive is '{motive}' with morale {c.morale} > 60",
                result=f"{cname} power_level increases by {gain}",
                impact={"type": "training", "character": cname, "power_gain": gain, "motive": motive},
            )
            events_gen.append(ev_name)
            c.power_level += gain
            c.status = "training"

        elif motive == "conquer" and c.morale > 70:
            rivals = _get_rivals(cname, new_state)
            if rivals:
                # Conquer motive: weaken rivals
                for rname in rivals:
                    rc = new_state.characters.get(rname)
                    if rc:
                        rc.morale = max(0, rc.morale - 3)
                ev_name = f"[MOTIVE] {cname} executes conquest strategy"
                new_state.add_event(
                    name=ev_name,
                    description=f"{cname} (motive: conquer) launches strategic pressure on rivals.",
                    chapter=str(new_state.version),
                    participants=[cname] + rivals,
                    cause=f"{cname} motive is 'conquer' with rivals: {', '.join(rivals)}",
                    result=f"Rivals {', '.join(rivals)} lose 3 morale each",
                    impact={"type": "conquest", "character": cname, "targets": rivals, "morale_damage": 3},
                )
                events_gen.append(ev_name)
                c.status = "training"

        elif motive == "protect" and c.morale > 50:
            allies = [m for m in motives if motives.get(m) not in ("conquer", "revenge") and m != cname]
            if allies:
                for ally in allies[:2]:
                    ac = new_state.characters.get(ally)
                    if ac:
                        ac.morale = min(100, ac.morale + 2)
                ev_name = f"[MOTIVE] {cname} protects allies"
                new_state.add_event(
                    name=ev_name,
                    description=f"{cname} (motive: protect) boosts allied morale.",
                    chapter=str(new_state.version),
                    participants=[cname] + allies[:2],
                    cause=f"{cname} motive is 'protect', allies need support",
                    result=f"Allies {', '.join(allies[:2])} gain 2 morale each",
                    impact={"type": "protection", "character": cname, "targets": allies[:2], "morale_boost": 2},
                )
                events_gen.append(ev_name)

    # ================================================================
    # STAGE 4c: Leadership ? faction leaders with motive
    # ================================================================
    for fname, f in new_state.factions.items():
        if not f.leader:
            members = _get_faction_members(fname, new_state)
            ev_name = f"[STATE] Leadership crisis in {fname}"
            new_state.add_event(
                name=ev_name,
                description=f"{fname} has no leader! Morale drops.",
                chapter=str(new_state.version),
                participants=members if members else [fname],
                cause=f"{fname} has no appointed leader",
                result="Faction morale drops by 3",
                impact={"type": "leadership_crisis", "faction": fname},
            )
            events_gen.append(ev_name)
            for mname in members:
                c = new_state.characters.get(mname)
                if c:
                    c.morale = max(0, c.morale - 3)
        else:
            leader = new_state.characters.get(f.leader)
            if leader and leader.motive == "recover":
                members = _get_faction_members(fname, new_state)
                ev_name = f"[STATE] {fname} leader {f.leader} incapacitated"
                new_state.add_event(
                    name=ev_name,
                    description=f"{fname} leader {f.leader} is recovering. Faction vulnerable.",
                    chapter=str(new_state.version),
                    participants=[f.leader] + members,
                    cause=f"{fname} leader {f.leader} is recovering (motive: recover)",
                    result=f"{fname} morale drops",
                    impact={"type": "leader_incapacitated", "faction": fname, "leader": f.leader},
                )
                events_gen.append(ev_name)
                for mname in members:
                    c = new_state.characters.get(mname)
                    if c:
                        c.morale = max(0, c.morale - 3)

    # ================================================================
    # STAGE 4d: Status transitions based on state + motive
    # ================================================================
    for cname, c in new_state.characters.items():
        if c.status == "recovering" and c.morale >= 50:
            c.status = "idle"
        elif c.status == "training" and c.morale < 40:
            c.status = "idle"
        elif c.status == "idle":
            if c.morale < 20:
                c.motive = "recover"
                c.status = "recovering"
            elif c.morale > 75 and _get_rivals(cname, new_state):
                c.status = "training"
            else:
                actions_gen.append(f"{cname} is idle")

    # ================================================================
    # STAGE 5: RESULT ? record in timeline
    # ================================================================
    from datetime import datetime, timezone
    new_state.timeline.append(TimelineEntry(
        tick=new_state.version,
        event_names=events_gen,
        action_summaries=actions_gen[:5],
        timestamp=datetime.now(timezone.utc).isoformat(),
    ))

    save_state(new_state)
    sync_to_neo4j(new_state)
    set_state(new_state)

    chain_summary = {
        "stage_1_state": {n: {"morale": s["morale"], "power": s["power"]} for n, s in state_snapshot.items()},
        "stage_2_motives": dict(motives),
        "stage_3_conflicts": [{"between": f"{c['char_a']} ({c['motive_a']}) vs {c['char_b']} ({c['motive_b']})"} for c in conflicts],
        "stage_4_events": events_gen,
        "stage_5_results": {cname: {"morale": c.morale, "power": c.power_level, "status": c.status}
                           for cname, c in new_state.characters.items()},
    }

    return {
        "tick": new_state.version,
        "parent_version": old_state.version,
        "event_count": len(events_gen),
        "chain": chain_summary,
        "events_generated": events_gen,
        "summary": {
            "total_events": len(new_state.events),
            "total_characters": len(new_state.characters),
            "total_relations": len(new_state.relationships),
        },
    }


# ================================================================
# ROLLBACK / RESET ? unchanged
# ================================================================

def reset():
    delete_all()
    world = WorldState(version=1)
    save_state(world)
    sync_to_neo4j(world)
    set_state(world)
    return {"status": "reset", "version": 1}


def rollback(version):
    old = load_version(version)
    if old is None:
        return {"error": f"Version {version} not found"}
    new_state = old.clone()
    new_state.version = get_state().version + 1
    new_state.parent_version = version
    save_state(new_state)
    sync_to_neo4j(new_state)
    set_state(new_state)
    return {"status": "rolled_back", "new_version": new_state.version, "rolled_back_to": version}


def get_world_state():
    state = get_state()
    return {
        "version": state.version,
        "characters": len(state.characters),
        "factions": len(state.factions),
        "events": len(state.events),
        "relationships": len(state.relationships),
        "timeline_entries": len(state.timeline),
        "parent_version": state.parent_version,
        "created_at": state.created_at,
        "versions": list_versions(),
    }


import json  # needed for cause string formatting
