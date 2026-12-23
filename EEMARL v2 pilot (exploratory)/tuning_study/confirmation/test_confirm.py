# -*- coding: utf-8 -*-
"""Checks of the confirmation stage. Run all: `python confirm.py selftest` (or one: `python test_confirm.py <name>`).
Nothing here reads a held-out run: the bundle tests compare bundle KEYS (run ids, starts, seeds), and the played
tests use select or training runs."""
from __future__ import annotations

import cf_core as CF  # noqa: E402  first: sys.path

import shutil  # noqa: E402
import sys  # noqa: E402

import numpy as np  # noqa: E402

import mf_adapter as D  # noqa: E402
import mf_bundles as B  # noqa: E402
import mf_cell as MC  # noqa: E402
import test_multifront as TM  # noqa: E402
import ts_cell as CL  # noqa: E402
import ts_train as TT  # noqa: E402
from ts_common import CRITERIA, M, cells, paths  # noqa: E402

CFG, _ = cells.config()
TMP = TM.SMOKE / "confirm_tests"
TUNED = {"strict_IPPO": "C00", "MAPPO_CF_silent": "C10", "IPPO_CF_strict": "C10"}


def tmp(name):
    p = TMP / name
    shutil.rmtree(p, ignore_errors=True)
    return p


# ── plan, bundles, settings ─────────────────────────────────────────────────────────────────────────────────
def test_plan_follows_section_7():
    p = CF.plan(TUNED)
    assert len(p) == 250 and len(set(p)) == 250                     # 300 planned, strict_IPPO's C00 runs once
    assert {(a, c) for a, c, _, _ in p} == {("strict_IPPO", "C00"), ("MAPPO_CF_silent", "C10"),
                                            ("MAPPO_CF_silent", "C00"), ("IPPO_CF_strict", "C10"),
                                            ("IPPO_CF_strict", "C00")}
    assert {f for _, _, f, _ in p} == {"MF1", "MF2", "MF3", "MF4", "MF5"} and {s for *_, s in p} == set(range(10, 20))
    assert len(CF.plan(dict(TUNED, strict_IPPO="C03"))) == 300 == CRITERIA["confirmation"]["total_cells"]
    assert len(CF.pairs()) == 50 == CRITERIA["confirmation"]["encoders"]
    assert CF.DECISIVE == ("MF1", "MF3", "MF4") and set(CF.SETTINGS) == set(MC.SETTINGS) - {"muted"}
    first = p[:5]                                                   # seed-major, slow counterfactual arms first
    assert {s for *_, s in first} == {10} and TT.ARMS[first[0][0]].credit == "cf"


def test_heldout_bundles_and_worlds_are_multifronts():
    d = MC.design_of()
    for k in CF.SETTINGS:
        ours = [b.key for b in CF.heldout_bundles("MF2", 10, k, CFG)]
        theirs = [b.key for b in MC.heldout_bundles("MF2", 10, k, d)]
        assert ours == theirs and len(ours) == CF.BUNDLES[k], k
        assert CF.world(k) is CF.S.SETTINGS[MC.SETTINGS[k]["world"]]
    assert CF.BUNDLES == {"primary": 480, "one_high_slot": 240, "no_dead_end_risk": 240, "staggered_starts": 240}


def test_sealed_before_opening():
    root = tmp("sealed")
    for fn in (lambda: CF.evaluate_cell("strict_IPPO", "C00", "MF1", 0, root=root),
               lambda: CF.reference_cell("MF1", 0, root=root)):
        try:
            fn()
            raise AssertionError("ran before the opening")
        except RuntimeError as ex:
            assert "sealed" in str(ex)


# ── references ──────────────────────────────────────────────────────────────────────────────────────────────
def _select(n=8, seed=3):
    return B.fixed_bundles("select", "MF1", seed, n, CFG)


def test_references_use_no_observation():
    """A fixed policy gives the same rows with or without the encoder's history tables (it reads nothing)."""
    model, _ = TM.smoke_encoder()
    bank = M.HistoryBank(model, cells.data.W, "cpu", h_zero=False)
    bundles = _select()
    for c in (0, 2, 5):
        a = CF.play(CF.fixed(c), bundles, CFG, CF.world("primary"))
        b = []
        for x in bundles:
            env = D.FrontAdapter(CFG, CF.world("primary"), None).reset(x, [bank.table(s) for s in x.specs])
            while not env.done:
                env.step(np.full(CF.A, c, np.int64))
            b.append(env.row())
        assert a == b, c
    assert CF.play(CF.fixed(0), bundles, CFG, CF.world("primary")) != CF.play(CF.fixed(2), bundles, CFG,
                                                                             CF.world("primary"))


def test_random_reference_is_reproducible_per_bundle():
    bundles = _select()
    w = CF.world("primary")
    a = CF.play(CF.random_policy(10, "primary"), bundles, CFG, w)
    assert a == CF.play(CF.random_policy(10, "primary"), bundles, CFG, w)
    assert a[3:] == CF.play(lambda i, e, p=CF.random_policy(10, "primary"): p(i + 3, e), bundles[3:], CFG, w)
    assert a != CF.play(CF.random_policy(11, "primary"), bundles, CFG, w)
    assert a != CF.play(CF.random_policy(10, "one_high_slot"), bundles, CFG, w)


def test_best_fixed_rule():
    t = {c: {"E1": 1.0, "P1": 0.2} for c in CF.CLASSES}
    assert CF.choose_class(t) == CF.CLASSES[0]                      # full tie: lowest index
    t[CF.CLASSES[4]] = {"E1": 2.0, "P1": 0.1}
    t[CF.CLASSES[2]] = {"E1": 2.0, "P1": 0.3}
    assert CF.choose_class(t) == CF.CLASSES[2]                      # E1 first, then P1
    t[CF.CLASSES[5]] = {"E1": 2.0, "P1": 0.3}
    assert CF.choose_class(t) == CF.CLASSES[2]                      # tie: lower index
    t[CF.CLASSES[1]] = {"E1": 2.5, "P1": None}
    assert CF.choose_class(t) == CF.CLASSES[1]


# ── the decision rule (hand-made cells) ─────────────────────────────────────────────────────────────────────
def fake(e1, p1, depth, cost_per_engaged):
    n = 100.0
    return {"E1": {"value": e1, "num": e1 * n, "den": n}, "P1": {"value": p1, "num": p1 * n, "den": n},
            "depth": {"value": depth, "num": depth * n, "den": n},
            "cost_per_bundle": {"value": cost_per_engaged * e1 * n, "num": cost_per_engaged * e1 * n, "den": 1.0}}


BASE = {"E1": 10.0, "P1": 0.40, "depth": 8.0, "cost_per_engaged": 0.70}


def world_of(shift, folds=CF.FOLDS, seeds=CF.SEEDS, fold_shift=None):
    """ev for every arm of TUNED; shift[arm] = {metric: added amount}; small per-seed noise (paired)."""
    ev = {}
    for a, c, f, s in CF.plan(TUNED, folds, seeds):
        noise = np.random.default_rng([s, CF.FOLDS.index(f), list(TT.ARM_NAMES).index(a)]).normal(0, 0.01, 4)
        v = {m: BASE[m] + (shift.get(a, {}).get(m, 0.0) if c == TUNED[a] else 0.0) + (fold_shift or {}).get((a, f, m), 0.0)
             + noise[i] * (0.1 if m in ("P1", "cost_per_engaged") else 1.0) for i, m in enumerate(BASE)}
        ev[a, c, f, s] = {CF.PRIMARY: fake(v["E1"], v["P1"], v["depth"], v["cost_per_engaged"])}
    return ev


def endpoint(d, m):
    return next(e for e in d["endpoints"] if e["metric"] == m)


def test_decision_rule_endpoints_guards_and_attribution():
    # MAPPO_CF: E1 +1.0, cost per engaged -10%; IPPO_CF equal to it -> critic not shown; depth, P1 unchanged.
    sh = {"MAPPO_CF_silent": {"E1": 1.0, "cost_per_engaged": -0.07}, "IPPO_CF_strict": {"E1": 1.0, "cost_per_engaged": -0.07}}
    d = CF.decide(world_of(sh), TUNED)
    assert endpoint(d, "E1")["pass"] and endpoint(d, "cost_per_engaged")["pass"]
    assert not endpoint(d, "depth")["pass"] and not endpoint(d, "P1")["pass"]
    att = {a["about"]: a["decision"] for a in endpoint(d, "E1")["attribution"]}
    assert att == {"central critic": "FAIL", "counterfactual credit": "PASS"}
    assert endpoint(d, "depth")["attribution"][0]["decision"].startswith("not decided")
    assert "not shown to need the central critic" in d["conclusion"] and "not shown" in d["conclusion"]
    assert abs(endpoint(d, "cost_per_engaged")["minimum"] - 0.05 * endpoint(d, "cost_per_engaged")["strict_IPPO_level"]) < 1e-12
    # the central critic needed: IPPO_CF no better than strict IPPO
    d = CF.decide(world_of({"MAPPO_CF_silent": {"E1": 1.0}}), TUNED)
    assert endpoint(d, "E1")["pass"] and "the central critic is needed" in d["conclusion"]
    # below the minimum (+0.3 < +0.5), though clearly significant
    d = CF.decide(world_of({"MAPPO_CF_silent": {"E1": 0.3}}), TUNED)
    e = endpoint(d, "E1")
    assert not e["pass"] and e["checks"]["holm_p_below_0.05_right_sign"] and not e["checks"]["difference_reaches_minimum"]
    assert d["conclusion"] == CRITERIA["conclusions"]["nothing_passes"]
    # guard: E1 +1.0 but P1 -0.03 -> E1 fails on the guard only
    d = CF.decide(world_of({"MAPPO_CF_silent": {"E1": 1.0, "P1": -0.03}}), TUNED)
    e = endpoint(d, "E1")
    assert not e["pass"] and [k for k, v in e["checks"].items() if not v] == ["guard_holds"]
    # cost: higher cost is worse, whatever its size
    d = CF.decide(world_of({"MAPPO_CF_silent": {"cost_per_engaged": +0.07}}), TUNED)
    assert not endpoint(d, "cost_per_engaged")["pass"]
    # one decisive fold with the wrong sign -> fails; a wrong sign on MF2 (not decisive) does not matter
    fs = {("MAPPO_CF_silent", "MF3", "E1"): -2.0}
    d = CF.decide(world_of({"MAPPO_CF_silent": {"E1": 1.5}}, fold_shift=fs), TUNED)
    assert not endpoint(d, "E1")["checks"]["all_decisive_folds_right_sign"]
    fs = {("MAPPO_CF_silent", "MF2", "E1"): -5.0}
    d = CF.decide(world_of({"MAPPO_CF_silent": {"E1": 1.0}}, fold_shift=fs), TUNED)
    assert endpoint(d, "E1")["pass"] and set(endpoint(d, "E1")["by_fold"]) == set(CF.DECISIVE)
    # Holm over the four endpoints: p values adjusted upwards, never below the raw ones
    for e in d["endpoints"]:
        assert e["p_holm"] >= e["p_two_sided"] - 1e-15


def test_holm_and_paired_are_multifronts():
    import analysis as MAN
    assert CF.MAN is MAN and MAN.__file__.replace("\\", "/").endswith("multifront/analysis.py")
    assert np.allclose(MAN.holm([0.01, 0.04, 0.03, 0.5]), [0.04, 0.09, 0.09, 0.5])


# ── end to end (tiny) ───────────────────────────────────────────────────────────────────────────────────────
def test_tiny_cells_open_evaluate_and_decide():
    model, _ = TM.smoke_encoder()
    root = tmp("e2e")
    d = CL.design_of({"budget": 192, "hp_test": CL.TINY_HP, "select_bundles": 4, "score_bundles": 8,
                      "enc_home": str(TM.SMOKE)})
    folds, seeds, n = ("MF1",), (0, 1), 20
    for s in seeds:
        TM.X.ensure("MF1", s, "cpu", str(TM.SMOKE), max_updates=64)
    plan = CF.plan(TUNED, folds, seeds)
    for c in plan:
        CL.run_cell(*c, "cpu", root, d, stage="test")
    paths.write_json(root / CF.OPENED, {"opened": "test"})
    for c in plan:
        CF.evaluate_cell(*c, "cpu", root, d, n=n)
        assert CF.eval_status(*c, root, d, n) == "complete", c
    for s in seeds:
        r = CF.reference_cell("MF1", s, "cpu", root, d, n=n)
        assert CF.reference_status("MF1", s, root, n) == "complete" and r["best_fixed"] in CF.CLASSES
    s = CF.compute(root, TUNED, folds, seeds, n, True, d, folds)
    assert s["cells"] == len(plan) and s["references"] == 2 and s["decision"]["conclusion"]
    assert CF.markdown(s).startswith("# Tuning study 1.0: confirmation")
    # tampering is caught
    c = plan[0]
    p = CF.eval_dir(c[0], c[2], c[3], root, c[1]) / "eval.json"
    x = paths.read_json(p)
    x["final"]["primary"]["E1"]["value"] += 1.0
    paths.write_json(p, x)
    assert CF.eval_status(*c, root, d, n).startswith("invalid")
    p = CF.eval_dir("references", "MF1", 0, root) / "eval.json"
    x = paths.read_json(p)
    x["best_fixed"] = next(k for k in CF.CLASSES if k != x["best_fixed"])
    paths.write_json(p, x)
    assert CF.reference_status("MF1", 0, root, n).startswith("invalid")
    # a changed actor no longer reproduces its stored score -> refused
    c = plan[1]
    rp = CL.cell_dir(*c, root) / "result.json"
    x = paths.read_json(rp)
    x["score"]["E1"]["value"] += 0.25
    paths.write_json(rp, x)
    try:
        CF.evaluate_cell(*c, "cpu", root, d, n=n)
        raise AssertionError("evaluated a cell whose stored score is wrong")
    except RuntimeError:
        pass


def test_tuned_configs_follow_the_tuning_rule():
    import confirm as CO
    if not CO.TN.TUNED.exists():
        return                                                      # no tuning results on this computer
    assert CO.tuned_from_cells() == paths.read_json(CO.TN.TUNED)["tuned_config"] == TUNED


if __name__ == "__main__":
    names = sys.argv[1:] or [n for n in dir() if n.startswith("test_")]
    for n in names:
        globals()[n]()
        print("PASS", n)
