"""Coordination workload audit, version 3 (2026-12-18). No training and no learned policy.

This audit measures how often two or three replayed attacks compete for the high-response budget K.
It is a workload check with a fixed reference rule. It is not a policy and not a simulator result.
The reference rule knows each stream's current command, and it gives a high response priority.

Data: only splits with at least 2 distinct runs, i.e. the validation splits of folds S2, S3 and S6.
These hold 4 distinct attacks in total, giving 6 unique pairs.
Every other fold has exactly 1 validation run and 1 test run.

Schedules: every offset vector with offsets 0..MAXOFF and smallest offset 0, each counted once.
So no run always starts first.

Rules, applied in this order in every tick:
 R1 Demand per stream (same as conc.py).
    - "high" if the best high response scores above the best cheap one;
    - "lure" if a lure is the best cheap answer, so it wants a partner.
 R2 One executed response per zone.
    - A zone that holds a reservation (from an earlier tick, hold h) executes high.  [T2 decision]
    - A zone where any stream wants high executes high, if it gets a slot.
    - A lure demand in such a zone is SUPPRESSED and logged, by the hold or by the high demand.
 R3 Arbitration of new high slots.
    - Holds are honoured first. Holds of zones that still want high are renewed.
    - New direct-high requests come next, in rotating zone-ID priority. A denied zone falls back to ordinary.
 R4 Lure partners.
    - Remaining lure zones are served in rotating zone-ID priority.
    - A partner must be a zone executing high that does not itself give a lure.
    - Each partner takes at most CAPACITY handoffs per tick.  [T1 decision: capacity 1]
    - Without such a partner, the lure asks for a new slot in a free zone, chosen by rotating zone-ID priority.
    - A free zone is not luring and holds nothing; inactive zones are preferred.
    - Outcomes:
      - DENIED (budget) if K is full and no high partner exists at all;
      - BLOCKED (capacity) if high partners exist but all are full and K is full.
 Rotating zone-ID priority: zones are ordered by (zone - t) mod 4. So the input order of the streams cannot change
 the result (tested in test_coordination_audit.py).

Not measured: whether a handoff succeeds (engagement of the next command). That needs the simulator.

Run:  python "EEMARL v2 pilot (exploratory)/checks/coordination_audit.py"   (from the repository root or any folder)
"""
import itertools
import sys
from pathlib import Path

import numpy as np

V1 = Path(__file__).resolve().parents[2] / "EEMARL v.1"
N_AG = 4
MAXOFF = 8
CAPACITY = 1
KEYS = ["ticks", "multi_zone", "same_zone", "high_requests", "high_denied", "partner_slot_requests",
        "partner_denied_budget", "partner_blocked_capacity", "lure_requested", "lure_suppressed_by_high",
        "lure_suppressed_by_hold", "lure_attempted", "partner_granted", "denial_ticks", "budget_denial_ticks",
        "capacity_block_ticks"]
_ENV = None


def _load():
    global _ENV
    if _ENV is None:
        sys.path.insert(0, str(V1))
        from eemarl import cells
        from eemarl.envs.env import EEMARLEnv, E
        cfg, rules = cells.config()
        _ENV = dict(cells=cells, P=cells.P, E=E, env=EEMARLEnv(cfg, 64, rules))
    return _ENV


def trace(run):
    L = _load(); env, E = L["env"], L["E"]
    out = []
    for c, p in zip(run["commands"], run["positions"]):
        ag = E.ZONE_AGENT.get(E.POS_ID[p])
        sc = [env.response_score(c, a) for a in range(6)]
        hi, lo = max(sc[2], sc[5]), max(sc[1], sc[3], sc[4])
        need_high = ag is not None and hi > lo + 1e-9
        need_lure = ag is not None and not need_high and max(sc[3], sc[4]) > sc[1] + 1e-9
        out.append((ag, need_high, need_lure))
    return out


def schedules(n, biased=False):
    if biased:
        for rest in itertools.product(range(MAXOFF + 1), repeat=n - 1):
            yield (0,) + rest
        return
    for off in itertools.product(range(MAXOFF + 1), repeat=n):
        if min(off) == 0:
            yield off


def _prio(zones, t):
    return sorted(zones, key=lambda z: (z - t) % N_AG)


def simulate(traces, off, K, h, capacity=CAPACITY, log=None):
    """Returns a dict of counters (KEYS). If log is a list, one record per tick is appended (for tests)."""
    c = dict.fromkeys(KEYS, 0)
    held = {}  # zone -> last tick the reservation is held (inclusive)
    T = max(o + len(tr) for o, tr in zip(off, traces))
    for t in range(T):
        held = {z: e for z, e in held.items() if e >= t}
        act = [tr[t - o] for o, tr in zip(off, traces) if 0 <= t - o < len(tr) and tr[t - o][0] is not None]
        if not act:
            continue
        c["ticks"] += 1
        demand = {}
        for z, need_high, need_lure in act:
            d = demand.setdefault(z, {"high": False, "lure": False, "n": 0})
            d["high"] |= need_high; d["lure"] |= need_lure; d["n"] += 1
        c["multi_zone"] += len(demand) >= 2
        c["same_zone"] += any(d["n"] >= 2 for d in demand.values())
        denied_now = budget_now = capacity_now = 0
        # R2 + R3: holds, then new direct-high requests
        held_start = set(held)
        executing_high = set(held)
        for z in held:
            if demand.get(z, {}).get("high"):
                held[z] = t + h - 1
        new_high = _prio([z for z, d in demand.items() if d["high"] and z not in held], t)
        c["high_requests"] += len(new_high)
        for z in new_high:
            if len(held) < K:
                held[z] = t + h - 1; executing_high.add(z)
            else:
                c["high_denied"] += 1; denied_now += 1; budget_now += 1
        lure_zones = []
        for z, d in demand.items():
            if not d["lure"]:
                continue
            c["lure_requested"] += 1
            if d["high"]:  # another stream in this zone wants high: high wins (even if its slot is denied)
                c["lure_suppressed_by_high"] += 1
            elif z in held_start:  # T2 decision: a zone with a running reservation executes high
                c["lure_suppressed_by_hold"] += 1
            else:
                lure_zones.append(z)
        # R4: lure partners
        used = dict.fromkeys(executing_high, 0)
        luring = set(lure_zones)
        for z in _prio(lure_zones, t):
            c["lure_attempted"] += 1
            partners = [q for q in _prio(executing_high, t) if q != z and q not in luring]
            open_p = [q for q in partners if used[q] < capacity]
            if open_p:
                q = open_p[0]; used[q] += 1; held[q] = t + h - 1
                c["partner_granted"] += 1
                if log is not None: log.append(("partner", t, z, q))
                continue
            free = [q for q in _prio(range(N_AG), t) if q not in luring and q not in held and q != z]
            free = [q for q in free if q not in demand] + [q for q in free if q in demand]
            c["partner_slot_requests"] += 1
            if free and len(held) < K:
                q = free[0]; held[q] = t + h - 1; executing_high.add(q); used[q] = 1
                c["partner_granted"] += 1
                if log is not None: log.append(("new_partner", t, z, q))
            elif partners:
                c["partner_blocked_capacity"] += 1; denied_now += 1; capacity_now += 1
                if log is not None: log.append(("blocked", t, z, None))
            else:
                c["partner_denied_budget"] += 1; denied_now += 1; budget_now += 1
                if log is not None: log.append(("denied", t, z, None))
        assert len(held) <= K, "K invariant broken"
        c["denial_ticks"] += denied_now > 0
        c["budget_denial_ticks"] += budget_now > 0
        c["capacity_block_ticks"] += capacity_now > 0
    return c


def audit(groups, K, h, biased=False, capacity=CAPACITY):
    tot = dict.fromkeys(KEYS, 0)
    for g in groups:
        tr = [trace(r) for r in g]
        for off in schedules(len(g), biased):
            for k, v in simulate(tr, off, K, h, capacity).items():
                tot[k] += v
    return tot


def rates(t):
    slots = t["high_requests"] + t["partner_slot_requests"]
    den = t["high_denied"] + t["partner_denied_budget"] + t["partner_blocked_capacity"]
    return dict(
        multi_zone=t["multi_zone"] / t["ticks"], same_zone=t["same_zone"] / t["ticks"],
        denial_ticks=t["denial_ticks"] / t["ticks"], budget_denial_ticks=t["budget_denial_ticks"] / t["ticks"],
        capacity_block_ticks=t["capacity_block_ticks"] / t["ticks"], denied_share=den / slots if slots else None,
        lure_suppressed=(t["lure_suppressed_by_high"] + t["lure_suppressed_by_hold"]) / t["lure_requested"] if t["lure_requested"] else None,
        partner_of_attempted=t["partner_granted"] / t["lure_attempted"] if t["lure_attempted"] else None)


def eligible():
    L = _load(); folds = {f["fold"]: f for f in L["cells"].folds()}
    return {k: L["P"].runs(folds[k], "val") for k in ("S2", "S3", "S6")}


def fmt(x):
    return "N/A" if x is None else f"{x:.3f}"


if __name__ == "__main__":
    el = eligible()
    for k, rs in el.items():
        print(k, "validation runs:", [(r["id"], r["scenario"]) for r in rs])
    print("\nRates are FOLD-EQUAL means (each of S2, S3, S6 weighs 1/3). Raw counts are POOLED over the three folds;"
          " a rate computed from them (e.g. 310 / 1,426) is a pooled rate and can differ slightly.")
    for n in (2, 3):
        for K in (1, 2):
            for h in (1, 2, 3):
                per = [audit(list(itertools.combinations(rs, n)), K, h) for rs in el.values()]
                R = [rates(p) for p in per]
                mean = {k: (None if any(r[k] is None for r in R) else float(np.mean([r[k] for r in R]))) for k in R[0]}
                raw = {k: sum(p[k] for p in per) for k in KEYS}
                print(f"\nstreams {n} K={K} h={h} | " + " ".join(f"{k} {fmt(v)}" for k, v in mean.items()))
                print("   raw: " + " ".join(f"{k}={raw[k]}" for k in KEYS))
    print("\nStart-order check (2 streams, K=1, h=1): all orders vs first run always first")
    for b in (False, True):
        R = [rates(audit(list(itertools.combinations(rs, 2)), 1, 1, biased=b)) for rs in el.values()]
        print("biased" if b else "all orders", {k: fmt(float(np.mean([r[k] for r in R]))) for k in R[0]})
