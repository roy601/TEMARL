"""Independent vs coordinated heuristic in the concurrent simulator (engineering check 0.1, 2026-12-18).

Question: with the same replays, observations and slot budget, does joint allocation of the shared high slot
(coordinated) protect more than each zone acting alone (independent)? No learning is involved.

Data: the validation splits of folds S2, S3 and S6, the only splits with more than one run. They hold 4 distinct
recorded attacks (6 unique pairs). No test split is read. Every result here reuses these 4 traces many times
(schedules and uniform draws), so it is an ENGINEERING CHECK of the rules and of the workload, not evidence
about attacks in general. Path C (new run-grouped train / validation / test bundles) is needed for that.

Schedules: both orders of every pair, offsets (o1, o2) in 0..8 with the smaller one 0 (17 per pair).
Draws: 20 pre-drawn uniform sets per run (the same draw r of a run in every schedule, setting and policy).
Settings: primary K=1, dead-end 0; sensitivities K=2; dead-end 0.4; both (v.1 values).
Reference "alone": each run replayed alone under the same setting and heuristic.

Run:  python compare.py            (writes results/heuristics.json and results/HEURISTICS.md)
"""
from __future__ import annotations

import collections
import hashlib
import itertools
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np

import heuristics as H
import sim as S

os.chdir(S.V1)
from eemarl import cells  # noqa: E402

MAXOFF = 8
DRAWS = 20
SEED = 88_000_000
OUT = HERE / "results"


def code_identity():
    return {p: hashlib.sha256((HERE / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for p in ("sim.py", "heuristics.py", "compare.py")}


def eligible_runs():
    folds = {f["fold"]: f for f in cells.folds()}
    seen = {}
    for k in ("S2", "S3", "S6"):
        for r in cells.P.runs(folds[k], "val"):
            seen.setdefault(r["id"], r)
    return [seen[k] for k in sorted(seen)]


def schedules():
    return [o for o in itertools.product(range(MAXOFF + 1), repeat=2) if min(o) == 0]


def episode_row(env, st, rows, pol):
    el = [r for r in rows if r["p1"]]
    return {"E1": float(np.mean([r["dwell"] for r in rows])),
            "P1": float(np.mean([r["protected"] for r in el])) if el else None,
            "n_eligible": len(el), "cost": st["cost"], "ticks": st["ticks"],
            "denied": st["denied_requests"], "binding": st["budget_binding_ticks"],
            "same_zone": st["same_zone_ticks"], "high_executed": st["high_executed"],
            "unserved_high_wants": getattr(pol, "_unserved", 0),
            **{k: float(sum(r[k] for r in rows)) for k in ("lure_engagements", "partners_found", "dead_ends",
                                                          "capacity_blocks", "handoffs_engaged", "lure_chains",
                                                          "exposed", "dead_end_exposures")},
            "streams": [{k: r[k] for k in ("run", "offset", "dwell", "protected", "p1", "exposed")} for r in rows]}


class Counting:
    """Wraps a heuristic and counts high wants that do not get a slot (comparable across both heuristics)."""
    def __init__(self, pol, env):
        self.pol, self.env, self._unserved = pol, env, 0

    def __call__(self, view):
        a = self.pol(view)
        W = self.pol.wants(view) if hasattr(self.pol, "wants") else H.agent_wants(self.env, view, self.pol.privileged)
        wants = sum(w["high"] for w in W.values())
        executed = sum(int(x) in S.HIGH for x in self.env.arbitrate(a))
        self._unserved += max(0, wants - executed)
        return a


def run_setting(name, rules, runs, draws):
    env = S.ConcurrentEnv(cells.config()[0], rules)
    out = {}
    for pname, P in H.POLICIES.items():
        rows = []
        for ia, ib in itertools.combinations(range(len(runs)), 2):
            for off in schedules():
                for r in range(DRAWS):
                    pol = Counting(P(env), env)
                    st, srows = S.run_episode(env, [draws[ia][r], draws[ib][r]], list(off), pol)
                    row = episode_row(env, st, srows, pol)
                    row.update(pair=f"{runs[ia]['id']} + {runs[ib]['id']}", offsets=list(off), draw=r)
                    rows.append(row)
        alone = []
        for i in range(len(runs)):
            for r in range(DRAWS):
                pol = Counting(P(env), env)
                st, srows = S.run_episode(env, [draws[i][r]], [0], pol)
                alone.append(dict(episode_row(env, st, srows, pol), run=runs[i]["id"], draw=r))
        out[pname] = {"pairs": rows, "alone": alone}
    return out


def agg(rows):
    m = lambda k: float(np.mean([x[k] for x in rows]))
    p1 = [x["P1"] for x in rows if x["P1"] is not None]
    ticks = sum(x["ticks"] for x in rows)
    per_tick = lambda k: sum(x[k] for x in rows) / ticks
    n_lure = sum(x["lure_engagements"] for x in rows)
    return {"episodes": len(rows), "E1_per_stream": m("E1"), "P1": float(np.mean(p1)) if p1 else None,
            "episodes_with_eligible_stream": len(p1), "cost_per_episode": m("cost"), "cost_per_tick": per_tick("cost"),
            "ticks_per_episode": m("ticks"), "budget_denials_per_tick": per_tick("denied"),
            "budget_binding_tick_share": per_tick("binding"), "unserved_high_wants_per_tick": per_tick("unserved_high_wants"),
            "same_zone_tick_share": per_tick("same_zone"), "high_executed_per_tick": per_tick("high_executed"),
            "lure_engagements_per_episode": m("lure_engagements"),
            "partner_found_share_of_lures": sum(x["partners_found"] for x in rows) / n_lure if n_lure else None,
            "handoffs_engaged_per_episode": m("handoffs_engaged"), "chains_per_episode": m("lure_chains"),
            "dead_ends_per_episode": m("dead_ends"), "capacity_blocks_per_episode": m("capacity_blocks"),
            "exposed_streams_per_episode": m("exposed")}


def paired(ind, coo, metric):
    """coordinated - independent, matched by (pair, offsets, draw); per-pair means (6 pairs = the real units)."""
    key = lambda x: (x["pair"], tuple(x["offsets"]), x["draw"])
    a = {key(x): x for x in ind}
    d = [(k[0], coo_x[metric] - a[k][metric]) for k, coo_x in ((key(x), x) for x in coo)
         if coo_x[metric] is not None and a[k][metric] is not None]
    by = collections.defaultdict(list)
    for p, v in d:
        by[p].append(v)
    per_pair = {p: float(np.mean(v)) for p, v in sorted(by.items())}
    return {"episodes": len(d), "mean_diff": float(np.mean([v for _, v in d])),
            "per_pair": per_pair, "pairs_better": sum(v > 0 for v in per_pair.values()),
            "pairs_worse": sum(v < 0 for v in per_pair.values()), "pairs": len(per_pair)}


def main():
    t0 = time.time()
    cfg, _ = cells.config()
    runs = eligible_runs()
    draws = [cells.R.specs([r], SEED + i, DRAWS, cfg) for i, r in enumerate(runs)]
    res = {"version": S.VERSION, "code": code_identity(), "runs": [(r["id"], r["scenario"]) for r in runs],
           "p1_eligible_runs": [r["id"] for r, d in zip(runs, draws) if d[0].p1],
           "schedules_per_pair": len(schedules()), "draws": DRAWS, "seed": SEED, "settings": {}}
    for name, rules in S.SETTINGS.items():
        raw = run_setting(name, rules, runs, draws)
        res["settings"][name] = {
            "rules": rules.to_dict(),
            "together": {p: agg(raw[p]["pairs"]) for p in raw},
            "alone": {p: agg(raw[p]["alone"]) for p in raw},
            "coordinated_minus_independent": {m: paired(raw["independent"]["pairs"], raw["coordinated"]["pairs"], m)
                                              for m in ("E1", "P1", "cost")},
            "privileged_coordinated_minus_independent": {
                m: paired(raw["independent_privileged"]["pairs"], raw["coordinated_privileged"]["pairs"], m)
                for m in ("E1", "P1", "cost")},
            "protection_first_minus_independent_privileged": {
                m: paired(raw["independent_privileged"]["pairs"], raw["protection_first_privileged"]["pairs"], m)
                for m in ("E1", "P1", "cost")},
        }
        print(f"{name}: done ({time.time() - t0:.0f}s)", flush=True)
    res["seconds"] = time.time() - t0
    OUT.mkdir(exist_ok=True)
    (OUT / "heuristics.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    write_md(res)
    return res


def write_md(res):
    f = lambda x, d=2: "-" if x is None else f"{x:.{d}f}"
    L = ["# Concurrent simulator: independent vs coordinated heuristic (engineering check)", "",
         f"{res['version']}. Validation runs only: {', '.join(r for r, _ in res['runs'])} "
         f"(4 distinct attacks, 6 pairs; P1-eligible: {', '.join(res['p1_eligible_runs']) or 'none'}).",
         f"{res['schedules_per_pair']} schedules per pair, {res['draws']} uniform draws per run. "
         "These reuse the same 4 traces many times: an engineering check of rules and workload, not evidence.",
         "The *_privileged rows see the current command (sealed from learned policies): a ceiling reference only.", ""]
    for name, s in res["settings"].items():
        L += [f"## {s['rules']['name']}", "",
              "| Heuristic | E1 per stream (together / alone) | P1 (together / alone) | Cost per episode | "
              "Budget denials per tick | Unserved high wants per tick | Partner found (share of engaged lures) | "
              "Handoffs engaged | Chains | Dead ends | Capacity blocks | Same-zone ticks |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for p in H.POLICIES:
            t, a = s["together"][p], s["alone"][p]
            L.append(f"| {p} | {f(t['E1_per_stream'])} / {f(a['E1_per_stream'])} | {f(t['P1'], 3)} / {f(a['P1'], 3)} | "
                     f"{f(t['cost_per_episode'])} | {f(t['budget_denials_per_tick'], 3)} | "
                     f"{f(t['unserved_high_wants_per_tick'], 3)} | {f(t['partner_found_share_of_lures'], 3)} | "
                     f"{f(t['handoffs_engaged_per_episode'])} | {f(t['chains_per_episode'])} | "
                     f"{f(t['dead_ends_per_episode'])} | {f(t['capacity_blocks_per_episode'])} | "
                     f"{f(t['same_zone_tick_share'], 3)} |")
        for key, title in (("coordinated_minus_independent", "Allowed information"),
                           ("privileged_coordinated_minus_independent", "Privileged (ceiling reference)"),
                           ("protection_first_minus_independent_privileged",
                            "Privileged, protection-first vs independent")):
            L += ["", f"{title}: coordinated minus independent, matched by pair, schedule and draw "
                  "(per-pair means; the 6 pairs are the real units):", ""]
            for m, d in s[key].items():
                pp = ", ".join(f"{k}: {v:+.3f}" for k, v in d["per_pair"].items())
                L.append(f"- {m}: {d['mean_diff']:+.3f} (pairs better {d['pairs_better']}/{d['pairs']}, "
                         f"worse {d['pairs_worse']}) - {pp}")
        L.append("")
    (OUT / "HEURISTICS.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
