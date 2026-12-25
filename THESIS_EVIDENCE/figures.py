"""Two thesis figures from committed, already-opened results (read-only; descriptive):

  python THESIS_EVIDENCE/figures.py   -> THESIS_EVIDENCE/out/gate_by_zone.png, perf_vs_cost.png, FIGURES.md

1. History weight 1 - g per honeypot zone (bars from zero), every gated arm, NoHistory (h = 0) as grey reference, from
   EEMARL v.1 TEST Table 7 (RESULTS.json "gate"). Descriptive only: a gate value is not proof of causal importance.
2. Engagement (E1) vs cost per engaged command for the learned arms and the fixed/random references, one setting
   (tuning-study confirmation, primary setting, all five folds, seeds 10-19), one cost definition.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "out"
ZONES = ("DMZ", "LAN", "User", "Admin")


def gate_figure():
    g = json.loads((ROOT / "EEMARL v.1/results_standalone/OPENED/RESULTS.json").read_text(encoding="utf-8"))["gate"]
    arms = [a for a in g if g[a]["known"].get("available")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    rows = []
    for ax, split, title in ((axes[0], "known", "variant folds (known scenarios)"),
                             (axes[1], "unseen", "scenario-held-out folds")):
        w = 0.8 / len(arms)
        for i, a in enumerate(arms):
            d = g[a][split]
            if not d.get("available"):
                continue
            ys = [1.0 - d["per_zone_mean_g"][z] for z in ZONES]          # history weight, bars from zero
            ref = a.startswith("NoHistory")                              # h replaced by zeros (fusion/gmu.py)
            ax.bar([k + i * w for k in range(4)], ys, w, label=a + (" (h = 0 reference)" if ref else ""),
                   color="0.75" if ref else None, hatch="//" if ref else None, edgecolor="0.5" if ref else None)
            rows.append((split, a, d["mean_g"], d["history_weight_mean"], d["saturated_above_0.95"], d["steps"]))
        ax.set_xticks([k + 0.4 - w / 2 for k in range(4)], ZONES)
        ax.set_ylim(0.0, 0.25)
        ax.set_title(title, fontsize=10)
    axes[0].set_ylabel("mean history weight 1 − g (0 = history ignored)")
    fig.legend(*axes[0].get_legend_handles_labels(), fontsize=7, loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle("History weight per honeypot zone, EEMARL TEST (Table 7). Descriptive, not causal.", fontsize=10)
    fig.tight_layout(rect=(0, 0.14, 1, 1))
    fig.savefig(OUT / "gate_by_zone.png", dpi=150)
    plt.close(fig)
    return rows


def cost_figure():
    d = json.loads((ROOT / "EEMARL v2 pilot (exploratory)/tuning_study/results/confirmation/CONFIRMATION.json")
                   .read_text(encoding="utf-8"))["descriptive"]["primary"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    pts = []
    for kind, block, marker in (("learned", d["arms"], "o"), ("reference", d["references"], "s")):
        for name, m in block.items():
            if kind == "learned":                                   # learned arms sit close together: legend
                ax.scatter(m["cost_per_engaged"], m["E1"], marker=marker, s=45, label=name)
            else:
                ax.scatter(m["cost_per_engaged"], m["E1"], marker=marker, s=40, color="0.45")
                ax.annotate(name.replace("fixed_decoy_", "fixed "), (m["cost_per_engaged"], m["E1"]), fontsize=7,
                            xytext=(4, 2), textcoords="offset points")
            pts.append((kind, name, m["E1"], m["cost_per_engaged"], m["P1"]))
    ax.set_xlim(right=max(p[3] for p in pts) + 0.45)
    ax.legend(title="learned (circles)", fontsize=7, title_fontsize=7, loc="upper right")
    ax.set_xlabel("cost per engaged command (simulator resource score, lower is better)")
    ax.set_ylabel("E1, engaged commands per stream (higher is better)")
    ax.set_title("E1 vs cost: tuning-study confirmation, primary setting, 5 folds, seeds 10-19\n"
                 "(second look at opened attacks; grey squares = fixed / random references)", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "perf_vs_cost.png", dpi=150)
    plt.close(fig)
    return pts


def main():
    OUT.mkdir(exist_ok=True)
    gr, pts = gate_figure(), cost_figure()
    L = ["# Figures (descriptive)\n", "## gate_by_zone.png: history weight 1 - g per zone, EEMARL TEST Table 7 (commit a840bee5f)\n",
         "g weights the current state, 1 - g weights history. Descriptive: a gate value does not prove that history "
         "caused a decision (the causal tests are Table 6c history_zero / history_shuffled). g is a 64-unit vector: mean g and the "
         "quantiles use each step's unit-average, the saturation share counts units (metrics/compute.py), so a 0.48 unit "
         "share above 0.95 is consistent with p75 = 0.875. NoHistory arms keep the same gate with h replaced by zeros (fusion/gmu.py), so their 1 - g (about 0.08) is the weight given to an all-zero input. On scenario-held-out folds the history arms give history about that same weight (descriptive).\n",
         "| split | arm | mean g | mean history weight | share of the 64 gate units > 0.95 | steps |", "|---|---|---|---|---|---|"]
    L += [f"| {s} | {a} | {m:.3f} | {h:.3f} | {sat:.3f} | {n} |" for s, a, m, h, sat, n in gr]
    L += ["\n## perf_vs_cost.png: tuning-study confirmation, primary setting (commit cab062f67)\n",
          "Cost is the simulator's abstract defence-resource score per engaged command, not money and not compute. "
          "Same setting and cost definition for every point; do not mix with v1 or adapted-baseline cost columns.\n",
          "| kind | arm / reference | E1 ↑ | cost per engaged ↓ | P1 ↑ |", "|---|---|---|---|---|"]
    L += [f"| {k} | {n} | {e:.3f} | {c:.3f} | {p:.3f} |" for k, n, e, c, p in pts]
    (OUT / "FIGURES.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote gate_by_zone.png, perf_vs_cost.png, FIGURES.md")


if __name__ == "__main__":
    main()
