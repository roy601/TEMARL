# -*- coding: utf-8 -*-
"""EEMARL v3: zone-standing addendum on CasinoLimit (goal privesc) and the choice of its comparator (a)
(development data only; no training).

Why (the study owner's decision of 2026-12-30). CasinoLimit's comparator (a) is chosen the way CAM-LDS's was
(PLAN 8, decision 2, and the CAM-LDS addendum in results/standing_zones): first a small test of standing low_network
decoys zone by zone, then the strongest deployable rule by E1 (ties: P1, then cost per engaged).

What it runs. On the learners' own development score bundles (CL1 and CL4 select runs, seeds 10-19, 240 bundles each,
the Stage 2 jobs' bundles), every subset of the four honeypot zones (start, bastion, meet, intranet) over the three
joint predicted bases (joint:predicted, joint:predicted_burn, joint:predicted_sum). A zone in the subset whose base action
is ordinary and which has no want answers low_network (v3_stage3b.ZoneStanding, the CAM-LDS addendum's rule).

Checks, in every job: the score bundles equal the Stage 2 job's; the empty subset equals the base rule's Stage 2 summary
and the full subset equals its '+low' summary exactly.

Choice. Candidates = every deployable rule of the Stage 2 CasinoLimit privesc jobs + every addendum rule. The level is
the mean of the two fold means over seeds 10-19 (v3_headroom.level). The choice is v3_headroom's: max E1, then P1, then
the lowest cost per engaged.

  python v3_cl_standing.py --smoke             the 6 checked subsets (empty and full of each base) on CL1 s10 (~20 s)
  python v3_cl_standing.py --workers 6         20 jobs into results/standing_zones_cl/jobs, then the report
  python v3_cl_standing.py --report            STANDING_ZONES_CL.md / .json from the jobs (no simulation)

No v3 file is changed. Nothing in results/ is written except results/standing_zones_cl/.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import v3_setup as V  # noqa: E402  first
import v3_stage3b as S3B

VERSION = "EEMARL v3 CasinoLimit zone-standing addendum 0.1 (2026-12-30)"
DATASET, GOAL = "casinolimit", "privesc"
BASES = ("joint:predicted", "joint:predicted_burn", "joint:predicted_sum")
FOLDS = ("CL1", "CL4")
SEEDS = tuple(range(10, 20))
OUT = V.RESULTS / "standing_zones_cl"
STAGE2 = V.RESULTS / "stage2" / f"{DATASET}_{GOAL}" / "jobs"
METRICS = ("E1", "P1", "depth", "cost_per_engaged")


def _sha_file(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


_LOADED = _sha_file(Path(__file__))


def code_identity():
    if _sha_file(Path(__file__)) != _LOADED:
        raise RuntimeError("v3_cl_standing.py changed while this process was running. Restart it.")
    return V.world().paths.fingerprint({"stage3b": S3B.code_identity(), "cl_standing": _LOADED, "version": VERSION})


def zone_short():
    w = V.world()
    return tuple(w.E.ZONES[w.E.AGENT_ZONE[i]] for i in range(w.E.N_AGENTS))


def zone_name(base, zones):
    zs = zone_short()
    return f"{base}+low[{','.join(zs[z] for z in sorted(zones))}]"


class ZoneStanding(S3B.ZoneStanding):
    """v3_stage3b.ZoneStanding with CasinoLimit's zone names (the rule itself is unchanged)."""

    def __init__(self, base, zones, a=1):
        super().__init__(base, zones, a)
        self.name = zone_name(base.name, self.zones)


def make_rule(base, zones, fold):
    import v3_rules as R
    return lambda env: ZoneStanding(R.build(base, env, V.world().cfg, fold), zones)


def subsets():
    n = V.world().E.N_AGENTS
    return [c for k in range(0, n + 1) for c in itertools.combinations(range(n), k)]


def _init_worker():
    V.load(DATASET, GOAL)


def job(args):
    """One (fold, seed): the chosen subsets of every base on the Stage 2 job's score bundles, with the checks."""
    import v3_headroom as HR
    import v3_rules as R
    fold, seed, out, only_checked = args
    w = V.world()
    if (w.dataset, w.goal) != (DATASET, GOAL):
        raise RuntimeError(f"this process holds {w.dataset} (goal {w.goal})")
    HR._R = R
    t0 = time.time()
    bundles = V.score_bundles(fold, seed)
    keys = w.paths.fingerprint([[b.key.get("runs"), b.key.get("offsets")] for b in bundles])
    st2 = json.loads((STAGE2 / f"{fold}_s{seed}.json").read_text("utf-8"))
    problems = []
    if st2.get("bundle_keys_sha256") != keys:
        problems.append("score bundles differ from the Stage 2 job")
    full = tuple(range(w.E.N_AGENTS))
    rules = {}
    for base in BASES:
        for z in ([(), full] if only_checked else subsets()):
            rows, _, _ = HR.play(make_rule(base, z, fold), bundles, fold)
            rules[zone_name(base, z)] = {"summary": HR.summary_of(rows)}
        for z, ref in (((), base), (full, base + "+low")):
            got = json.loads(json.dumps(rules[zone_name(base, z)]["summary"]))
            if ref not in st2["rules"]:
                problems.append(f"Stage 2 has no {ref}")
            elif got != st2["rules"][ref]["summary"]:
                problems.append(f"{zone_name(base, z)} differs from Stage 2's {ref}")
    res = {"version": VERSION, "dataset": DATASET, "goal": GOAL, "fold": fold, "seed": int(seed),
           "bundle_keys_sha256": keys, "only_checked": bool(only_checked), "rules": rules, "problems": problems,
           "seconds": time.time() - t0, "code": code_identity()}
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    return fold, seed, problems, res["seconds"]


def run_all(workers):
    jobs = [(f, s, str(OUT / "jobs" / f"{f}_s{s}.json"), False) for f in FOLDS for s in SEEDS]
    todo = []
    for j in jobs:
        p = Path(j[2])
        if p.exists():
            old = json.loads(p.read_text("utf-8"))
            if old.get("code") == code_identity() and not old.get("only_checked") and not old.get("problems"):
                continue
        todo.append(j)
    print(f"{len(jobs) - len(todo)} of {len(jobs)} jobs already done; running {len(todo)} with {workers} workers",
          flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=max(1, workers), initializer=_init_worker) as ex:
        for k, (f, s, pr, sec) in enumerate(ex.map(job, todo), 1):
            print(f"[{k}/{len(todo)}] {f} s{s}: {sec:.0f}s, {'PROBLEM ' + '; '.join(pr) if pr else 'ok'} "
                  f"({time.time() - t0:.0f}s)", flush=True)


def report():
    import v3_headroom as HR
    import v3_rules as R
    per, problems, codes = {}, [], set()
    for f in FOLDS:
        for s in SEEDS:
            p = OUT / "jobs" / f"{f}_s{s}.json"
            if not p.exists():
                raise FileNotFoundError(f"{p.relative_to(V.HERE)} is missing: run the jobs first")
            j = json.loads(p.read_text("utf-8"))
            if j.get("only_checked"):
                raise RuntimeError(f"{p.relative_to(V.HERE)} is a smoke job")
            problems += [f"{f} s{s}: {x}" for x in j["problems"]]
            codes.add(j["code"])
            for n, r in j["rules"].items():
                per.setdefault(n, {}).setdefault(f, {})[s] = r["summary"]
            st2 = json.loads((STAGE2 / f"{f}_s{s}.json").read_text("utf-8"))
            for n, r in st2["rules"].items():
                if R.is_deployable(n) and n != "null":
                    per.setdefault(n, {}).setdefault(f, {})[s] = r["summary"]
    if len(codes) != 1:
        problems.append(f"the jobs were written by {len(codes)} code identities")
    names = sorted(per)
    sets = {"10-19": SEEDS, "10-14": tuple(s for s in SEEDS if s < 15), "15-19": tuple(s for s in SEEDS if s >= 15)}
    lv = {k: {n: {m: HR.level({f: {s: per[n][f][s] for s in ss} for f in per[n]}, m) for m in METRICS}
              for n in names} for k, ss in sets.items()}
    L0 = lv["10-19"]
    key = lambda n: (L0[n]["E1"], L0[n]["P1"] or 0.0, -(L0[n]["cost_per_engaged"] or 9e9))
    ranked = sorted(names, key=key, reverse=True)
    choice = ranked[0]
    refs = [n for n in ("fixed_1", "joint:predicted_sum+low") if n in per and n != choice]
    contrasts = {r: {m: HR.contrast(per[choice], per[r], m) for m in METRICS} for r in refs}
    ties = [n for n in ranked[1:] if L0[n]["E1"] == L0[choice]["E1"]]
    out = {"version": VERSION, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "dataset": DATASET, "goal": GOAL,
           "folds": FOLDS, "seeds": SEEDS, "bases": BASES, "levels": lv, "ranked": ranked, "choice": choice,
           "ties_on_E1": ties, "contrasts": contrasts, "problems": problems, "code": sorted(codes)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "STANDING_ZONES_CL.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    write_md(out, R)
    return out


def _f(x, d=3):
    return "–" if x is None else f"{x:.{d}f}"


def _c(c, d=3):
    if c is None:
        return "–"
    ci = "" if c.get("low") is None else f" [{c['low']:+.{d}f}, {c['high']:+.{d}f}]"
    return f"{c['mean']:+.{d}f}{ci} ({c['folds_positive']}/{c['folds']})"


def write_md(o, R):
    lv, ranked = o["levels"], o["ranked"]
    L = ["# CasinoLimit: standing decoys by zone, and comparator (a) (development data)", "",
         f"{o['version']}; written {o['written']}. CasinoLimit, goal `{o['goal']}`, folds {', '.join(o['folds'])}, "
         "seeds 10-19 (the learners' own development score bundles, the Stage 2 jobs' bundles). Standing low_network "
         "decoys only in the listed zones (a zone without a want whose base action is ordinary answers low_network). "
         "Empty list = the base rule; all four = the base rule's '+low' (both checked equal to Stage 2 exactly). "
         "**Development data, not an independent evaluation.**", "",
         "## Ranking (every deployable rule of Stage 2 and every zone subset; seeds 10-19)", "",
         "Order: E1, then P1, then the lowest cost per engaged (v3_headroom's choice of the best deployable rule).", "",
         "| Rank | Rule | E1 | P1 | depth | cost per engaged | E1, seeds 10-14 | E1, seeds 15-19 |",
         "|---|---|---|---|---|---|---|---|"]
    for k, n in enumerate(ranked[:15], 1):
        a, b, c = lv["10-19"][n], lv["10-14"][n], lv["15-19"][n]
        L.append(f"| {k} | `{R.label(n)}` | " + " | ".join(_f(a[m]) for m in METRICS) + f" | {_f(b['E1'])} | "
                 f"{_f(c['E1'])} |")
    L += ["", f"**Choice by the rule above: `{R.label(o['choice'])}`.**"
          + (f" Tied on E1: {', '.join('`' + R.label(t) + '`' for t in o['ties_on_E1'])}." if o["ties_on_E1"] else ""),
          "", "## The choice against the earlier candidates (paired by fold and seed: mean [95% CI] (folds better))", "",
          "| Contrast | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|"]
    for r, cs in o["contrasts"].items():
        L.append(f"| `{R.label(o['choice'])}` − `{R.label(r)}` | " + " | ".join(_c(cs[m]) for m in METRICS) + " |")
    L += ["", "## Every addendum rule (seeds 10-19)", "", "| Rule | E1 | P1 | depth | cost per engaged |",
          "|---|---|---|---|---|"]
    for n in sorted(x for x in lv["10-19"] if "+low[" in x):
        L.append(f"| `{n}` | " + " | ".join(_f(lv["10-19"][n][m]) for m in METRICS) + " |")
    L += ["", "Problems: " + ("; ".join(o["problems"]) if o["problems"] else "none")]
    (OUT / "STANDING_ZONES_CL.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def smoke():
    _init_worker()
    f, s, pr, sec = job(("CL1", 10, None, True))
    print(f"SMOKE CL1 s10: {sec:.0f}s, {'PROBLEM ' + '; '.join(pr) if pr else 'empty and full subsets equal Stage 2'}")
    return 0 if not pr else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    if a.smoke:
        return smoke()
    _init_worker()
    if not a.report:
        run_all(a.workers)
    o = report()
    print(f"STANDING_ZONES_CL written; choice {o['choice']}; problems: {o['problems'] or 'none'}")
    return 0 if not o["problems"] else 1


if __name__ == "__main__":
    sys.exit(main())
