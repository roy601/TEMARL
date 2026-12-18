"""Corrected coordination workload audit (2026-12-18). No training and no learned policy.

This audit fixes three problems shared by conc.py (2026-12-17) and the external workload audit.

1. Start order. Every schedule is enumerated once: every offset vector with offsets 0..MAXOFF and smallest offset 0.
   So no run always starts first. The old biased grid (first run at 0, the others 0..MAXOFF) is also shown, for comparison.
2. Pressure on K.
   - A high-response reservation is HELD for at least h ticks; h=1 is today's per-tick rule.
   - A lure that wants a partner asks for a high reservation in another zone, unless one is already held there.
   - Existing reservations are honoured first; new requests get the remaining slots in a rotating order.
   - "Denied" counts the requests that do not fit in K.
   - With h=1 and two streams, at most 2 slots can be asked for in a tick, so "K=2 exceeded" is 0 by construction.
3. Split scope. Only splits with at least 2 distinct runs are used: the validation splits of folds S2, S3 and S6
   (3 runs each, from 3 different scenarios). Every other fold has exactly 1 validation run and 1 test run.

Demand per command, the same rule as in conc.py:
- "high" if the best high response scores above the best cheap one;
- "lure" if a lure is the best cheap answer, so it wants a partner with a high response.

Run from the 'EEMARL v.1' folder:
    python "../EEMARL v2 pilot (exploratory)/checks/coordination_audit.py"
"""
import itertools
import sys

sys.path.insert(0, ".")
import numpy as np
from eemarl import cells
from eemarl.envs.env import EEMARLEnv, E

cfg, rules = cells.config()
P = cells.P
env = EEMARLEnv(cfg, 64, rules)
N_AG = E.N_AGENTS
MAXOFF = 8


def trace(run):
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


def simulate(traces, off, K, h):
    """One tick at a time.
    Rule A (fixed 2026-12-18): a zone gives ONE response per tick. If any stream there wants a high response, the zone
      gives high; otherwise it gives a lure if any stream wants one.
    Rule B (fixed 2026-12-18): a lure counts a partner only if a GRANTED reservation is held in another zone after
      arbitration. A pending request that may still be denied does not count.
    Order: renew holds of zones that still want high -> new high requests in rotating order -> lure partners
      (share a granted hold in another zone, otherwise ask for a new slot).
    Returns: active ticks, ticks with >=2 zones, new requests, denied requests, ticks with a denial,
      lures with a granted partner, lures without one, ticks with >=2 streams in one zone."""
    held = {}  # zone agent -> last tick the reservation is held (inclusive)
    T = max(o + len(tr) for o, tr in zip(off, traces))
    ticks = multi = req = den = den_ticks = lure_with = lure_without = same_zone = 0
    for t in range(T):
        held = {a: e for a, e in held.items() if e >= t}
        act = [tr[t - o] for o, tr in zip(off, traces) if 0 <= t - o < len(tr) and tr[t - o][0] is not None]
        if not act:
            continue
        ticks += 1
        zones = {}
        for ag, need_high, need_lure in act:
            zones.setdefault(ag, []).append((need_high, need_lure))
        multi += len(zones) >= 2
        same_zone += any(len(v) >= 2 for v in zones.values())
        high_zones = [z for z, v in zones.items() if any(x[0] for x in v)]
        lure_zones = [z for z, v in zones.items() if z not in high_zones and any(x[1] for x in v)]
        want = []
        for z in high_zones:
            if z in held:
                held[z] = t + h - 1
            else:
                want.append(z)
        if want:
            r = t % len(want)
            want = want[r:] + want[:r]  # rotating priority, no hidden risk score
        grant = want[:max(K - len(held), 0)]
        for z in grant:
            held[z] = t + h - 1
        req += len(want)
        d = len(want) - len(grant)
        for z in lure_zones:
            partners = [q for q in held if q != z]
            if partners:
                held[partners[0]] = t + h - 1
                lure_with += 1
                continue
            free = [q for q in range(N_AG) if q != z and q not in held]
            if not free:
                lure_without += 1
                continue
            req += 1
            if len(held) < K:
                held[free[0]] = t + h - 1
                lure_with += 1
            else:
                d += 1
                lure_without += 1
        den += d
        den_ticks += d > 0
    return np.array([ticks, multi, req, den, den_ticks, lure_with, lure_without, same_zone], float)


def audit(groups, K, h, biased=False):
    tot = np.zeros(8)
    for g in groups:
        tr = [trace(r) for r in g]
        for off in schedules(len(g), biased):
            tot += simulate(tr, off, K, h)
    ticks, multi, req, den, den_ticks, lw, lwo, same = tot
    return (multi / ticks, den_ticks / ticks, (den / req if req else 0.0),
            (lw / (lw + lwo) if lw + lwo else 1.0), same / ticks)


if __name__ == "__main__":
    folds = {f["fold"]: f for f in cells.folds()}
    eligible = {k: P.runs(folds[k], "val") for k in ("S2", "S3", "S6")}
    for k, rs in eligible.items():
        print(k, "validation runs:", [(r["id"], r["scenario"]) for r in rs])
    print("\nColumns: ticks with >=2 zones / ticks with a denied request / denied share of new requests"
          " / lures with a granted partner / ticks with >=2 streams in one zone")
    for n in (2, 3):
        for K in (1, 2):
            for h in (1, 2, 3):
                cols = []
                for k, rs in eligible.items():
                    groups = list(itertools.combinations(rs, n))
                    cols.append(audit(groups, K, h))
                pooled = np.mean(cols, 0)
                per = "  ".join(f"{k} " + "/".join(f"{x:.3f}" for x in c) for k, c in zip(eligible, cols))
                print(f"streams {n} K={K} hold h={h} | fold mean " + "/".join(f"{x:.3f}" for x in pooled) + f" || {per}")
    print("\nStart-order check (h=1, K=1): all orders vs first run always first")
    for n in (2, 3):
        a = np.mean([audit(list(itertools.combinations(rs, n)), 1, 1) for rs in eligible.values()], 0)
        b = np.mean([audit(list(itertools.combinations(rs, n)), 1, 1, biased=True) for rs in eligible.values()], 0)
        print(f"streams {n}: all orders {np.round(a, 3)} | biased {np.round(b, 3)}")
