"""Dev-PC reproduction of the cage_pilot rule audit, plus coordination references.

Writes only to the output path it is given. Rules never read the encoder block of the local
observation and the simulator does not depend on it, so a zero-history stand-in
gives the same rows PC1's audit will give for fixed_low / local / messages.

Added references (NOT deployable, NOT bounds):
  ordinary          all agents ordinary, silent
  local_no_lure     pilot local rule with lures replaced by low_network
  joint_local       one coordinator, same local observations, zero delay:
                    assigns the single high slot, pairs lures with a linked ready partner,
                    keeps one linked neighbour prepared for a would-be lure
  joint_privileged  same coordinator, but scores the CURRENT command of each zone
                    (privileged: the simulator's next command and its executed zone)
"""
import json
import sys
import time
import warnings
from pathlib import Path

warnings.simplefilter("ignore")
PILOT = Path(sys.argv[1])
OUTF = Path(sys.argv[2])
sys.path.insert(0, str(PILOT))

import numpy as np
import torch
from torch import nn

import cage_common as K
from cage_common import A, CFG, C, S, H
from environment import History, Mission, MSGS, NT
import rule_audit as RA
from learning import aggregate


class Zero(nn.Module):
    def history(self, x, m):
        return torch.zeros(x.shape[0], H)


LINK = {i: sorted(j for (a, j) in S.LINKS if a == i) for i in range(A)}


def scores_of(labels):
    return RA.response_scores(tuple(int(t) for t in labels)) if len(labels) else (0.,) * 6


def local_parts(x):
    ready = x[4] > 0
    count = x[13] > 0
    labels = np.flatnonzero(x[18:18 + NT])
    return ready, count, scores_of(labels)


def plan(ready, count, sc):
    cheap = max((1, 3, 4), key=lambda a: (sc[a], -a)) if count else 0
    high = 2 if sc[2] >= sc[5] else 5
    want_high = bool(count and sc[high] > sc[cheap])
    return cheap, high, want_high, sc[high] - sc[cheap]


def joint(parts):
    """parts: per agent (ready, count, scores). Returns joint action indices (silent)."""
    P = [plan(*p) for p in parts]
    ready = [p[0] for p in parts]
    ops = [P[i][0] for i in range(A)]
    # single high slot: best-margin ready agent that wants high
    cands = [i for i in range(A) if P[i][2] and ready[i]]
    slot = max(cands, key=lambda i: P[i][3]) if cands else None
    lurers = [i for i in range(A) if ops[i] in (3, 4) and not P[i][2]]
    if slot is None and lurers:
        # give the slot to a ready linked neighbour of the best lurer as partner
        for i in sorted(lurers, key=lambda i: -parts[i][2][ops[i]]):
            nb = [j for j in LINK[i] if ready[j] and j not in lurers]
            if nb:
                slot = max(nb, key=lambda j: parts[j][2][P[j][1]] if parts[j][1] else 0.)
                break
    if slot is not None:
        ops[slot] = P[slot][1]
    for i in lurers:
        if i == slot:
            continue
        if slot is None or slot not in LINK[i]:
            ops[i] = 1                                      # no partner this tick: low, no dead end
    # preparation: not-ready agents that want high prepare; one idle linked neighbour of a lurer prepares
    for i in range(A):
        if i != slot and P[i][2] and not ready[i]:
            ops[i] = 6
    for i in lurers:
        if not any(ready[j] for j in LINK[i]):
            idle = [j for j in LINK[i] if not parts[j][1] and ops[j] in (0, 1)]
            if idle:
                ops[idle[0]] = 6
    return np.asarray([o * MSGS for o in ops], np.int64)


def current_parts(e):
    """Privileged: labels of the command each zone executes THIS tick (union per zone)."""
    env = e.env
    labs = [set() for _ in range(A)]
    cnt = [False] * A
    for s in env.active():
        nz = s.pending if s.pending >= 0 else int(s.spec.positions[s.t])
        ag = C.E.ZONE_AGENT.get(nz)
        if ag is None:
            continue
        labs[ag].update(int(t) for t in s.spec.commands[s.t])
        cnt[ag] = True
    return [(e.ready[i] > 0, cnt[i], scores_of(sorted(labs[i]))) for i in range(A)]


def policy(kind, e):
    if kind == "ordinary":
        return np.zeros(A, np.int64)
    if kind in ("fixed_low", "local", "messages"):
        return RA.rule(e.local(), kind)
    x = e.local()
    if kind == "local_no_lure":
        a = RA.rule(x, "local")
        op = a // MSGS
        op[np.isin(op, (3, 4))] = 1
        return op * MSGS
    if kind == "joint_local":
        return joint([local_parts(x[i]) for i in range(A)])
    if kind == "joint_privileged":
        return joint(current_parts(e))
    raise ValueError(kind)


KINDS = ("ordinary", "fixed_low", "local", "local_no_lure", "messages", "joint_local", "joint_privileged")


def run_fold(fold):
    bank = History(Zero())
    bundles = K.evaluation_bundles(fold, CFG["seeds"][0], CFG["select_bundles"])
    out = {}
    for kind in KINDS:
        rows = []
        for b in bundles:
            e = Mission(bank)
            e.reset(b)
            while not e.done:
                e.step(policy(kind, e))
            r = e.summary()
            st = r["streams"]
            r["dead_ends"] = sum(s["dead_ends"] for s in st)
            r["dead_end_exposures"] = sum(s["dead_end_exposures"] for s in st)
            r["exposed"] = sum(s["exposed"] for s in st)
            r["outage_ticks"] = (1 - r["service_availability"]) * r["ticks"]
            rows.append(r)
        out[kind] = rows
    return out


def per_bundle(rows, key):
    if key == "P1":
        return np.array([r["protected"] for r in rows], float), np.array([r["eligible"] for r in rows], float)
    return np.array([r[key] for r in rows], float), None


def paired(a, b, key, n=4000, seed=0):
    rng = np.random.default_rng(seed)
    xa, wa = per_bundle(a, key)
    xb, _ = per_bundle(b, key)
    m = len(xa)
    idx = rng.integers(0, m, (n, m))
    if key == "P1":
        d = xa.sum() / wa.sum() - xb.sum() / wa.sum()
        bs = (xa[idx].sum(1) - xb[idx].sum(1)) / wa[idx].sum(1)
    else:
        d = (xa - xb).mean()
        bs = (xa - xb)[idx].mean(1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return float(d), float(lo), float(hi)


def main():
    t0 = time.time()
    res = {"note": "dev-PC reproduction of cage_pilot RULE_AUDIT plus non-deployable references; "
                   "development select attackers (MF1/MF4, seed 10 draws, 120 bundles)", "folds": {}}
    for fold in CFG["folds"]:
        rows = run_fold(fold)
        agg = {}
        for k, rr in rows.items():
            a = aggregate(rr)
            for extra in ("dead_ends", "dead_end_exposures", "exposed", "outage_ticks"):
                a[extra] = float(np.mean([r[extra] for r in rr]))
            agg[k] = a
        diffs = {}
        for k in KINDS:
            if k == "fixed_low":
                continue
            diffs[f"{k} - fixed_low"] = {m: paired(rows[k], rows["fixed_low"], m) for m in ("E1", "P1", "depth", "cost")}
        for a, b in (("messages", "local"), ("joint_local", "local"), ("joint_local", "messages"),
                     ("joint_privileged", "joint_local")):
            diffs[f"{a} - {b}"] = {m: paired(rows[a], rows[b], m) for m in ("E1", "P1", "depth", "cost")}
        res["folds"][fold] = {"summary": agg, "paired": diffs}
        print(fold, "done", round(time.time() - t0, 1), "s", flush=True)
    res["seconds"] = time.time() - t0
    OUTF.write_text(json.dumps(res, indent=1), encoding="utf-8")
    for fold, v in res["folds"].items():
        print(f"\n== {fold}")
        print(f"{'rule':18s} {'E1':>7s} {'P1':>6s} {'depth':>6s} {'cost':>6s} {'avail':>6s} {'handoff':>7s} {'deadend':>7s} {'deny':>5s} {'prep':>5s} {'msgs':>5s}")
        for k in KINDS:
            a = v["summary"][k]
            print(f"{k:18s} {a['E1']:7.3f} {a['P1']:6.3f} {a['depth']:6.3f} {a['cost']:6.2f} {a['service_availability']:6.3f} "
                  f"{a['handoffs']:7.2f} {a['dead_ends']:7.2f} {a['denials']:5.1f} {a['prepares']:5.1f} {a['messages']:5.1f}")
        print("paired (mean [95% bundle bootstrap])")
        for name, d in v["paired"].items():
            print(f"  {name:32s} " + "  ".join(f"{m} {x[0]:+.3f} [{x[1]:+.3f},{x[2]:+.3f}]" for m, x in d.items()))


if __name__ == "__main__":
    main()
