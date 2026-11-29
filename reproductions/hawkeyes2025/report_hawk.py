# -*- coding: utf-8 -*-
"""Hawkeyes replication: report and environment record. Written 2026-11-29, after all 940 jobs had finished;
it reads out/runs/ and applies the rules committed in TARGETS.csv and DECISIONS.md (16-22) unchanged.

    python reproductions/hawkeyes2025/report_hawk.py env      # this machine -> out/ENVIRONMENT_<machine>.json
    python reproductions/hawkeyes2025/report_hawk.py report   # TARGETS.csv vs ours -> REPORT.md, out/results.json,
                                                              # out/HASHES.txt
Nothing here trains or evaluates a model.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import statistics
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
RUNS = OUT / "runs"
sys.path.insert(0, str(HERE))
import hawk_env as H  # noqa: E402  (constants only: policies, FNR/FPR pairs)

SEEDS = range(10)
T975_DF9 = 2.2621571627                       # two-sided 95%, t with 9 degrees of freedom (10 seeds)
DEV_PC_JOBS = {f"S1_primary_HMARL_HiC_fnr0.05_s{s}" for s in (0, 1, 2, 3, 4, 5, 6, 7, 9)}   # DECISIONS 26

# The exact tolerance texts of TARGETS.csv and the rule each one states. Unknown text = refuse.
RULE_CI = "MATCH if the published value is inside our 95% CI over 10 seeds; CLOSE if within 2 percentage points"
RULE_ABOVE85 = "MATCH if the lower end of our 95% CI over 10 seeds is above 85; CLOSE if our mean is above 83"
RULE_BELOW75 = ("MATCH if, for both baselines, the upper end of our 95% CI over 10 seeds is below 75; "
                "CLOSE if both means are below 77")
RULE_NEAR100 = "MATCH if our 95% CI over 10 seeds reaches 98 or above; CLOSE if our mean is at least 95"

# target id -> where its numbers are: (scenario, reading, method, policy, fnr, key in the job file)
SOURCE = {f"T3.{p}": ("S1", "primary", "HMARL", p, 0.05, "eval") for p in H.POLICIES}
SOURCE.update({
    "S1.Ran.fnr010.ours": ("S1", "primary", "HMARL", "Ran", 0.10, "eval"),
    "S1.Ran.fnr010.baselines": ("S1", "primary", "baselines", "Ran", 0.10, ("Random", "Critical")),
    "S1.HiC.critical": ("S1", "primary", "baselines", "HiC", 0.05, "Critical"),
    "S2.MARL.HiE.fnr005": ("S2", "primary", "MARL", "HiE", 0.05, "eval"),
    "S2.HMARL.HiE.fnr020": ("S1", "primary", "HMARL", "HiE", 0.20, "eval"),
    "S2.MARL.HiE.fnr020": ("S2", "primary", "MARL", "HiE", 0.20, "eval"),
    "S2.MARL.Ran.fnr005": ("S2", "primary", "MARL", "Ran", 0.05, "eval"),
    "S2.MARL.RanE.fnr005": ("S2", "primary", "MARL", "RanE", 0.05, "eval"),
    "S2.MARL.Mix.fnr005": ("S2", "primary", "MARL", "Mix", 0.05, "eval"),
    "S3.SO.Old.Ran": ("S3", "primary", "SO", "Ran", 0.05, "eval"),
    "S3.SO.New.Ran": ("S3", "primary", "SO", "Ran", 0.05, "eval_new"),
    "S3.SO.Old.RanE": ("S3", "primary", "SO", "RanE", 0.05, "eval"),
    "S3.SO.New.RanE": ("S3", "primary", "SO", "RanE", 0.05, "eval_new"),
    "S3.Ours.New.Ran": ("S1", "primary", "HMARL", "Ran", 0.05, "eval_new"),
    "S3.Ours.New.Mix": ("S1", "primary", "HMARL", "Mix", 0.05, "eval_new"),
})


# ----------------------------------------------------------------------------- reading the runs
def job_name(scenario, reading, method, policy, fnr, seed):
    return f"{scenario}_{reading}_{method}_{policy}_fnr{fnr:.2f}_s{seed}"   # = run.job_name


def load(scenario, reading, method, policy, fnr, runs=RUNS):
    out = []
    for s in SEEDS:
        p = runs / (job_name(scenario, reading, method, policy, fnr, s) + ".json")
        if not p.exists():
            raise SystemExit(f"missing result: {p.name}")
        out.append(json.loads(p.read_text(encoding="utf-8")))
    return out


def dsr(jobs, key):
    vals = []
    for j in jobs:
        if key not in j:
            raise SystemExit(f"{key} not in {job_name(j['scenario'], j['reading'], j['method'], j['policy'], j['fnr'], j['seed'])}")
        vals.append(float(j[key]["dsr"]))
    return vals


def mean_ci(vals):
    assert len(vals) == len(SEEDS), vals
    m = statistics.fmean(vals)
    sd = statistics.stdev(vals)
    h = T975_DF9 * sd / math.sqrt(len(vals))
    return {"mean": m, "sd": sd, "lo": m - h, "hi": m + h, "values": vals}


def fmt(s):
    return f"{s['mean']:.2f} [{s['lo']:.2f}, {s['hi']:.2f}]"


# ----------------------------------------------------------------------------- verdict rules
def verdict(rule, published, s, s2=None):
    eps = 1e-9
    if rule == RULE_CI:
        p = float(published)
        if s["lo"] - eps <= p <= s["hi"] + eps:
            return "MATCH"
        return "CLOSE" if abs(s["mean"] - p) <= 2 + eps else "NO MATCH"
    if rule == RULE_ABOVE85:
        if s["lo"] > 85:
            return "MATCH"
        return "CLOSE" if s["mean"] > 83 else "NO MATCH"
    if rule == RULE_BELOW75:
        if s["hi"] < 75 and s2["hi"] < 75:
            return "MATCH"
        return "CLOSE" if s["mean"] < 77 and s2["mean"] < 77 else "NO MATCH"
    if rule == RULE_NEAR100:
        if s["hi"] >= 98 - eps:
            return "MATCH"
        return "CLOSE" if s["mean"] >= 95 - eps else "NO MATCH"
    raise SystemExit(f"tolerance text not recognised, refusing to guess a rule: {rule!r}")


def read_targets():
    with (HERE / "TARGETS.csv").open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def judge(targets, runs=RUNS):
    rows = []
    for t in targets:
        tid, tol = t["id"], t["tolerance"]
        base = {"id": tid, "table": t["table_or_figure"], "published": t["published"], "primary": t["primary"] == "yes"}
        if tol.upper().startswith("NOT ATTEMPTED"):
            rows.append(dict(base, verdict="NOT ATTEMPTED", ours=None, reason=tol.split(":", 1)[1].strip()))
            continue
        if tid not in SOURCE:
            raise SystemExit(f"no source for target {tid}")
        sc, rd, me, po, fnr, key = SOURCE[tid]
        jobs = load(sc, rd, me, po, fnr, runs)
        if isinstance(key, tuple):
            a, b = (mean_ci(dsr(jobs, k)) for k in key)
            rows.append(dict(base, verdict=verdict(tol, t["published"], a, b), ours={key[0]: a, key[1]: b}))
        else:
            s = mean_ci(dsr(jobs, key))
            rows.append(dict(base, verdict=verdict(tol, t["published"], s), ours=s))
    return rows


def paper_verdict(rows):
    prim = [r for r in rows if r["primary"]]
    bad = [r["id"] for r in prim if r["verdict"] != "MATCH"]
    if not bad:
        return "replicated (every primary target MATCH under the primary reading, DECISIONS 22)"
    if all(r["verdict"] == "NO MATCH" for r in prim):
        return "not replicated: every primary target (Table 3) is NO MATCH under the primary reading"
    return "partially replicated; primary targets not MATCH: " + ", ".join(bad)


# ----------------------------------------------------------------------------- outputs
def sha_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def write_hashes(out=OUT):
    files = sorted((p for p in out.rglob("*") if p.is_file() and p.name != "HASHES.txt" and p.suffix != ".tmp"),
                   key=lambda p: p.relative_to(out).as_posix())
    h = {p.relative_to(out).as_posix(): sha_lf(p) for p in files}
    (out / "HASHES.txt").write_bytes("".join(f"{v}  {k}\n" for k, v in h.items()).encode("utf-8"))
    return h


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(obj, indent=1, sort_keys=False) + "\n").encode("utf-8"))


def stage_env():
    import numpy
    import torch
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip()
    env = {"machine": platform.node(), "os": platform.platform(), "processor": platform.processor(),
           "logical_cpus": __import__("os").cpu_count(), "python": sys.version.split()[0],
           "torch": torch.__version__, "numpy": numpy.__version__, "repository_commit": commit,
           "recorded_by": "report_hawk.py env, after the run (run.py records no environment)"}
    dest = OUT / f"ENVIRONMENT_{platform.node()}.json"
    write_json(dest, env)
    print(f"env: {env['machine']} | Python {env['python']} | torch {env['torch']} | numpy {env['numpy']} -> {dest.name}")


# ----------------------------------------------------------------------------- the report
def context_tables(runs=RUNS):
    L = []
    # Scenario 1, every FNR level: HMARL and both baselines (Figs. 10-13 print no values; nothing is judged)
    L += ["## Scenario 1, all four alarm settings (context, no verdicts)", "",
          "DSR (%), mean [95% CI] over 10 seeds x 1,000 episodes. The paper's Figs. 10-13 show these as bars without "
          "printed values, so nothing here is compared (DECISIONS 1).", "",
          "| policy | FNR / FPR | HMARL (ours) | Random baseline | Critical baseline | published (Table 3, FNR 0.05 only) |",
          "|---|---|---|---|---|---|"]
    pub = {r["id"].split(".")[1]: r["published"] for r in read_targets() if r["id"].startswith("T3.")}
    s1 = {}
    for p in H.POLICIES:
        for fnr, fpr in H.FNR_FPR:
            hm = mean_ci(dsr(load("S1", "primary", "HMARL", p, fnr, runs), "eval"))
            bj = load("S1", "primary", "baselines", p, fnr, runs)
            ra, cr = mean_ci(dsr(bj, "Random")), mean_ci(dsr(bj, "Critical"))
            s1[(p, fnr)] = {"HMARL": hm, "Random": ra, "Critical": cr}
            L.append(f"| {p} | {fnr:.2f} / {fpr:.2f} | {fmt(hm)} | {fmt(ra)} | {fmt(cr)} | "
                     f"{pub[p] if fnr == 0.05 else '-'} |")
    L.append("")
    # Scenario 2 and 3 side by side
    L += ["## Scenarios 2 and 3 (context for the secondary targets)", "",
          "| setting | ours: HMARL (gate) | ours: other method | other method |", "|---|---|---|---|"]
    for p, fnr in (("HiE", 0.05), ("HiE", 0.20), ("Ran", 0.05), ("RanE", 0.05), ("Mix", 0.05)):
        ma = mean_ci(dsr(load("S2", "primary", "MARL", p, fnr, runs), "eval"))
        L.append(f"| S2 {p}, FNR {fnr:.2f} | {fmt(s1[(p, fnr)]['HMARL'])} | {fmt(ma)} | MARL (no gate) |")
    for p in ("Ran", "RanE", "Mix"):
        so = load("S3", "primary", "SO", p, 0.05, runs)
        hj = load("S1", "primary", "HMARL", p, 0.05, runs)
        for net, key in (("old", "eval"), ("new", "eval_new")):
            L.append(f"| S3 {p}, {net} network | {fmt(mean_ci(dsr(hj, key)))} | {fmt(mean_ci(dsr(so, key)))} | "
                     f"SO (alerts-only state) |")
    L.append("")
    # Sensitivity readings R1-R5 at FNR 0.05
    L += ["## Sensitivity: the declared alternative readings R1-R5 (reported, not judged; DECISIONS 21-22)", "",
          "Scenario 1, FNR 0.05, HMARL DSR (%), mean [95% CI]; in brackets the Random / Critical baselines under the "
          "same reading. R1 changes only Mix; R5 re-evaluates the primary models with sampled actions.", "",
          "| policy | published | primary | R1 Mix per episode | R2 exploit succeeds w.p. EPSS | R3 crit = containing group only | "
          "R4 honeypot inherits inbound rules | R5 sampled evaluation |", "|---|---|---|---|---|---|---|---|"]
    sens = {}
    for p in H.POLICIES:
        cells = [p, pub[p], fmt(s1[(p, 0.05)]["HMARL"])]
        for rd in ("R1", "R2", "R3", "R4"):
            if rd == "R1" and p != "Mix":
                cells.append("-")
                continue
            hm = mean_ci(dsr(load("S1", rd, "HMARL", p, 0.05, runs), "eval"))
            bj = load("S1", rd, "baselines", p, 0.05, runs)
            ra, cr = mean_ci(dsr(bj, "Random")), mean_ci(dsr(bj, "Critical"))
            sens[(p, rd)] = {"HMARL": hm, "Random": ra, "Critical": cr}
            cells.append(f"{fmt(hm)} ({ra['mean']:.1f} / {cr['mean']:.1f})")
        r5 = mean_ci(dsr(load("S1", "primary", "HMARL", p, 0.05, runs), "eval_R5_sampled"))
        sens[(p, "R5")] = {"HMARL": r5}
        cells.append(fmt(r5))
        L.append("| " + " | ".join(cells) + " |")
    L.append("")
    return L, s1, sens


def reading(rows, s1, sens, runs=RUNS):
    """The interpretation. Every number is taken from the results; the wording was written after seeing them."""
    v = {r["id"]: r for r in rows}
    pub = {p: float(v[f"T3.{p}"]["published"]) for p in H.POLICIES}
    our = {p: s1[(p, 0.05)]["HMARL"]["mean"] for p in H.POLICIES}
    rnd = {p: s1[(p, 0.05)]["Random"]["mean"] for p in H.POLICIES}
    r4 = {p: sens[(p, "R4")]["HMARL"]["mean"] for p in H.POLICIES}
    ran3 = ("Ran", "RanE", "RanC")
    marl = {p: mean_ci(dsr(load("S2", "primary", "MARL", p, 0.05, runs), "eval"))["mean"] for p in ("Ran", "RanE", "Mix")}
    so_new = {p: mean_ci(dsr(load("S3", "primary", "SO", p, 0.05, runs), "eval_new"))["mean"] for p in ("Ran", "RanE")}
    hm_new = {p: mean_ci(dsr(load("S1", "primary", "HMARL", p, 0.05, runs), "eval_new"))["mean"] for p in ("Ran", "RanE")}
    crit = v["S1.HiC.critical"]["ours"]["mean"]
    return [
        "## Reading of the result", "",
        f"1. **One of the six Table 3 averages is replicated: HiC, {our['HiC']:.0f}% in every seed.** Both baselines are "
        f"far below it (Random {rnd['HiC']:.1f}%, Critical {crit:.1f}%), so the agents learned it; it is not a property "
        "of the network alone.",
        f"2. **HiE is {our['HiE'] - pub['HiE']:.1f} points above the paper.** All 60 HiE models (HMARL at the four alarm "
        "settings, MARL at two; 10 seeds each) put both honeypots in Subnet 3 at every evaluation step. Decision 24, written from "
        "Table 2 before any run, gives that placement a trap rate of 2/3 (an EPSS tie between the DB Server and both "
        f"honeypots); ours is {our['HiE']:.2f}%. The published {pub['HiE']:.2f}% is what one honeypot in Subnet 3 "
        "gives. So under our reading the paper's HiE agents fall short of the best placement, or its attacker breaks "
        "the tie another way; the paper does not say (AUTHOR_CONTACT question 1).",
        "3. **Against the three random attackers our agents are far below the paper:** " + ", ".join(
            f"{p} {our[p]:.1f} vs {pub[p]:.2f}" for p in ran3) + f"; Mix {our['Mix']:.1f} vs {pub['Mix']:.2f}. They beat "
        "the Random baseline by only " + ", ".join(f"{our[p] - rnd[p]:.1f}" for p in ran3) + " points.",
        "4. **No declared reading fits all six.** R4 (a honeypot also inherits its group's inbound rules, including "
        "Internet exposure) brings the three random attackers near the paper (" + ", ".join(
            f"{p} {r4[p]:.1f}" for p in ran3) + f"), but moves Mix to {r4['Mix']:.1f} (paper {pub['Mix']:.2f}) and "
        f"leaves HiE at {r4['HiE']:.1f}. The other readings move the averages away from the paper or barely at all. "
        "Following DECISIONS 22 and the Li 2025 lesson, no reading is chosen after seeing results; the verdicts stay on "
        "the primary reading. The question R4 stands for is AUTHOR_CONTACT question 2.",
        "5. **The paper's comparative claims are not seen in the rebuild.** The gate does not help: MARL without the gate "
        "gets " + ", ".join(f"{p} {marl[p]:.1f} vs HMARL {our[p]:.1f}" for p in marl) + " (Scenario 2). On the changed "
        "network the topology-aware state does not beat the alerts-only state: SO " + ", ".join(
            f"{p} {so_new[p]:.1f} vs HMARL {hm_new[p]:.1f}" for p in so_new) + " (Scenario 3). The Critical baseline "
        f"against HiC gets {crit:.1f}%, not \"nearly 100%\".",
        "6. **Identical numbers across alarm settings are expected, not copied.** The baselines and the HiE/HiC models "
        "place honeypots without reading the alerts, their episodes are short, and every method meets the same "
        "evaluation random numbers (DECISIONS 25). The files differ (training times differ); their evaluations agree.",
        "7. **What would settle it:** the authors' code, or their answers to the drafted questions (ties, honeypot "
        "reachability, the gate, greedy or sampled evaluation, the Critical baseline). Until then the paper is "
        "partially replicated, with HiC alone. Any use as a comparator is decided in a comparison protocol "
        "(STANDARD.md requirement 10), with these limits stated.", ""]


def run_facts(runs=RUNS):
    caps, outcomes, train_s, machines = Counter(), Counter(), {}, Counter()
    for p in sorted(runs.glob("*.json")):
        j = json.loads(p.read_text(encoding="utf-8"))
        machines["development PC" if p.stem in DEV_PC_JOBS else "GPU PC 2"] += 1
        for k, v in j.items():
            if isinstance(v, dict) and "outcomes" in v:
                for o, n in v["outcomes"].items():
                    outcomes[o] += n
                if v["outcomes"].get("cap"):
                    caps[(j["scenario"], j["reading"], j["method"], k)] += v["outcomes"]["cap"]
        if "train_seconds" in j:
            train_s.setdefault(j["method"] + (" (dev PC)" if p.stem in DEV_PC_JOBS else ""), []).append(j["train_seconds"])
    return caps, outcomes, train_s, machines


def placements_in_web(jobs, key):
    """Share of deployment steps with 0, 1 or 2 honeypots in Subnet 3 (group index 2, the Web Server)."""
    c = Counter()
    for j in jobs:
        for pair, n in j[key]["placements"].items():
            c[pair.count("2")] += n
    tot = sum(c.values())
    return {k: c[k] / tot for k in (0, 1, 2)}


def env_summary(out=OUT):
    envs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(out.glob("ENVIRONMENT_*.json"))]
    return "; ".join(f"{e['machine']}: Python {e['python']}, torch {e['torch']}, NumPy {e['numpy']}, {e['os']}, "
                     f"{e['logical_cpus']} logical CPUs" for e in envs)


def checklist(n_runs, env_files, asked):
    envs = env_summary()
    rows = [
        ("targets committed before any result", "yes", "`audit.py` ORDER"),
        ("gaps decided before the run", "yes: decisions 1-25 before any run; 26 (machine) after 9 results, "
         "operational only", "`DECISIONS.md`"),
        ("authors asked about every gap", "yes" if asked else "**not yet**: the e-mail is drafted, to be sent by the user",
         "`AUTHOR_CONTACT.md`"),
        ("exact sources and licence", "yes (no code or data released; the paper's PDF SHA-256 recorded)", "`SOURCES.md`"),
        ("variance: two machines identical, or 10+ seeds with CI", "yes: 10 independent training seeds per "
         "configuration, 95% CI (t, 9 df), verdicts from the CI. Jobs ran on two machines (9 on the development "
         "PC, the rest on PC 2) with different Python and torch versions (item 7); no job was run on both, so "
         "cross-machine identity is not shown. The only target mixing the two is T3.HiC (seeds 0-7 and 9 on the "
         "development PC, seed 8 on PC 2): all 10 values are 100", "`out/runs/`"),
        ("every target reported", "yes", "table above, `audit.py`"),
        ("environment recorded", ("partly: `run.py` writes no environment; recorded after the run by `report_hawk.py "
                                  "env` on each machine (so these are the versions at recording time): "
                                  + (envs if envs else "**none yet**")),
         "`out/ENVIRONMENT_*.json`"),
        ("one command from public inputs, outputs hashed", f"yes: `run.py run` rebuilds all {n_runs} jobs from the "
         "paper's text (no external inputs); every output's SHA-256 in `out/HASHES.txt`", "`run.py`, `report_hawk.py`"),
        ("unit tests for each rule", "yes: network (old and new), attacker strategies, the gate, decision 24's "
         "prediction; report rules", "`tests/`"),
        ("comparison only after this report; adaptations declared", "not started", "-"),
    ]
    return (["## Checklist (STANDARD.md, Section 2)", "", "| # | requirement | met? | where |", "|---|---|---|---|"] +
            [f"| {i} | {a} | {b} | {c} |" for i, (a, b, c) in enumerate(rows, 1)] + [""])


def stage_report(runs=RUNS, out=OUT, dest=HERE / "REPORT.md"):
    names = sorted(p.stem for p in runs.glob("*.json"))
    if len(names) != 940:
        raise SystemExit(f"{len(names)} of 940 jobs finished: report waits")
    targets = read_targets()
    rows = judge(targets, runs)
    head = paper_verdict(rows)
    count = Counter(r["verdict"] for r in rows)
    ctx, s1, sens = context_tables(runs)
    caps, outcomes, train_s, machines = run_facts(runs)
    env_files = sorted(p.name for p in out.glob("ENVIRONMENT_*.json"))
    asked = "(not sent yet)" not in (HERE / "AUTHOR_CONTACT.md").read_text(encoding="utf-8")

    L = ["# Hawkeyes (Do Hoang et al., Computer Networks 2026): replication from the paper", "",
         f"**Paper verdict: {head}.**", "",
         f"- Targets: {len(rows)}; " + ", ".join(f"{k} {count.get(k, 0)}" for k in
                                                ("MATCH", "CLOSE", "NO MATCH", "NOT ATTEMPTED")) +
         ". Primary: the six Table 3 averages (FNR 0.05). Secondary: the numbers printed in the text of Scenarios "
         "1-3. Scenario 4 and the timings are NOT ATTEMPTED (DECISIONS 1).",
         "- No code or data was released. The simulation is rebuilt from the text, Fig. 8 and Tables 1-2 under one "
         "primary reading fixed before any run (DECISIONS 3-25); verdicts come from it alone. The five declared "
         "alternative readings are reported below as sensitivity, never used to pick a better fit.",
         "- Every number: 10 independent training seeds, each evaluated on 1,000 episodes; mean and 95% CI "
         "(t, 9 df) over the 10 seed values. Rules exactly as written in `TARGETS.csv`.", "",
         "## Every target", "",
         "| id | table | published | ours: mean [95% CI], 10 seeds | difference (ours - published) | verdict |",
         "|---|---|---|---|---|---|"]
    for r in rows:
        if r["verdict"] == "NOT ATTEMPTED":
            L.append(f"| {r['id']} | {r['table']} | {r['published']} | - | {r['reason']} | NOT ATTEMPTED |")
            continue
        o = r["ours"]
        if "mean" in o:
            try:
                diff = f"{o['mean'] - float(r['published']):+.2f}"
            except ValueError:
                diff = "(bound, see rule)"
            ours = fmt(o)
        else:
            ours = "; ".join(f"{k} {fmt(v)}" for k, v in o.items())
            diff = "(bound, see rule)"
        L.append(f"| {r['id']} | {r['table']} | {r['published']} | {ours} | {diff} | {r['verdict']} |")
    L.append("")
    L += reading(rows, s1, sens, runs)

    # decision 24 check
    hie = load("S1", "primary", "HMARL", "HiE", 0.05, runs)
    hic = load("S1", "primary", "HMARL", "HiC", 0.05, runs)
    w_hie, w_hic = placements_in_web(hie, "eval"), placements_in_web(hic, "eval")
    L += ["## Decision 24 (an analytic prediction written before any run)", "",
          "Decision 24 predicted from Table 2 alone: HiC is trapped at once whenever Honeypot 1 sits in Subnet 3 "
          "(so 100% is reachable), and HiE meets an EPSS tie between the DB Server and the honeypots in Subnet 3 "
          "(about 50% with one honeypot there, 67% with both).", "",
          "| policy | ours: DSR | steps with 0 / 1 / 2 honeypots in Subnet 3 (evaluation, all seeds) | published |",
          "|---|---|---|---|",
          f"| HiE | {fmt(mean_ci(dsr(hie, 'eval')))} | {w_hie[0]:.1%} / {w_hie[1]:.1%} / {w_hie[2]:.1%} | 48.43 |",
          f"| HiC | {fmt(mean_ci(dsr(hic, 'eval')))} | {w_hic[0]:.1%} / {w_hic[1]:.1%} / {w_hic[2]:.1%} | 100 |", "",
          "Placement shares count every deployment step, not only the step that decides the episode.", ""]
    L += ctx

    # run facts
    cap_txt = "; ".join(f"{sc} {rd} {me} `{k}`: {n}" for (sc, rd, me, k), n in sorted(caps.items())) or "none"
    L += ["## Run facts", "",
          f"- Jobs: {len(names)} ({', '.join(f'{k} {v}' for k, v in sorted(machines.items()))}; DECISIONS 23, 26).",
          f"- Evaluation episodes: {sum(outcomes.values()):,}: trapped {outcomes['trap']:,}, critical node lost "
          f"{outcomes['fail']:,}, no reachable target {outcomes['stuck']:,}, 30-step cap {outcomes['cap']:,}.",
          f"- **The 30-step cap was reached {outcomes['cap']} times**, although decision 9 says it \"cannot bind\" "
          f"(true when every exploit succeeds, 11 nodes): {cap_txt}. A capped episode counts as not trapped, so it "
          "lowers only the reading where it occurs.",
          "- Training time per job (s), median: " + "; ".join(
              f"{k} {statistics.median(v):.0f} (n {len(v)})" for k, v in sorted(train_s.items())) + ".", ""]
    L += checklist(len(names), env_files, asked)
    L += ["## Environment", "",
          "- " + ("; ".join(env_files) if env_files else "no environment file yet: run `report_hawk.py env` on each "
                                                         "machine") + " (in `out/`).",
          "- Every output's SHA-256 (LF line endings): `out/HASHES.txt`.", ""]
    dest.write_bytes(("\n".join(L)).encode("utf-8"))

    res = {"paper_verdict": head, "counts": dict(count), "targets": rows,
           "scenario1": {f"{p}|{f}": v for (p, f), v in s1.items()},
           "sensitivity": {f"{p}|{rd}": v for (p, rd), v in sens.items()},
           "cap_episodes": {"|".join(k): n for k, n in caps.items()}, "outcomes": dict(outcomes),
           "machines": dict(machines)}
    write_json(out / "results.json", res)
    write_hashes(out)
    print(f"Paper verdict: {head}.")
    print(", ".join(f"{k} {count.get(k, 0)}" for k in ("MATCH", "CLOSE", "NO MATCH", "NOT ATTEMPTED")))
    for r in rows:
        if r["verdict"] != "NOT ATTEMPTED":
            o = r["ours"]
            print(f"  {r['id']:26s} published {r['published']:>6s}  ours " +
                  (fmt(o) if "mean" in o else "; ".join(f"{k} {fmt(v)}" for k, v in o.items())) + f"  {r['verdict']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["env", "report"])
    a = ap.parse_args()
    stage_env() if a.stage == "env" else stage_report()


if __name__ == "__main__":
    main()
