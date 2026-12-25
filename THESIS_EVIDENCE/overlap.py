"""How much of each test fold is already in its training data, and how far a count-based lookup (no trained parameters) gets.

  python THESIS_EVIDENCE/overlap.py   -> THESIS_EVIDENCE/out/WINDOW_OVERLAP.md, window_overlap.json

Descriptive re-analysis of the CAM-LDS folds; it reads the dataset only (no model, no sealed output). The test
labels used here were already opened with the encoder test (2026-12-17).

A window is the encoder's input: the recorded technique sets of the previous <= 16 commands (left-padded), and its
target is the next command's technique set (camlds_encoder/data.py -> Temarl_Test_v1_L1/command_data.windows).
- context seen: the exact 16-step input also occurs among the fold's training windows;
- pair seen: the exact (input, target) pair occurs among the training windows.

Count-based lookup baseline (an n-gram with back-off; no trained parameters, nothing tuned; one configuration,
defined after the encoder test was opened, so it is a post-hoc descriptive baseline): if the exact context occurs in training, predict every technique present in
at least half of the training targets with that context; otherwise back off to windows whose most recent command has
the same technique set; otherwise predict nothing. Threshold 0.5 is fixed here, not tuned.
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EEMARL v.1"))
from eemarl import cells  # noqa: E402
from eemarl.encoders.registry import data as D  # noqa: E402

OUT = HERE / "out"


def keys(X, M):
    ctx = [(x * m[:, None]).astype(np.uint8).tobytes() for x, m in zip(X, M)]
    last = [x[-1].astype(np.uint8).tobytes() for x in X]          # most recent command (left padding: index -1)
    return ctx, last


def vote(targets):
    t = np.asarray(targets)
    return t.mean(0) >= 0.5


def prf(y, p):
    tp, fp, fn = (y & p).sum(), (~y & p).sum(), (y & ~p).sum()
    micro = 2 * tp / max(2 * tp + fp + fn, 1)
    present = np.where(y.any(0))[0]
    f1 = [2 * (y[:, j] & p[:, j]).sum() / max(2 * (y[:, j] & p[:, j]).sum() + (~y[:, j] & p[:, j]).sum()
                                             + (y[:, j] & ~p[:, j]).sum(), 1) for j in present]
    return dict(micro_f1=float(micro), macro_f1=float(np.mean(f1)) if f1 else float("nan"),
                exact_set=float(np.mean(np.all(y == p, 1))))


def main():
    OUT.mkdir(exist_ok=True)
    per_fold, pooled = [], collections.defaultdict(lambda: dict(y=[], p=[], seen=[], pair=[], scen=[]))
    for f in cells.folds():
        Xtr, Mtr, Ytr, _, _ = D.windows(f["_steps"], f["train_runs"], D.W)
        Xte, Mte, Yte, own, _ = D.windows(f["_steps"], f["test_runs"], D.W)
        Ytr, Yte = Ytr > 0.5, Yte > 0.5
        ctr, ltr = keys(Xtr, Mtr)
        cte, lte = keys(Xte, Mte)
        by_ctx, by_last = collections.defaultdict(list), collections.defaultdict(list)
        for c, l, y in zip(ctr, ltr, Ytr):
            by_ctx[c].append(y)
            by_last[l].append(y)
        pairs = {c + y.astype(np.uint8).tobytes() for c, y in zip(ctr, Ytr)}
        P = np.zeros_like(Yte)
        seen = np.array([c in by_ctx for c in cte])
        pair = np.array([c + y.astype(np.uint8).tobytes() in pairs for c, y in zip(cte, Yte)])
        for i, (c, l) in enumerate(zip(cte, lte)):
            if c in by_ctx:
                P[i] = vote(by_ctx[c])
            elif l in by_last:
                P[i] = vote(by_last[l])
        same = sum(r.split("_")[0] == f["test_runs"][0].split("_")[0] for r in f["train_runs"])
        per_fold.append(dict(fold=f["fold"], family=f["family"], train_runs=len(f["train_runs"]),
                             same_scenario_train_runs=same, test_windows=len(Yte),
                             context_seen=float(seen.mean()), pair_seen=float(pair.mean()), **prf(Yte, P)))
        g = pooled[f["family"]]
        g["y"].append(Yte); g["p"].append(P); g["seen"].append(seen); g["pair"].append(pair)
        g["scen"] += ["S" + o.split("_")[0] if not o.startswith("S") else o for o in own]
    fam = {}
    for name, g in pooled.items():
        y, p, seen, pair = (np.concatenate(g[k]) for k in ("y", "p", "seen", "pair"))
        scen = np.array(g["scen"])
        fam[name] = dict(test_windows=int(len(y)), context_seen=float(seen.mean()), pair_seen=float(pair.mean()),
                         lookup=prf(y, p),
                         lookup_seen_context=prf(y[seen], p[seen]) if seen.any() else None,
                         lookup_unseen_context=prf(y[~seen], p[~seen]) if (~seen).any() else None,
                         by_scenario={s: dict(windows=int((scen == s).sum()), context_seen=float(seen[scen == s].mean()),
                                              pair_seen=float(pair[scen == s].mean()))
                                      for s in sorted(set(scen))})
    res = dict(per_fold=per_fold, family=fam)
    (OUT / "window_overlap.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    L = ["# Train/test window overlap and a count-based lookup baseline (CAM-LDS folds; descriptive, post hoc)\n",
         "Reads the dataset only. Input = recorded technique sets of the previous <= 16 commands; target = next "
         "command's technique set. Test labels were already opened with the encoder test (2026-12-17).\n",
         "**Fold design.** Each variant fold trains only on the other variants of the *same* scenario "
         f"(S1: {sorted({r['train_runs'] for r in per_fold if r['fold'].startswith('1_')})} runs, "
         f"S3: {sorted({r['train_runs'] for r in per_fold if r['fold'].startswith('3_')})}, "
         f"S6: {sorted({r['train_runs'] for r in per_fold if r['fold'].startswith('6_')})}). "
         "S4, S5 and S7 are never a test run in any of these 32 folds.\n",
         "| family | test windows | context seen in training | (context, target) seen | lookup micro-F1 | lookup macro-F1 | lookup exact-set |",
         "|---|---|---|---|---|---|---|"]
    for name in ("variant_held_out", "scenario_held_out"):
        r = fam[name]
        L.append(f"| {name} | {r['test_windows']} | {r['context_seen']:.3f} | {r['pair_seen']:.3f} | "
                 f"{r['lookup']['micro_f1']:.3f} | {r['lookup']['macro_f1']:.3f} | {r['lookup']['exact_set']:.3f} |")
    v = fam["variant_held_out"]
    L += ["", "Variant folds, lookup split by whether the context was seen:", "",
          "| subset | windows | lookup micro-F1 | lookup exact-set |", "|---|---|---|---|",
          f"| context seen in training | {round(v['context_seen'] * v['test_windows'])} | {v['lookup_seen_context']['micro_f1']:.3f} | {v['lookup_seen_context']['exact_set']:.3f} |",
          f"| context not seen | {v['test_windows'] - round(v['context_seen'] * v['test_windows'])} | {v['lookup_unseen_context']['micro_f1']:.3f} | {v['lookup_unseen_context']['exact_set']:.3f} |",
          "", "By scenario (test windows):", "", "| family | scenario | windows | context seen | pair seen |", "|---|---|---|---|---|"]
    for name in ("variant_held_out", "scenario_held_out"):
        for s, r in fam[name]["by_scenario"].items():
            L.append(f"| {name} | {s} | {r['windows']} | {r['context_seen']:.3f} | {r['pair_seen']:.3f} |")
    L += ["", "**Reading.** Table 1T micro-F1: variant folds Transformer 0.876, LSTM 0.889, GRU 0.888; scenario-held-out "
          "0.145, 0.150, 0.138. The count-based lookup reaches "
          f"{fam['variant_held_out']['lookup']['micro_f1']:.3f} on variant folds, because the sibling variants share most of "
          "their command sequence, and "
          f"{fam['scenario_held_out']['lookup']['micro_f1']:.3f} on scenario-held-out folds, higher than all three encoders. "
          "Report variant-fold scores as within-scenario prediction for a new variant, not as generalisation to new "
          "attacks, and report the lookup beside the encoders. The baseline was defined after the encoder test was opened "
          "(one configuration, nothing tuned): it is descriptive, not a preregistered comparison.",
          "",
          "The opened Kuwano/Yu comparison (EEMARL Comparison/results/KUWANO/OPENED/REPORT.md, a840bee5f) already had a "
          "context baseline frozen before opening: repeat_previous predicts the previous command's technique set. It scores "
          "micro-F1 0.393 on scenario-held-out folds against 0.107-0.116 for the encoders, and 0.370 against 0.861-0.866 on "
          "variant folds (mean over folds, with each encoder's validation-selected threshold). On a held-out scenario, "
          "repeating the last technique set beats every encoder. Cite repeat_previous first, because it was frozen before the "
          "test was opened; this lookup adds the variant-fold overlap view."]
    (OUT / "WINDOW_OVERLAP.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", OUT / "WINDOW_OVERLAP.md")


if __name__ == "__main__":
    main()
