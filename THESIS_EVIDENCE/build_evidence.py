"""Thesis evidence builder (read-only over committed results; writes only into THESIS_EVIDENCE/out/).

  python build_evidence.py

Produces, for the EEMARL CAM-LDS study (EEMARL v.1, runtime 2.0-response, test opened 2026-12-17):
  FOLD_MANIFEST.md / fold_manifest.csv  32 folds, family, train/val/test attack-run IDs, scenario; leakage check
  DATASET.md                            runs, scenarios, commands, labels, P1-eligible runs
  LEARNING_CURVES.md / learning_curves.png   validation E1 / P1 against environment steps (evaluation mode),
                                        mean over cells and SD over the 10 training seeds, variant folds
  COMPUTE.md                            hardware/software stack, wall-clock per cell and per study, parameters,
                                        training budget, checkpoint-selection outcome
Nothing here re-opens a sealed file: it reads result.json records (validation curves, timings, architecture)
and the frozen fold definitions only.
"""
import csv
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
V1 = REPO / "EEMARL v.1"
RES = V1 / "results_standalone"
OUT = HERE / "out"
sys.path.insert(0, str(V1))

from eemarl import cells  # noqa: E402  (runs spec_d1.require(): frozen D1.0 files unchanged)

ARMS = ("allpos_MAPPO", "allpos_IPPO", "lstm_MAPPO", "lstm_IPPO", "gru_MAPPO", "gru_IPPO",
        "NoHistory_MAPPO", "NoHistory_IPPO", "allpos_concat_MAPPO")


def fold_manifest():
    P = cells.P
    rows, leaks = [], []
    all_runs, scen = set(), {}
    for f in cells.folds():
        split = {s: [r["id"] for r in P.runs(f, s)] for s in ("train", "val", "test")}
        for s in split:
            for r in P.runs(f, s):
                scen[r["id"]] = r["scenario"]
                all_runs.add(r["id"])
        a, b, c = map(set, (split["train"], split["val"], split["test"]))
        if a & b or a & c or b & c:
            leaks.append(f["fold"])
        rows.append(dict(fold=f["fold"], family=f["family"], n_train=len(a), n_val=len(b), n_test=len(c),
                         test_runs=";".join(split["test"]), val_runs=";".join(split["val"]),
                         train_runs=";".join(split["train"]),
                         test_scenarios=";".join(sorted({scen[r] for r in split["test"]})),
                         train_has_test_scenario=any(scen[r] in {scen[t] for t in split["test"]} for r in split["train"])))
    with open(OUT / "fold_manifest.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    fam = Counter(r["family"] for r in rows)
    L = ["# CAM-LDS fold manifest (frozen D1.0 order; used unchanged by EEMARL v.1)\n",
         f"{len(rows)} folds: {fam['variant_held_out']} variant-held-out, {fam['scenario_held_out']} scenario-held-out. "
         f"{len(all_runs)} attack runs, {len(set(scen.values()))} scenarios. Unit of split = the recorded attack run.\n",
         f"Leakage check (no run in two of train/val/test within a fold): **{'PASS' if not leaks else 'FAIL ' + str(leaks)}**. "
         "Scenario-held-out folds: the test scenario never appears in training "
         f"(**{'PASS' if all(not r['train_has_test_scenario'] for r in rows if r['family'] == 'scenario_held_out') else 'FAIL'}**). "
         "Variant folds train **only** on the other variants of the test scenario (S1: 16 runs, S3: 4, S6: 3): a "
         "within-scenario test of a new variant. About half of their test windows repeat a training window exactly "
         "(see WINDOW_OVERLAP.md, `overlap.py`).\n",
         "Tested scenarios: variant folds S1, S3, S6; scenario folds S2, S3, S6. "
         f"Never a test run in these 32 folds: {', '.join(sorted(set(scen.values()) - {scen[t] for r in rows for t in r['test_runs'].split(';')}))}. "
         "(The three-attack world uses its own folds MF1-MF5: S7 is in its held-out runs; S4 and S5 appear only in its "
         "descriptive unseen check, tuning_study/results/unseen, 57752dd13.)\n",
         "| fold | family | test run(s) | test scenario | val run(s) | n train |", "|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['fold']} | {r['family']} | {r['test_runs']} | {r['test_scenarios']} | {r['val_runs']} | {r['n_train']} |")
    L.append("\nFull train-run lists: `fold_manifest.csv`.")
    (OUT / "FOLD_MANIFEST.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return rows, scen, leaks


def dataset(scen):
    P = cells.P
    f = cells.folds()[0]
    steps = f["_steps"]
    by_run = defaultdict(list)
    for s in steps:
        by_run[s["run"]].append(s)
    labels = {t for s in steps for t in s["techniques_parent"]}
    goal = {}
    cfg = cells.config()[0]
    for fo in cells.folds():
        for sp in ("train", "val", "test"):
            specs = cells.R.specs(P.runs(fo, sp), 0, 1, cfg)
            for spec in specs:
                goal[spec.run_id] = bool(spec.p1)
    elig = sum(goal.values())
    excluded = sorted(r for r, v in goal.items() if not v)
    import d1_data                                   # frozen D1.0 scenario table (entry, target, goal tactic, in P1)
    why = {r: (f"{scen[r]}: goal on the undefended {d1_data.SCENARIOS[scen[r]][1]}"
               if not d1_data.SCENARIOS[scen[r]][3] else f"{scen[r]}: no goal command") for r in excluded}
    per_scen = Counter(scen.values())
    L = ["# CAM-LDS as used by EEMARL\n",
         f"- attack runs: {len(by_run)}; scenarios: {len(per_scen)} ({', '.join(f'{k}: {v}' for k, v in sorted(per_scen.items()))})",
         f"- recorded commands: {len(steps)}; ATT&CK parent techniques (label space present in data): {len(labels)}",
         f"- P1-eligible runs (scenario defendable and at least one goal command; D1.0 rule, env_cmd.make_spec): {elig} of {len(goal)}; excluded: "
         + "; ".join(f"run {r} ({why[r]})" for r in excluded),
         "- goal reached = one goal command executes unengaged in the scenario's target zone (goal_steps = 1); P1 = the "
         "eligible episode never reaches it",
         "- honeypots: four fixed interfaces (DMZ, LAN, User, Admin); Internet and firewall undefended; honeypots never move",
         "- six response classes: ordinary (null), low network resource, high environment, high persona, credential lure, file lure",
         "- K = 2 simultaneous high-interaction responses (arbitration from agent t mod 4); see ENVIRONMENT_SPEC.md",
         "- attacker behaviour is replayed from the recordings; engagement, exposure and cost are simulated with fixed "
         "probabilities (D1.0 payoff/efficacy); this is not a deployed-honeypot measurement"]
    (OUT / "DATASET.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def records():
    for arm in ARMS:
        for p in sorted((RES / "cells" / arm).glob("*/s*/result.json")):
            yield arm, json.loads(p.read_text(encoding="utf-8"))


def curves_and_compute(fam_of):
    curve = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))     # arm -> point -> seed -> [vals]
    steps_at = {}
    comp = defaultdict(lambda: dict(train=[], params=None, best_final=0, n=0, steps=set(), updates=set()))
    sw = None
    for arm, d in records():
        c = comp[arm]
        c["n"] += 1
        c["train"].append(d["train_seconds"])
        a = d["architecture"]
        c["params"] = (a.get("encoder_parameters"), a.get("actor_parameters"), a.get("critic_parameters"))
        c["steps"].add(d["env_steps_achieved"])
        c["updates"].add(d["n_updates"])
        c["best_final"] += int(d["best_update"] == d["n_updates"])
        sw = sw or (d["software"], d["device"])
        if fam_of[d["fold"]] != "variant_held_out":
            continue
        for k, pt in enumerate(d["curve"]):
            steps_at[k] = pt["env_steps"]
            curve[arm][k][d["seed"]].append((pt["val_E1"], pt["val_P1"]))
    # learning curves: mean over cells; SD over seeds of the per-seed fold mean
    L = ["# Learning curves (validation, evaluation mode, exploration off; variant-held-out folds)\n",
         "Validation episodes: 20 per evaluation point per cell. Mean over the 29 folds x 10 seeds; ± = SD over the 10 "
         "training seeds of the per-seed fold mean. These are VALIDATION curves (the selection data), not test.\n"]
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    for metric_i, name in ((0, "E1"), (1, "P1")):
        L.append(f"\n## validation {name}\n")
        L.append("| arm | " + " | ".join(f"{steps_at[k] / 1e6:.2f}M" for k in sorted(steps_at)) + " |")
        L.append("|---|" + "---|" * len(steps_at))
        for arm in ARMS:
            if arm not in curve:
                continue
            means, sds = [], []
            for k in sorted(steps_at):
                per_seed = [st.mean(v[metric_i] for v in vals) for vals in curve[arm][k].values()]
                means.append(st.mean(per_seed))
                sds.append(st.stdev(per_seed) if len(per_seed) > 1 else 0.0)
            L.append(f"| {arm} | " + " | ".join(f"{m:.3f} ± {s:.3f}" for m, s in zip(means, sds)) + " |")
            if arm != "allpos_concat_MAPPO":
                xs = [steps_at[k] / 1e6 for k in sorted(steps_at)]
                ax[metric_i].plot(xs, means, label=arm, linestyle="-" if "MAPPO" in arm else "--")
                ax[metric_i].fill_between(xs, [m - s for m, s in zip(means, sds)], [m + s for m, s in zip(means, sds)], alpha=0.12)
        ax[metric_i].set_xlabel("environment steps (millions)")
        ax[metric_i].set_ylabel(f"validation {name} (↑)")
        ax[metric_i].set_title(f"validation {name}, variant folds, ±1 SD over seeds")
    ax[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(OUT / "learning_curves.png", dpi=150)
    (OUT / "LEARNING_CURVES.md").write_text("\n".join(L) + "\n\n![learning curves](learning_curves.png)\n", encoding="utf-8")
    stack = json.loads((RES / "RUN_STACK.json").read_text(encoding="utf-8"))["stack"]
    C = ["# Compute and efficiency (EEMARL v.1 CAM-LDS study, PC 1)\n",
         f"Stack (RUN_STACK.json): {stack['gpu']}, CUDA {stack['cuda']}, cuDNN {stack['cudnn']}, torch {stack['torch']}, "
         f"numpy {stack['numpy']}, Python {stack['python']}, {stack['platform']}, {stack['processor']}; "
         f"deterministic algorithms: {stack['deterministic_algorithms']}. Per-cell record: {json.dumps(sw[0])}, device {sw[1]}.\n",
         "Response cost in the result tables is the simulator's abstract defence-resource score, not compute cost or money.\n",
         "| arm | cells | env steps per cell | PPO updates | train s per cell (median [IQR]) | summed cell training time (h) | encoder params | actor params | critic params | best checkpoint = final update |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        c = comp[arm]
        if not c["n"]:
            continue
        t = sorted(c["train"])
        q = lambda p: t[min(len(t) - 1, int(p * len(t)))]
        e, a_, cr = c["params"]
        C.append(f"| {arm} | {c['n']} | {sorted(c['steps'])} | {sorted(c['updates'])} | {st.median(t):.0f} [{q(0.25):.0f}, {q(0.75):.0f}] | "
                 f"{sum(t) / 3600:.1f} | {e if e is not None else '—'} | {a_} | {cr} | {c['best_final']}/{c['n']} |")
    total = sum(sum(c["train"]) for c in comp.values()) / 3600
    frz = json.loads((V1 / "FREEZE_RESPONSE.json").read_text(encoding="utf-8"))
    opened = json.loads((RES / "OPENED" / "OPENED.json").read_text(encoding="utf-8"))["opened"]
    C.append(f"\n**Summed cell time is not GPU occupancy.** The {sum(c['n'] for c in comp.values())} RL cells sum to "
             f"{total:.0f} h, but the whole study (first stage {json.loads((RES / 'RUN_STACK.json').read_text(encoding='utf-8'))['written']}, "
             f"freeze {frz['written']}, test opened {opened}) took at most about 5.4 days on one PC, so cells ran "
             "concurrently and per-cell seconds include GPU sharing. No run recorded the worker count.")
    C.append("\nNot recorded: encoder training time (encoder_record.json stores updates and the stopping rule, no "
             "seconds), per-decision inference latency, batch throughput, peak GPU memory, host RAM.")
    C.append(f"\nCheckpoint rule (PROTOCOL.md; freeze approved {frz['approved_on']}, FREEZE_RESPONSE.json; an earlier "
             "2026-12-07 freeze was withdrawn on 2026-12-08 before any test output): highest validation E1, then "
             "eligible validation P1, then earliest checkpoint.")
    (OUT / "COMPUTE.md").write_text("\n".join(C) + "\n", encoding="utf-8")


def main():
    OUT.mkdir(exist_ok=True)
    rows, scen, leaks = fold_manifest()
    dataset(scen)
    curves_and_compute({r["fold"]: r["family"] for r in rows})
    print("wrote", sorted(p.name for p in OUT.iterdir()), "| leakage", "PASS" if not leaks else leaks)


if __name__ == "__main__":
    main()
