# -*- coding: utf-8 -*-
"""Why EEMARL v3 ties comparator (a) on CasinoLimit: the measured bound (2027-01-02; read-only, no simulation).

Every number is read from results that are already committed; nothing is trained or simulated, and no new data is
opened. Sections A-G use development data (the select runs of CL1/CL4 and MF1/MF4, seeds 10-19, or the learners'
select-run curves). Section H reads the evaluation jobs of the two confirmations, which were opened on 2026-12-30;
reading them again changes nothing. The output is an explanation of the opened CasinoLimit result, written after it:
exploratory, not a new test.

  A  deployable rules vs comparator (a) on CasinoLimit (the 91 rules of the zone-standing addendum)
  B  the rules that know the current command vs (a), both datasets
  C  how much of the information gap the encoder closes (Stage 2 gate G1 / perfect-technique gap)
  D  what (a)'s standing decoys buy and cost, both datasets
  E  every learned checkpoint against its own start (4 runs x 2 learners x 50 cells x 10 checkpoints per dataset)
  F  checkpoints chosen over the start: selection-run gain vs gain on fresh development bundles
  G  what the learner changes after the KL anchor ends (responses, agreement with (a), cost, E1)
  H  goal commands under (a) in the opened evaluation jobs (why P1 sits at the floor on CasinoLimit)
  I  the opened confirmations (recap)

  python cl_proof.py           -> CL_NO_HEADROOM.md, CL_NO_HEADROOM.json, fig_cl_rules.png, fig_checkpoints.png
"""
from __future__ import annotations

import glob
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent                  # EEMARL v3/cl_no_headroom
V3 = HERE.parent
R = V3 / "results"
VERSION = "CasinoLimit no-headroom report 0.1 (2027-01-02)"
M = ("E1", "P1", "depth", "cost_per_engaged")
BETTER = {"E1": 1, "P1": 1, "depth": 1, "cost_per_engaged": -1}
DS = ("camlds", "casinolimit")
NAME = {"camlds": "CAM-LDS", "casinolimit": "CasinoLimit"}
A_NAME = {"camlds": "joint:predicted_burn+low[DMZ,LAN,User]", "casinolimit": "joint:predicted_sum+low[start,bastion,meet]"}
BASE = {"camlds": "joint:predicted_burn+low[]", "casinolimit": "joint:predicted_sum+low[]"}   # (a) without standing decoys
STANDING = {"camlds": R / "standing_zones" / "STANDING_ZONES.json",
            "casinolimit": R / "standing_zones_cl" / "STANDING_ZONES_CL.json"}
HEAD = {"camlds": R / "headroom" / "camlds_camlds" / "HEADROOM.json",
        "casinolimit": R / "headroom" / "casinolimit_privesc" / "HEADROOM.json"}
G1KEY = {"camlds": "camlds", "casinolimit": "cl_privesc"}
PRIV = ("joint:current_goal_burn", "joint:current_goal", "joint:current_burn", "joint:current", "joint:tech",
        "joint:zone")
ROOTS = {d: [f"confirm_{d}_final", f"confirm_{d}_arch_gru_gpu", f"confirm_{d}_arch_lstm_gpu",
             f"confirm_{d}_arch_transformer_gpu"] for d in DS}
ROOT_NAME = {"final": "GRU (CPU, the confirmation)", "arch_gru_gpu": "GRU (GPU)", "arch_lstm_gpu": "LSTM (GPU)",
             "arch_transformer_gpu": "Transformer (GPU)"}
LEARNERS = ("mappo_cf", "ippo")
RESPONSES = ("ordinary", "low_network", "high_environment", "lure_credential", "lure_file", "high_persona")
# colours: the dataviz reference palette (light surface), slots 1-2 + neutral text inks
C_BLUE, C_ORANGE, C_GREY, C_INK, C_INK2 = "#257de0", "#f47230", "#9c9c9c", "#191919", "#666666"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def val(x):
    return x.get("value") if isinstance(x, dict) else x


def sha_lf(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def better(d, m):
    """d = candidate - reference; True if the candidate is strictly better on m."""
    return d is not None and BETTER[m] * d > 0


# ── A-D: rules ────────────────────────────────────────────────────────────────────────────────────────────────────
def rules():
    out, inputs = {}, []
    for d in DS:
        st, hd = load(STANDING[d]), load(HEAD[d])
        inputs += [STANDING[d], HEAD[d]]
        lv_s, lv_h = st["levels"]["10-19"], hd["analysis"]["levels"]
        js = {Path(p).name: load(p)["bundle_keys_sha256"] for p in glob.glob(str(STANDING[d].parent / "jobs" / "*.json"))}
        jh = {Path(p).name: load(p)["bundle_keys_sha256"] for p in glob.glob(str(HEAD[d].parent / "jobs" / "*.json"))}
        same = len(js) == 20 and js == jh                                  # same (fold, seed) jobs on the same bundles
        a = lv_s[A_NAME[d]]
        priv = {r: {m: lv_h[r][m] for m in M} for r in PRIV}
        g1 = load(R / "stage2" / "STAGE2.json")["gate"]["G1"][G1KEY[d]]["contrast"]["mean"]
        gap = lv_h["joint:tech"]["E1"] - lv_h["joint:lookup"]["E1"]
        base = lv_s[BASE[d]]
        cost = lambda x: x["cost_per_engaged"] * x["E1"]                                  # cost per attack stream
        o = {"folds": hd["folds"], "seeds": hd["seeds"], "same_bundles_check": same, "a": {m: a[m] for m in M},
             "privileged": priv,
             "privileged_minus_a": {r: {m: priv[r][m] - a[m] for m in M} for r in PRIV},
             "privileged_beats_a_on_all_4": {r: all(better(priv[r][m] - a[m], m) for m in M) for r in PRIV},
             "information": {"G1_predicted_minus_lookup_E1": g1, "tech_minus_lookup_E1": gap, "share": g1 / gap},
             "standing": {"a_minus_base_E1": a["E1"] - base["E1"], "a_minus_base_cost_per_attack": cost(a) - cost(base),
                          "cost_per_extra_engaged": (cost(a) - cost(base)) / (a["E1"] - base["E1"]),
                          "base": {m: base[m] for m in M}}}
        if d == "casinolimit":
            ranked = st["ranked"]
            if ranked[0] != A_NAME[d]:
                raise RuntimeError("comparator (a) is not the addendum's rank 1")
            others = [r for r in ranked if r != A_NAME[d]]
            o["deployable"] = {"n_rules": len(ranked), "n_other": len(others),
                               "beat_a_on_E1": sorted(r for r in others if lv_s[r]["E1"] > a["E1"]),
                               "beat_a_on_all_4": sorted(r for r in others
                                                         if all(better(lv_s[r][m] - a[m], m) for m in M)),
                               "beat_a_on_cost": len([r for r in others if lv_s[r]["cost_per_engaged"] < a["cost_per_engaged"]]),
                               "points": {r: {m: lv_s[r][m] for m in M} for r in ranked}}
        out[d] = o
    return out, inputs


# ── E-G: learned checkpoints ──────────────────────────────────────────────────────────────────────────────────────
def cells_of(root, arm):
    return sorted(glob.glob(str(R / root / "cells" / arm / "w0.125" / "*" / "*" / "result.json")))


def checkpoints():
    out, deltas = {}, {}
    for d in DS:
        per, pts = {}, []
        for root in ROOTS[d]:
            for arm in LEARNERS:
                n = all4 = e1 = cost = p1ge = depth = 0
                cells = cells_of(root, arm)
                for p in cells:
                    c = load(p)["curve"]
                    s = c[0]
                    for k in c[1:]:
                        dd = {m: (None if k[m] is None or s[m] is None else k[m] - s[m]) for m in M}
                        n += 1
                        all4 += all(better(dd[m], m) for m in M)
                        e1 += better(dd["E1"], "E1")
                        cost += better(dd["cost_per_engaged"], "cost_per_engaged")
                        depth += better(dd["depth"], "depth")
                        p1ge += dd["P1"] is not None and dd["P1"] >= 0
                        pts.append((dd["cost_per_engaged"], dd["E1"], arm))
                per[f"{root}/{arm}"] = {"cells": len(cells), "checkpoints": n, "beat_start_all_4": all4,
                                        "beat_start_E1": e1, "beat_start_depth": depth, "cheaper_than_start": cost,
                                        "P1_not_below_start": p1ge}
        tot = {k: sum(v[k] for v in per.values()) for k in next(iter(per.values()))}
        out[d] = {"by_run": per, "total": tot}
        deltas[d] = pts
    return out, deltas


def selection_luck():
    out = {}
    for d in DS:
        o = {}
        for arm in LEARNERS:
            sel, fresh, n_start = [], [], 0
            for p in cells_of(ROOTS[d][0], arm):
                r = load(p)
                if r["chosen_is_start"]:
                    n_start += 1
                    continue
                c = {x["update"]: x for x in r["curve"]}
                sel.append(c[r["chosen_update"]]["E1"] - c[0]["E1"])
                fresh.append(val(r["score"]["chosen"]["E1"]) - val(r["score"]["start"]["E1"]))
            o[arm] = {"cells_keeping_start": n_start, "cells_moving": len(sel),
                      "gain_E1_on_selection_bundles": float(np.mean(sel)) if sel else None,
                      "gain_E1_on_fresh_bundles": float(np.mean(fresh)) if fresh else None,
                      "share_fresh_gain_positive": float(np.mean(np.asarray(fresh) > 0)) if fresh else None}
        out[d] = o
    return out


def dynamics():
    out = {}
    for d in DS:
        first, last, ag0, ag1, c0, c1, e0, e1, end = [], [], [], [], [], [], [], [], []
        for p in cells_of(ROOTS[d][0], "mappo_cf"):
            r = load(p)
            dg, cv = r["diagnostics"], r["curve"]
            first.append(np.mean([x["proposed_freq"] for x in dg[:10]], 0))
            last.append(np.mean([x["proposed_freq"] for x in dg[-10:]], 0))
            ag0.append(cv[0]["agreement_with_rule"])
            ag1.append(cv[-1]["agreement_with_rule"])
            c0.append(cv[0]["cost_per_engaged"])
            c1.append(cv[-1]["cost_per_engaged"])
            e0.append(cv[0]["E1"])
            e1.append(cv[-1]["E1"])
            end.append(next((x["update"] for x in dg if x["kl_coef"] == 0), None))
        f, l = np.mean(first, 0), np.mean(last, 0)
        out[d] = {"cells": len(first), "kl_anchor_zero_from_update": sorted(set(end)),
                  "responses_first_10_updates": dict(zip(RESPONSES, map(float, f))),
                  "responses_last_10_updates": dict(zip(RESPONSES, map(float, l))),
                  "agreement_with_a": [float(np.mean(ag0)), float(np.mean(ag1))],
                  "cost_per_engaged": [float(np.mean(c0)), float(np.mean(c1))],
                  "E1": [float(np.mean(e0)), float(np.mean(e1))], "last_update": int(r["curve"][-1]["update"])}
    return out


# ── H-I: the opened evaluation (already opened; read only) ────────────────────────────────────────────────────────
def goals_opened():
    out = {}
    for d in DS:
        c = load(R / ROOTS[d][0] / "CONFIRMATION.json")
        dec = set(c["decisive"])
        agg = {"decisive": np.zeros(4), "all": np.zeros(4)}
        for p in sorted(glob.glob(str(R / ROOTS[d][0] / "open" / "jobs" / "*.json"))):
            j = load(p)
            g = j["goal_commands"]["a"]
            v = np.array([g["engaged"], g["missed_unexposed"], g["missed_exposed"], g["redirected_away"]], float)
            agg["all"] += v
            if j["fold"] in dec:
                agg["decisive"] += v
        o = {}
        for k, v in agg.items():
            o[k] = {"goal_commands": int(v.sum()), "engaged": int(v[0]), "engaged_share": float(v[0] / v.sum()),
                    "missed_after_exposure_share_of_misses": float(v[2] / (v[1] + v[2]))}
        out[d] = o
    return out


def opened():
    out = {}
    for d in DS:
        c = load(R / ROOTS[d][0] / "CONFIRMATION.json")
        out[d] = {"passed": c["passed"], "levels_a": c["levels"]["a"]["decisive"],
                  "levels_v3": c["levels"]["mappo_cf"]["decisive"],
                  "decision": {m: {"gain": c["decision"][m]["gain"], "prob_better": c["decision"][m]["prob_better"]["p"],
                                   "passed": c["decision"][m]["passed"]} for m in M}}
    return out


# ── figures ───────────────────────────────────────────────────────────────────────────────────────────────────────
def figures(rl, deltas, ck):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as e:  # noqa: BLE001
        return {"skipped": f"matplotlib not available ({e!r})"}
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": C_INK2, "axes.labelcolor": C_INK, "xtick.color": C_INK2,
                         "ytick.color": C_INK2, "axes.spines.top": False, "axes.spines.right": False})
    cl = rl["casinolimit"]
    pts, a = cl["deployable"]["points"], cl["a"]
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=200)
    XMAX, YMIN = 1.3, 9.0                                   # the few rules outside this box are noted on the plot
    others = [r for r in pts if r != A_NAME["casinolimit"]]
    inside = [r for r in others if pts[r]["cost_per_engaged"] <= XMAX and pts[r]["E1"] >= YMIN]
    ax.scatter([pts[r]["cost_per_engaged"] for r in inside], [pts[r]["E1"] for r in inside], s=22, color=C_GREY,
               alpha=0.8, linewidths=0.6, edgecolors="white", label=f"deployable rules ({len(others)})", zorder=2)
    pv = cl["privileged"]
    ax.scatter([pv[r]["cost_per_engaged"] for r in PRIV], [pv[r]["E1"] for r in PRIV], s=40, color=C_ORANGE,
               edgecolors="white", linewidths=0.8, label="rules that know the current command (not deployable)",
               zorder=3)
    ax.scatter([a["cost_per_engaged"]], [a["E1"]], s=110, marker="*", color=C_BLUE, edgecolors="white",
               linewidths=0.8, label="comparator (a)", zorder=4)
    ax.annotate("comparator (a)", (a["cost_per_engaged"], a["E1"]), xytext=(10, -3), textcoords="offset points",
                color=C_INK, fontsize=8, va="top")
    for r, dx, ha in (("joint:current_goal_burn", 8, "left"), ("joint:tech", 8, "left")):
        ax.annotate(r.split(":")[1], (pv[r]["cost_per_engaged"], pv[r]["E1"]), xytext=(dx, 0),
                    textcoords="offset points", color=C_INK2, fontsize=7.5, ha=ha, va="center")
    n_out = len(others) - len(inside)
    if n_out:
        ax.text(XMAX, YMIN + 0.3, f"{n_out} deployable rules lie outside this view (cost > {XMAX} or E1 < {YMIN:g})",
                color=C_INK2, fontsize=7, ha="right", va="bottom")
    ax.set_xlim(0, XMAX)
    ax.set_ylim(YMIN, 26.5)
    ax.set_xlabel("cost per engaged command (lower is better)")
    ax.set_ylabel("E1: engaged commands per attack (higher is better)")
    ax.set_title("CasinoLimit, development data (CL1, CL4; seeds 10-19): no deployable rule is above comparator (a)",
                 fontsize=9, color=C_INK, loc="left")
    ax.grid(True, color="#e6e6e6", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=7.5, loc="upper right")
    fig.tight_layout()
    fig.savefig(HERE / "fig_cl_rules.png")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(9.0, 4.0), dpi=200, sharey=False)
    for ax, d in zip(axes, DS):
        p = [x for x in deltas[d] if x[0] is not None and x[1] is not None]
        for arm, col, lab in (("ippo", C_ORANGE, "strict IPPO"), ("mappo_cf", C_BLUE, "EEMARL v3")):
            q = [x for x in p if x[2] == arm]
            ax.scatter([x[0] for x in q], [x[1] for x in q], s=4, color=col, alpha=0.35, linewidths=0, label=lab)
        ax.axhline(0, color=C_INK2, linewidth=0.8)
        ax.axvline(0, color=C_INK2, linewidth=0.8)
        t = ck[d]["total"]
        ax.set_title(f"{NAME[d]}: {t['beat_start_all_4']:,} of {t['checkpoints']:,} better than their start\n"
                     f"on all four endpoints ({100 * t['beat_start_all_4'] / t['checkpoints']:.1f}%)", fontsize=8.5,
                     color=C_INK, loc="left")
        ax.text(0.02, 0.97, "more engagement,\ncheaper", transform=ax.transAxes, color=C_INK2, fontsize=7,
                va="top", ha="left")
        ax.set_xlabel("change in cost per engaged command (left = cheaper)")
        ax.grid(True, color="#e6e6e6", linewidth=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("change in E1 (up = more engagement)")
    leg = axes[1].legend(frameon=False, fontsize=7.5, loc="upper right", markerscale=3)
    for h in leg.legend_handles:
        h.set_alpha(1)
    fig.suptitle("Every learned checkpoint minus its own BC start (selection runs; 4 encoder runs x 2 learners x 50 "
                 "cells x 10 checkpoints; the two panels have their own scales)", fontsize=8, color=C_INK2, x=0.01,
                 ha="left")
    fig.tight_layout()
    fig.savefig(HERE / "fig_checkpoints.png")
    plt.close(fig)
    return {"files": ["fig_cl_rules.png", "fig_checkpoints.png"]}


# ── report ────────────────────────────────────────────────────────────────────────────────────────────────────────
def f(x, d=3):
    return "-" if x is None else f"{x:,.{d}f}"


def pct(a, b):
    return f"{a:,} ({100 * a / b:.1f}%)"


def write_md(o, path):
    rl, ck, sl, dy, gl, op = o["rules"], o["checkpoints"], o["selection"], o["dynamics"], o["goals_opened"], o["opened"]
    cl, cm = rl["casinolimit"], rl["camlds"]
    L = [f"# Why EEMARL v3 ties comparator (a) on CasinoLimit", "",
         f"{VERSION}. Read-only: every number comes from committed results, and nothing is trained or simulated. "
         "This explains the opened CasinoLimit result after it was opened: exploratory, not a new test. Sections A-G "
         "use development data (select runs); section H reads the evaluation jobs opened on 2026-12-30.", "",
         "## The answer in one paragraph", "",
         f"On CasinoLimit, no deployable decision rule is better than comparator (a), and the learned policies do not "
         f"find anything better either. The rules that do beat (a) on all four endpoints know the command each attack "
         f"is about to run, and a deployed honeypot cannot see that. The encoder closes "
         f"{100 * cl['information']['share']:.0f}% of that information gap on CasinoLimit against "
         f"{100 * cm['information']['share']:.0f}% on CAM-LDS. So on CasinoLimit the learner has nothing to learn "
         f"except how to cut cost; it does cut cost during training, and the selection rule (E1 first) then keeps "
         f"the start. Hence the tie. On CAM-LDS the same code passes on all four, because there the encoder adds "
         f"information. This is a measured bound over every rule and checkpoint we have, not a mathematical proof: "
         f"the set of possible policies is not finite.", "",
         "![rules](fig_cl_rules.png)", "", "![checkpoints](fig_checkpoints.png)", "",
         f"## A. Deployable rules vs comparator (a) (CasinoLimit, CL1/CL4, seeds 10-19)", "",
         f"- {cl['deployable']['n_rules']} deployable rules (the zone-standing addendum's ranking; (a) is rank 1).",
         f"- Better than (a) on E1: **{len(cl['deployable']['beat_a_on_E1'])}** of {cl['deployable']['n_other']}. "
         f"Better on all four: **{len(cl['deployable']['beat_a_on_all_4'])}**. Cheaper than (a): "
         f"{cl['deployable']['beat_a_on_cost']} (all of them engage less).",
         f"- (a): E1 {f(cl['a']['E1'])}, P1 {f(cl['a']['P1'])}, depth {f(cl['a']['depth'])}, cost {f(cl['a']['cost_per_engaged'])}.",
         "", "## B. Rules that know the current command (not deployable) vs (a)", "",
         "| dataset | rule | E1 | P1 | depth | cost | better than (a) on all four |", "|---|---|---|---|---|---|---|"]
    for d in DS:
        a = rl[d]["a"]
        L.append(f"| {NAME[d]} | comparator (a) | {f(a['E1'])} | {f(a['P1'])} | {f(a['depth'])} | {f(a['cost_per_engaged'])} | - |")
        for r in PRIV:
            p = rl[d]["privileged"][r]
            L.append(f"| {NAME[d]} | {r} | {f(p['E1'])} | {f(p['P1'])} | {f(p['depth'])} | {f(p['cost_per_engaged'])} | "
                     f"{'yes' if rl[d]['privileged_beats_a_on_all_4'][r] else 'no'} |")
    L += ["", "The gain over (a) exists on CasinoLimit, but only for a rule that sees the command before it runs.", "",
          "## C. How much of the information gap the encoder closes", "",
          "| dataset | perfect technique - count lookup (E1) | encoder prediction - count lookup (E1, Stage 2 G1) | share | G1 (>= +1) |",
          "|---|---|---|---|---|"]
    for d in DS:
        i = rl[d]["information"]
        L.append(f"| {NAME[d]} | {f(i['tech_minus_lookup_E1'], 2)} | {f(i['G1_predicted_minus_lookup_E1'], 2)} | "
                 f"{100 * i['share']:.0f}% | {'pass' if i['G1_predicted_minus_lookup_E1'] >= 1 else 'fail'} |")
    L += ["", "## D. What (a)'s standing decoys buy and cost (vs the same rule without them)", "",
          "| dataset | extra engaged commands per attack | extra cost per attack | cost per extra engaged command |",
          "|---|---|---|---|"]
    for d in DS:
        s = rl[d]["standing"]
        L.append(f"| {NAME[d]} | {f(s['a_minus_base_E1'], 2)} | {f(s['a_minus_base_cost_per_attack'], 2)} | "
                 f"{f(s['cost_per_extra_engaged'], 2)} |")
    cs = {d: rl[d]["standing"]["cost_per_extra_engaged"] for d in DS}
    L += ["", "The training reward pays at most +3 per engaged command (+1 engaged, +1 new technique, +1 chain). On "
          f"CasinoLimit each extra engaged command that (a)'s standing decoys buy costs {cs['casinolimit']:.2f}, more "
          "than the most it can earn, so the decoys always lose reward. A learner that can gain nothing else drops "
          f"them, and that is what happens (section G). On CAM-LDS the price is {cs['camlds']:.2f}, below the +3 "
          "ceiling.", "",
          "## E. Every learned checkpoint against its own start (selection runs)", "",
          "| dataset | run / learner | checkpoints | better on all four | better E1 | better depth | cheaper | P1 not lower |",
          "|---|---|---|---|---|---|---|---|"]
    for d in DS:
        for k, v in ck[d]["by_run"].items():
            root, arm = k.split("/")
            rn = ROOT_NAME[root.split(f"confirm_{d}_")[1]]
            n = v["checkpoints"]
            L.append(f"| {NAME[d]} | {rn} / {arm} | {n:,} | {pct(v['beat_start_all_4'], n)} | {pct(v['beat_start_E1'], n)} | "
                     f"{pct(v['beat_start_depth'], n)} | {pct(v['cheaper_than_start'], n)} | {pct(v['P1_not_below_start'], n)} |")
        t = ck[d]["total"]
        n = t["checkpoints"]
        L.append(f"| **{NAME[d]}** | **all** | **{n:,}** | **{pct(t['beat_start_all_4'], n)}** | {pct(t['beat_start_E1'], n)} | "
                 f"{pct(t['beat_start_depth'], n)} | {pct(t['cheaper_than_start'], n)} | {pct(t['P1_not_below_start'], n)} |")
    L += ["", "\"Better\" is strict. Strict IPPO learns little on either dataset; the contrast is in EEMARL v3's rows.", "",
          "## F. Checkpoints chosen over the start: do they hold on fresh bundles? (the confirmation's cells)", "",
          "| dataset | learner | cells keeping the start | cells moving | E1 gain on selection bundles | on fresh development bundles | fresh gain > 0 |",
          "|---|---|---|---|---|---|---|"]
    for d in DS:
        for arm in LEARNERS:
            s = sl[d][arm]
            L.append(f"| {NAME[d]} | {arm} | {s['cells_keeping_start']} | {s['cells_moving']} | "
                     f"{f(s['gain_E1_on_selection_bundles'])} | {f(s['gain_E1_on_fresh_bundles'])} | "
                     f"{f(s['share_fresh_gain_positive'], 2)} |")
    L += ["", "On CasinoLimit the few moves away from the start do not hold on fresh bundles (selection luck); on "
          "CAM-LDS they do.", "", "## G. What EEMARL v3 changes once the KL anchor ends (the confirmation's cells)", "",
          "| dataset | | first 10 updates | last 10 updates |", "|---|---|---|---|"]
    for d in DS:
        y = dy[d]
        for resp in ("ordinary", "low_network", "lure_file"):
            L.append(f"| {NAME[d]} | proposed {resp} | {f(y['responses_first_10_updates'][resp], 3)} | "
                     f"{f(y['responses_last_10_updates'][resp], 3)} |")
        L.append(f"| {NAME[d]} | agreement with (a) (update 0 / {y['last_update']}) | {f(y['agreement_with_a'][0])} | "
                 f"{f(y['agreement_with_a'][1])} |")
        L.append(f"| {NAME[d]} | cost per engaged (update 0 / {y['last_update']}) | {f(y['cost_per_engaged'][0])} | "
                 f"{f(y['cost_per_engaged'][1])} |")
        L.append(f"| {NAME[d]} | E1 on selection runs (update 0 / {y['last_update']}) | {f(y['E1'][0])} | {f(y['E1'][1])} |")
    L += ["", f"KL anchor at zero from update {', '.join(map(str, dy['casinolimit']['kl_anchor_zero_from_update']))}.",
          "", "## H. Goal commands under (a) in the opened evaluation jobs (why P1 is at the floor)", "",
          "| dataset | folds | goal commands | engaged | missed after the attack was exposed (share of misses) |",
          "|---|---|---|---|---|"]
    for d in DS:
        for k in ("decisive", "all"):
            g = gl[d][k]
            L.append(f"| {NAME[d]} | {k} | {g['goal_commands']:,} | {pct(g['engaged'], g['goal_commands'])} | "
                     f"{100 * g['missed_after_exposure_share_of_misses']:.0f}% |")
    L += ["", "## I. The opened confirmations (recap; decisive folds)", "",
          "| dataset | endpoint | (a) | EEMARL v3 | gain | P(better) | passed |", "|---|---|---|---|---|---|---|"]
    for d in DS:
        for m in M:
            x = op[d]["decision"][m]
            L.append(f"| {NAME[d]} | {m} | {f(op[d]['levels_a'][m])} | {f(op[d]['levels_v3'][m])} | {f(x['gain'])} | "
                     f"{f(x['prob_better'], 2)} | {'yes' if x['passed'] else 'no'} |")
    L += ["", "## Five CasinoLimit studies, one answer", "",
          "| date | study | result on CasinoLimit | where |", "|---|---|---|---|",
          "| 2026-11-13 | encoder protocol CL 1.0 (opened) | encoders vs best simple baseline: no difference shown | casinolimit_encoder/RESULTS_CL_1.0.md |",
          "| 2026-12-24 | tuning-study transfer (opened) | E1 and depth fail; the best fixed rule beats the learners | EEMARL v2 pilot (exploratory)/casinolimit_transfer/ |",
          "| 2026-12-25 | mission v1.2.1 (opened) | redirect rule lifts P1; encoder and coordination add about 0 | EEMARL v2 pilot (exploratory)/casinolimit_mission_v1_2_corrected/ |",
          "| 2026-12-30 | EEMARL v3 confirmation (opened) | EEMARL v3 = comparator (a) on all four | EEMARL v3/results/confirm_casinolimit_final/ |",
          "| 2026-12-31 | encoder study, GRU/LSTM/Transformer (after the opening) | no difference for any encoder | EEMARL v3/results/encoder_arch/COMPARE_casinolimit.md |",
          "", "## Inputs", ""]
    L += [f"- `{k}` sha256 {v[:12]}" for k, v in o["inputs"].items()]
    L += ["", "Checks: " + ("all passed" if not o["problems"] else "; ".join(o["problems"])), ""]
    path.write_text("\n".join(L), encoding="utf-8")


def main():
    t0 = time.time()
    rl, inputs = rules()
    ck, deltas = checkpoints()
    o = {"version": VERSION, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "rules": rl, "checkpoints": ck,
         "selection": selection_luck(), "dynamics": dynamics(), "goals_opened": goals_opened(), "opened": opened()}
    problems = []
    for d in DS:
        if not rl[d]["same_bundles_check"]:
            problems.append(f"{d}: fixed_1 differs between the standing and headroom files (not the same bundles)")
        t = ck[d]["total"]
        if t["checkpoints"] != 4000:
            problems.append(f"{d}: {t['checkpoints']} checkpoints (expected 4,000: 4 runs x 2 learners x 50 x 10)")
    o["problems"] = problems
    o["inputs"] = {str(p.relative_to(V3)).replace("\\", "/"): sha_lf(p) for p in sorted(set(inputs))}
    o["figures"] = figures(rl, deltas, ck)
    o["seconds"] = time.time() - t0
    for k in ("points",):
        o["rules"]["casinolimit"]["deployable"].pop(k, None)    # kept in the figure only (the addendum has them)
    (HERE / "CL_NO_HEADROOM.json").write_text(json.dumps(o, indent=1), encoding="utf-8")
    write_md(o, HERE / "CL_NO_HEADROOM.md")
    print(f"wrote {HERE / 'CL_NO_HEADROOM.md'} ({o['seconds']:.0f}s); checks: {'all passed' if not problems else problems}")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
