# -*- coding: utf-8 -*-
"""EEMARL v3, Stage 2 gate (PLAN.md section 5.2) from the files of the Stage 2 runs. Development data only.

Reads results/encoder/<dataset>/ENCODER.json (v3_encoder.py) and results/stage2/<world>/HEADROOM.json + jobs/ (v3_headroom.py
--stage 2). Writes results/stage2/STAGE2.md and STAGE2.json. It runs no simulation.

Also a regression check: every rule that ran in Stage 1 and again in Stage 2 must give identical summaries on every
job (same fold, seed and bundles).

  python v3_stage2.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
WORLDS = {"camlds": "camlds_camlds", "cl_privesc": "casinolimit_privesc", "cl_none": "casinolimit_none"}
GATE_WORLDS = ("camlds", "cl_privesc")              # the gate's datasets (CasinoLimit: goal privesc)
G1_MIN = 1.0
G4_MAX = 0.15
METRICS = ("E1", "P1", "depth", "cost_per_engaged")


def _load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def jobs_of(folder):
    return {(j["fold"], j["seed"]): j for j in (_load(p) for p in sorted((folder / "jobs").glob("*.json")))}


def per_rule(jobs):
    """{rule: {fold: {seed: summary}}}"""
    out = {}
    for (f, s), j in jobs.items():
        for n, r in j["rules"].items():
            out.setdefault(n, {}).setdefault(f, {})[s] = r["summary"]
    return out


def regression(world):
    """Rules in both the Stage 1 and the Stage 2 run: identical summaries on every common job."""
    a, b = jobs_of(RESULTS / "headroom" / WORLDS[world]), jobs_of(RESULTS / "stage2" / WORLDS[world])
    same = diff = 0
    bad = []
    for k in sorted(set(a) & set(b)):
        if a[k]["bundle_keys_sha256"] != b[k]["bundle_keys_sha256"]:
            raise SystemExit(f"{world} {k}: different bundles")
        for n in sorted(set(a[k]["rules"]) & set(b[k]["rules"])):
            if a[k]["rules"][n]["summary"] == b[k]["rules"][n]["summary"]:
                same += 1
            else:
                diff += 1
                bad.append((k, n))
    return {"identical": same, "different": diff, "examples": bad[:5]}


def main():
    sys.path.insert(0, str(HERE))
    import v3_headroom as HR                          # analysis functions only (no world is loaded)
    out = {"written": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "script_sha256": hashlib.sha256((HERE / "v3_stage2.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest()}
    enc = {d: _load(RESULTS / "encoder" / d / "ENCODER.json") for d in ("camlds", "casinolimit")}
    runs, per, lv = {}, {}, {}
    for w, folder in WORLDS.items():
        p = RESULTS / "stage2" / folder / "HEADROOM.json"
        if not p.exists():
            continue
        runs[w] = _load(p)
        per[w] = per_rule(jobs_of(RESULTS / "stage2" / folder))
        lv[w] = runs[w]["analysis"]["levels"]
    ct = lambda w, a, b, m: HR.contrast(per[w][a], per[w][b], m)

    # G1
    g1 = {}
    for w in GATE_WORLDS:
        if w in per:
            c = ct(w, "joint:predicted", "joint:lookup", "E1")
            g1[w] = {"contrast": c, "pass": c["mean"] >= G1_MIN,
                     "independent": ct(w, "independent:predicted", "independent:lookup", "E1")}
    # G2 (CasinoLimit privesc): best predicted rule against the best deployable rule without the encoder
    g2 = None
    if "cl_privesc" in per:
        names = runs["cl_privesc"]["rules"]
        dep = lambda n: n == "null" or n.startswith("fixed_") or (":" in n and not n.split(":", 1)[1].startswith("tech"))
        L = lv["cl_privesc"]
        key = lambda n: (L[n]["E1"], L[n].get("P1") or 0.0, -(L[n]["cost_per_engaged"] or 9e9))
        pred = max((n for n in names if "predicted" in n), key=key)
        other = max((n for n in names if dep(n) and "predicted" not in n), key=key)
        c = ct("cl_privesc", pred, other, "E1")
        g2 = {"best_predicted": pred, "best_other_deployable": other, "contrast": c, "pass": c["mean"] >= 0.0,
              "all_metrics": {m: ct("cl_privesc", pred, other, m) for m in METRICS}}
    # G3, G4 from the encoder records
    g3 = {}
    for lo in enc["camlds"].get("loso", []):
        p = lo["pooled"]
        g3[lo["fold"]] = {"encoder": p["encoder"]["best_response_accuracy"],
                          "repeat_previous": p["repeat_previous"]["best_response_accuracy"],
                          "lookup": p["lookup"]["best_response_accuracy"], "n": p["encoder"]["n"],
                          "pass": p["encoder"]["best_response_accuracy"] > p["repeat_previous"]["best_response_accuracy"]}
    g4 = {f"{d} {r['fold']}": {"ece": r["encoder"]["ece_candidates"], "pass": r["encoder"]["ece_candidates"] <= G4_MAX}
          for d, e in enc.items() for r in e["folds"]}
    out["gate"] = {"G1": g1, "G2": g2, "G3": g3, "G4": g4,
                   "pass": {"G1": bool(g1) and all(v["pass"] for v in g1.values()) and len(g1) == len(GATE_WORLDS),
                            "G2": bool(g2 and g2["pass"]), "G3": bool(g3) and all(v["pass"] for v in g3.values()),
                            "G4": all(v["pass"] for v in g4.values())}}
    # reported contrasts
    pairs = [("joint:predicted", "joint:lookup2"), ("independent:predicted", "independent:lookup2"),
             ("joint:lookup2", "joint:lookup"), ("joint:tech", "joint:predicted"),
             ("joint:predicted_sum+low", "joint:lookup_sum+low"), ("joint:predicted_burn+low", "joint:lookup_burn+low"),
             ("joint:predicted_sum+low", "joint:lookup2_sum+low"), ("joint:predicted+low", "joint:lookup+low")]
    out["contrasts"] = {w: {f"{a} - {b}": {m: ct(w, a, b, m) for m in METRICS if lv[w][a].get(m) is not None}
                            for a, b in pairs if a in per[w] and b in per[w]} for w in per}
    out["regression"] = {w: regression(w) for w in per if (RESULTS / "headroom" / WORLDS[w] / "jobs").exists()}
    out["levels"] = {w: {n: {m: lv[w][n].get(m) for m in METRICS} for n in runs[w]["rules"]} for w in per}
    out["learners"] = {w: {k: {m: lv[w][k].get(m) for m in METRICS} for k in runs[w]["analysis"]["learners"]} for w in per}
    out["best"] = {w: {"best_fixed": runs[w]["analysis"]["best_fixed"], "best_deployable": runs[w]["analysis"]["best_deployable"]}
                   for w in per}
    out["encoders"] = {w: runs[w].get("encoders") for w in per}
    (RESULTS / "stage2").mkdir(parents=True, exist_ok=True)
    (RESULTS / "stage2" / "STAGE2.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    write_md(out, RESULTS / "stage2" / "STAGE2.md")
    print("wrote", RESULTS / "stage2" / "STAGE2.md")


def _ci(c, d=2):
    if c is None:
        return "-"
    band = f" [{c['low']:.{d}f}, {c['high']:.{d}f}]" if c.get("low") is not None else ""
    return f"{c['mean']:+.{d}f}{band}"


def _f(x, d=3):
    return "-" if x is None else f"{x:.{d}f}"


def write_md(o, path):
    G, P = o["gate"], o["gate"]["pass"]
    word = lambda b: "**PASS**" if b else "**FAIL**"
    L = ["# EEMARL v3 Stage 2 gate (development data)", "",
         "Development data only: the select runs of MF1, MF4 (CAM-LDS) and CL1, CL4 (CasinoLimit), on the Stage 1 score "
         "bundles (seeds 10–19 × 240 bundles), paired by seed. Encoder v3 is trained on each fold's training runs only. "
         "No evaluation run was read. Gate: PLAN.md section 5.2.", "",
         "| Part | Test | Result | Verdict |", "|---|---|---|---|"]
    for w, v in G["G1"].items():
        L.append(f"| G1 | {w}: joint:predicted − joint:lookup ≥ +{G1_MIN:g} E1 | {_ci(v['contrast'])} "
                 f"(independent: {_ci(v['independent'])}) | {word(v['pass'])} |")
    if G["G2"]:
        g = G["G2"]
        L.append(f"| G2 | cl_privesc: best predicted rule ({g['best_predicted']}) ≥ best other deployable rule "
                 f"({g['best_other_deployable']}) on E1 | {_ci(g['contrast'])} | {word(g['pass'])} |")
    for f, v in G["G3"].items():
        L.append(f"| G3 | camlds {f}: held-out-scenario best-response accuracy, encoder > repeat_previous | "
                 f"{v['encoder']:.3f} vs {v['repeat_previous']:.3f} (lookup {v['lookup']:.3f}; {v['n']} commands) | {word(v['pass'])} |")
    L.append("| G4 | ECE on candidates ≤ 0.15 | " + ", ".join(f"{k} {v['ece']:.3f}" for k, v in G["G4"].items())
             + f" | {word(P['G4'])} |")
    L += ["", "Overall: " + ", ".join(f"{k} {'PASS' if v else 'FAIL'}" for k, v in P.items()) + ".", ""]
    if G["G2"]:
        L += ["G2 on every endpoint (best predicted rule − best other deployable rule, CasinoLimit privesc): " +
              "; ".join(f"{m} {_ci(c, 3)}" for m, c in G["G2"]["all_metrics"].items() if c) + ".", ""]
    L += ["## Levels (mean of the development-fold levels)", ""]
    for w, rows in o["levels"].items():
        L += [f"### {w}", "", "| Rule | E1 | P1 | depth | cost/engaged |", "|---|---|---|---|---|"]
        keep = [n for n in rows if not n.startswith(("null", "fixed_")) or n == o["best"][w]["best_fixed"]]
        for n in keep:
            r = rows[n]
            L.append(f"| {n} | {_f(r['E1'], 2)} | {_f(r['P1'])} | {_f(r['depth'], 2)} | {_f(r['cost_per_engaged'])} |")
        for k, r in o["learners"][w].items():
            L.append(f"| learner {k} | {_f(r['E1'], 2)} | {_f(r['P1'])} | {_f(r['depth'], 2)} | {_f(r['cost_per_engaged'])} |")
        L += ["", f"best_fixed {o['best'][w]['best_fixed']}; best deployable {o['best'][w]['best_deployable']}.", ""]
    L += ["## Contrasts (paired, mean of fold means, 95% interval)", ""]
    for w, cs in o["contrasts"].items():
        L += [f"### {w}", "", "| Contrast | E1 | P1 | depth | cost/engaged |", "|---|---|---|---|---|"]
        for k, v in cs.items():
            L.append(f"| {k} | " + " | ".join(_ci(v.get(m), 3 if m != "E1" else 2) for m in METRICS) + " |")
        L.append("")
    L += ["## Regression against Stage 1", ""]
    for w, r in o["regression"].items():
        L.append(f"- {w}: {r['identical']} identical rule summaries, {r['different']} different" +
                 (f" (first: {r['examples']})" if r["different"] else ""))
    L += ["", "Encoder weights: " + "; ".join(f"{w}: " + ", ".join(f"{f} `{h[:12]}`" for f, h in (e or {}).items())
                                              for w, e in o["encoders"].items()),
          "", f"- script `{o['script_sha256'][:16]}`; written {o['written']}", ""]
    Path(path).write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
