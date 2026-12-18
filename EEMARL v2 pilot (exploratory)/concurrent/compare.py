"""Heuristic comparison in the concurrent simulator, version 0.2 (engineering check, 2026-12-18). No learning.

Question: with the same replays, information, local response rule and slot budget, how do E1, P1 and cost change
when ONE part of the joint rule changes (slot allocation, denied-response handling, partner provision)?

Data: the validation splits of folds S2, S3 and S6, the only splits with more than one run. They hold 4 distinct
recorded attacks, giving 6 pairs that share attacks (the pairs are NOT independent samples). No test split is
read. The schedules that overlap two attacks are synthetic, and the 20 uniform draws per run are simulation
draws of the same attack, not new attacks. Everything here is descriptive engineering evidence.

Rules: heuristics.factorial(), 3 information levels x 2 x 2 x 2 = 24 rules; settings sim.SETTINGS.
Reference "alone": each run replayed alone under the same setting and rule.

Run:     python compare.py            -> results/v0.2/ (episodes_<setting>.json.gz, summary.json, HEURISTICS.md)
Verify:  python compare.py verify     recomputes every saved number from the saved episode rows
The 0.1 results (results/heuristics.json, results/HEURISTICS.md) are kept unchanged; the 0.1 code is in git
commit fa969e0c3.
"""
from __future__ import annotations

import collections
import gzip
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
from eemarl import cells, paths  # noqa: E402

MAXOFF = 8
DRAWS = 20
SEED = 88_000_000
OUT = HERE / "results" / "v0.2"
STREAM_SUMS = ("lure_engagements", "terminal_lures", "exposed_lures", "handoffs_reserved", "redirects",
               "redirects_engaged", "lure_chains", "dead_ends", "capacity_blocks", "dead_end_exposures")
POLICY_SUMS = ("high_wants", "high_wants_unserved", "partners_added", "lures_without_partner")
COLUMNS = (("setting", "rule", "kind", "pair", "o1", "o2", "draw", "ticks", "cost", "high_executed", "env_denied",
            "same_zone_ticks") + POLICY_SUMS + STREAM_SUMS
           + ("run_a", "dwell_a", "protected_a", "p1_a", "exposed_a", "run_b", "dwell_b", "protected_b", "p1_b",
              "exposed_b"))
METRICS = ("E1", "P1", "joint", "cost", "high_executed")


def rule_name(c):
    return "/".join(c)


def identity(runs, draws):
    """Data, configuration, inherited code and local code, so a stale result can be recognised."""
    cfg, base = cells.config()
    return {
        "version": S.VERSION,
        "local_code_sha256": {p: paths.sha_lf(HERE / p) for p in ("sim.py", "heuristics.py", "compare.py")},
        "inherited_code_sha256": paths.execution_code_identity(),
        "data": {r["id"]: paths.fingerprint({k: r[k] for k in ("id", "scenario", "commands", "positions", "goal")})
                 for r in runs},
        "draws_sha256": paths.fingerprint([[d.u for d in ds] for ds in draws]),
        "env_config": cfg.to_dict(), "base_rules": base.to_dict(),
        "settings": {k: v.to_dict() for k, v in S.SETTINGS.items()},
        "design": {"max_offset": MAXOFF, "draws": DRAWS, "seed": SEED, "rules": [rule_name(c) for c in H.factorial()],
                   "folds": ["S2", "S3", "S6"], "split": "val"}}


def eligible_runs():
    folds = {f["fold"]: f for f in cells.folds()}
    seen = {}
    for k in ("S2", "S3", "S6"):
        for r in cells.P.runs(folds[k], "val"):
            seen.setdefault(r["id"], r)
    return [seen[k] for k in sorted(seen)]


def schedules():
    return [o for o in itertools.product(range(MAXOFF + 1), repeat=2) if min(o) == 0]


class Counting:
    """Wraps a rule and sums its per-decision counts (high wants, unserved wants, partners added)."""

    def __init__(self, pol):
        self.pol, self.sums = pol, dict.fromkeys(POLICY_SUMS, 0)

    def __call__(self, view):
        a = self.pol(view)
        for k in POLICY_SUMS:
            self.sums[k] += self.pol.last[k]
        return a


def episode_row(setting, rule, kind, pair, off, draw, st, streams, sums):
    row = {"setting": setting, "rule": rule, "kind": kind, "pair": pair, "o1": off[0], "o2": off[1], "draw": draw,
           "ticks": st["ticks"], "cost": st["cost"], "high_executed": st["high_executed"],
           "env_denied": st["denied_requests"], "same_zone_ticks": st["same_zone_ticks"], **sums}
    for k in STREAM_SUMS:
        row[k] = sum(x[k] for x in streams)
    for tag, x in zip("ab", list(streams) + [None] * (2 - len(streams))):
        row.update({f"run_{tag}": x and x["run"], f"dwell_{tag}": x and x["dwell"],
                    f"protected_{tag}": x and x["protected"], f"p1_{tag}": x and x["p1"],
                    f"exposed_{tag}": x and x["exposed"]})
    return row


def run_setting(name, runs, draws):
    env = S.ConcurrentEnv(cells.config()[0], S.SETTINGS[name])
    rows = []
    for c in H.factorial():
        for ia, ib in itertools.combinations(range(len(runs)), 2):
            for off in schedules():
                for r in range(DRAWS):
                    pol = Counting(H.Joint(env, *c))
                    st, srows = S.run_episode(env, [draws[ia][r], draws[ib][r]], list(off), pol)
                    if any(not x["completed"] for x in srows):
                        raise RuntimeError("an episode ended with an unfinished stream")
                    rows.append(episode_row(name, rule_name(c), "pair", f"{runs[ia]['id']} + {runs[ib]['id']}", off, r,
                                            st, srows, pol.sums))
        for i in range(len(runs)):
            for r in range(DRAWS):
                pol = Counting(H.Joint(env, *c))
                st, srows = S.run_episode(env, [draws[i][r]], [0], pol)
                rows.append(episode_row(name, rule_name(c), "alone", runs[i]["id"], (0, 0), r, st, srows, pol.sums))
    return rows


# ── aggregation: pure functions of the saved episode rows ─────────────────────────────────────────────────────

def _streams(x):
    return [t for t in "ab" if x[f"run_{t}"] is not None]


def agg(rows):
    st = [(x, t) for x in rows for t in _streams(x)]
    el = [(x, t) for x, t in st if x[f"p1_{t}"]]
    joint = [all(x[f"protected_{t}"] for t in _streams(x) if x[f"p1_{t}"]) for x in rows
             if any(x[f"p1_{t}"] for t in _streams(x))]
    ticks = sum(x["ticks"] for x in rows)
    n = len(rows)
    lures = sum(x["lure_engagements"] for x in rows)
    m = lambda k: sum(x[k] for x in rows) / n
    return {"episodes": n, "streams": len(st), "eligible_streams": len(el),
            "E1_per_stream": float(np.mean([x[f"dwell_{t}"] for x, t in st])),
            "P1_per_eligible_stream": float(np.mean([x[f"protected_{t}"] for x, t in el])) if el else None,
            "joint_protection": float(np.mean(joint)) if joint else None,
            "episodes_with_eligible_stream": len(joint),
            "cost_per_episode": m("cost"), "cost_per_tick": sum(x["cost"] for x in rows) / ticks,
            "ticks_per_episode": ticks / n, "high_agent_ticks_per_episode": m("high_executed"),
            "high_wants_unserved_per_tick": sum(x["high_wants_unserved"] for x in rows) / ticks,
            "env_budget_denials_per_tick": sum(x["env_denied"] for x in rows) / ticks,
            "same_zone_tick_share": sum(x["same_zone_ticks"] for x in rows) / ticks,
            **{f"{k}_per_episode": m(k) for k in STREAM_SUMS + ("partners_added", "lures_without_partner")},
            "handoff_reserved_share_of_lures": sum(x["handoffs_reserved"] for x in rows) / lures if lures else None}


def _values(x, metric):
    """The units a metric is averaged over: streams for E1, eligible streams for P1, episodes otherwise. With
    these units the mean paired difference equals the difference of the aggregates in agg()."""
    s = _streams(x)
    if metric == "E1":
        return [x[f"dwell_{t}"] for t in s]
    el = [t for t in s if x[f"p1_{t}"]]
    if metric == "P1":
        return [x[f"protected_{t}"] for t in el]
    if metric == "joint":
        return [float(all(x[f"protected_{t}"] for t in el))] if el else []
    return [float(x[metric])]


def paired(rows_a, rows_b, metric):
    """b - a, matched by pair, schedule, draw and stream; per-pair means. The 6 pairs share 4 attacks: descriptive."""
    key = lambda x: (x["pair"], x["o1"], x["o2"], x["draw"])
    A = {key(x): x for x in rows_a}
    if set(A) != {key(x) for x in rows_b}:
        raise ValueError("the two rules were not run on the same episodes")
    by = collections.defaultdict(list)
    for x in rows_b:
        a = A[key(x)]
        if (a["run_a"], a["run_b"]) != (x["run_a"], x["run_b"]):
            raise ValueError("stream order differs between the two rules")
        by[x["pair"]] += [vb - va for va, vb in zip(_values(a, metric), _values(x, metric), strict=True)]
    pp = {p: float(np.mean(v)) for p, v in sorted(by.items())}
    allv = [d for v in by.values() for d in v]
    return {"mean_diff": float(np.mean(allv)), "units": len(allv), "per_pair": pp,
            "pairs_higher": sum(v > 0 for v in pp.values()), "pairs_lower": sum(v < 0 for v in pp.values()),
            "pairs": len(pp)}


def contrasts(groups):
    """One part changed at a time, information and local rule held constant; plus the combined rule."""
    out = {}
    for info in H.INFO:
        base = (info, "rotating", "ordinary", "none")
        for label, other in (("slot allocation only (priority vs rotating)", (info, "priority", "ordinary", "none")),
                             ("denied handling only (cheap vs ordinary)", (info, "rotating", "cheap", "none")),
                             ("partner provision only (provide vs none)", (info, "rotating", "ordinary", "provide")),
                             ("all three parts together (joint rule vs independent)",
                              (info, "priority", "cheap", "provide"))):
            a, b = groups[rule_name(base)], groups[rule_name(other)]
            out[f"{info}: {label}"] = {m: paired(a, b, m) for m in METRICS}
    for label, (i1, i2) in (("information: current vs allowed (independent rule)", ("allowed", "current")),
                            ("information + local rule: current_goal vs current (independent rule)",
                             ("current", "current_goal"))):
        a = groups[rule_name((i1, "rotating", "ordinary", "none"))]
        b = groups[rule_name((i2, "rotating", "ordinary", "none"))]
        out[label] = {m: paired(a, b, m) for m in METRICS}
    return out


def summarise(all_rows):
    res = {}
    for setting in S.SETTINGS:
        rows = [x for x in all_rows if x["setting"] == setting]
        pairs = collections.defaultdict(list)
        alone = collections.defaultdict(list)
        for x in rows:
            (pairs if x["kind"] == "pair" else alone)[x["rule"]].append(x)
        res[setting] = {"rules": S.SETTINGS[setting].to_dict(),
                        "joint_protection_rule": ("episodes with at least one P1-eligible stream; 1 if every "
                                                  "eligible stream in the episode is protected"),
                        "together": {r: agg(v) for r, v in pairs.items()},
                        "alone": {r: agg(v) for r, v in alone.items()},
                        "contrasts": contrasts(pairs)}
    return res


# ── files ─────────────────────────────────────────────────────────────────────────────────────────────────────

def _write_gz(path, obj):
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        gz.write(json.dumps(obj).encode("utf-8"))
    tmp.replace(path)
    return paths.sha_file(path)


def _read_rows(path):
    d = json.loads(gzip.decompress(path.read_bytes()))
    if d["columns"] != list(COLUMNS):
        raise ValueError(f"{path.name}: unexpected columns")
    return [dict(zip(d["columns"], r)) for r in d["rows"]]


def _inputs():
    cfg, _ = cells.config()
    runs = eligible_runs()
    return runs, [cells.R.specs([r], SEED + i, DRAWS, cfg) for i, r in enumerate(runs)]


def _setting_job(name):
    return run_setting(name, *_inputs())


def main():
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time()
    runs, draws = _inputs()
    OUT.mkdir(parents=True, exist_ok=True)
    ident = identity(runs, draws)
    files, all_rows = {}, []
    with ProcessPoolExecutor(max_workers=len(S.SETTINGS)) as ex:     # each setting is independent and seeded
        results = dict(zip(S.SETTINGS, ex.map(_setting_job, list(S.SETTINGS))))
    for name in S.SETTINGS:
        rows = results[name]
        all_rows += rows
        f = OUT / f"episodes_{name}.json.gz"
        files[f.name] = _write_gz(f, {"columns": list(COLUMNS), "rows": [[x[c] for c in COLUMNS] for x in rows]})
        print(f"{name}: {len(rows)} episodes ({time.time() - t0:.0f}s)", flush=True)
    out = {"identity": ident, "identity_sha256": paths.fingerprint(ident), "files": files,
           "runs": [(r["id"], r["scenario"]) for r in runs],
           "p1_eligible_runs": [r["id"] for r, d in zip(runs, draws) if d[0].p1],
           "schedules_per_pair": len(schedules()), "draws": DRAWS, "settings": summarise(all_rows),
           "seconds": time.time() - t0}
    paths.write_json(OUT / "summary.json", out)
    write_md(out)
    return out


def verify():
    """Recompute everything from the saved episode rows; check hashes, counts, labels and the identity."""
    out = json.loads((OUT / "summary.json").read_text(encoding="utf-8"))
    runs, draws = _inputs()
    problems = []
    if out["identity_sha256"] != paths.fingerprint(identity(runs, draws)):
        problems.append("identity differs from the current code, data or design (stale results)")
    all_rows = []
    n_pairs = len(runs) * (len(runs) - 1) // 2
    expect = len(H.factorial()) * (n_pairs * len(schedules()) * DRAWS + len(runs) * DRAWS)
    for name in S.SETTINGS:
        f = OUT / f"episodes_{name}.json.gz"
        if not f.exists() or paths.sha_file(f) != out["files"].get(f.name):
            problems.append(f"{f.name} missing or changed")
            continue
        rows = _read_rows(f)
        keys = [(x["rule"], x["kind"], x["pair"], x["o1"], x["o2"], x["draw"]) for x in rows]
        if len(rows) != expect or len(set(keys)) != len(keys) or any(x["setting"] != name for x in rows):
            problems.append(f"{f.name}: {len(rows)} rows (expected {expect}) or duplicated / foreign labels")
        bad = [x for x in rows for t in _streams(x) if x[f"protected_{t}"] not in (0, 1) or x[f"dwell_{t}"] < 0]
        if bad:
            problems.append(f"{f.name}: values out of range")
        all_rows += rows
    if not problems and json.loads(json.dumps(paths._clean(summarise(all_rows)))) != out["settings"]:
        problems.append("summary.json differs from the numbers recomputed from the episode rows")
    print("verify:", "OK - every saved number was recomputed from the episode rows" if not problems else
          "FAIL - " + "; ".join(problems))
    return 0 if not problems else 1


def write_md(out):
    f = lambda x, d=2: "-" if x is None else f"{x:.{d}f}"
    L = ["# Concurrent simulator: heuristic comparison, version 0.2 (engineering check)", "",
         f"{out['identity']['version']}. Validation runs only: {', '.join(r for r, _ in out['runs'])}. "
         "4 distinct attacks give 6 pairs that share attacks: the pairs are not independent samples. "
         f"{out['schedules_per_pair']} synthetic overlap schedules per pair and {out['draws']} simulation draws per "
         "run; these are not new attacks. Response effects are simulated. Descriptive only.", "",
         "Rules are info/slot/denied/partner (see heuristics.py). `current` and `current_goal` use privileged "
         "information (the current command; goal commands): privileged-information references, not policies and "
         "not proven upper bounds. No learned policy is involved.", ""]
    for name, s in out["settings"].items():
        L += [f"## {s['rules']['name']}", "",
              "| Rule | E1 per stream (together / alone) | P1 per eligible stream (together / alone) | Joint protection "
              "| Cost per episode | Cost per tick | High agent-ticks per episode | Unserved high wants per tick "
              "| Capacity blocks | Handoffs reserved | Redirects engaged | Chains | Dead ends | Terminal lures |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r, t in s["together"].items():
            a = s["alone"][r]
            L.append(f"| {r} | {f(t['E1_per_stream'])} / {f(a['E1_per_stream'])} | "
                     f"{f(t['P1_per_eligible_stream'], 3)} / {f(a['P1_per_eligible_stream'], 3)} | "
                     f"{f(t['joint_protection'], 3)} | {f(t['cost_per_episode'])} | {f(t['cost_per_tick'], 3)} | "
                     f"{f(t['high_agent_ticks_per_episode'])} | {f(t['high_wants_unserved_per_tick'], 3)} | "
                     f"{f(t['capacity_blocks_per_episode'])} | {f(t['handoffs_reserved_per_episode'])} | "
                     f"{f(t['redirects_engaged_per_episode'])} | {f(t['lure_chains_per_episode'])} | "
                     f"{f(t['dead_ends_per_episode'])} | {f(t['terminal_lures_per_episode'])} |")
        L += ["", "Paired differences (second minus first, matched by pair, schedule and draw; in brackets the pairs "
              "higher / lower, out of 6 dependent pairs):", "",
              "| Comparison | E1 | P1 | Joint protection | Cost per episode | High agent-ticks |", "|---|---|---|---|---|---|"]
        for label, c in s["contrasts"].items():
            cell = lambda m, d=3: f"{c[m]['mean_diff']:+.{d}f} ({c[m]['pairs_higher']}/{c[m]['pairs_lower']})"
            L.append(f"| {label} | {cell('E1', 2)} | {cell('P1')} | {cell('joint')} | {cell('cost', 2)} | "
                     f"{cell('high_executed', 2)} |")
        L.append("")
    (OUT / "HEURISTICS.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(verify() if sys.argv[1:] == ["verify"] else (main() and 0))
