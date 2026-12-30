# -*- coding: utf-8 -*-
"""Checks of v3_confirm.py (the confirmation). One process per dataset (one world per process).

  python test_confirm.py             every check; writes results/SELFTEST_CONFIRM.json

  camlds        configure() keeps v3_stage3b / v3_stage4's own comparator (a); the evaluation split is refused before
                the opening; 480 evaluation bundles divide over every fold's triples (run ids only); training and the
                opening refuse without frozen criteria, and a run started with other code is refused; every fold's
                encoder equals its record; Holm and the decision rule on hand-made numbers
  casinolimit   configure() sets CasinoLimit's comparator (a): the Stage 3b feature builder reached through
                v3_stage4 gives exactly the zone-standing rule's actions tick by tick (and the same features as a
                direct build); a hand decoder of the rule inputs reproduces the teacher's summary through play; the
                evaluation split is refused; 480 evaluation bundles fit every fold's deal; every fold's encoder
                equals its record
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESTS = {"camlds": [], "casinolimit": []}


def group(ds):
    def deco(fn):
        TESTS[ds].append(fn)
        return fn
    return deco


def _n_triples(w, fold):
    import numpy as np
    p = w.MF.parts(w.MF.fold_index(fold))["eval"]
    return int(np.prod([len(ids) for ids in p.values()]))


def _eval_counts():
    """CAM-LDS (multifront bundles): the count must divide over the split's run triples. CasinoLimit (ct_bundles, a
    fixed deal of DEAL_LENGTH bundles per split): the count must fit the deal. Run ids only; no bundle is built."""
    import v3_confirm as C
    import v3_setup as V
    w = V.world()
    out = {}
    for f in w.folds:
        if hasattr(w.B, "deal"):
            n = len(w.MF.parts(w.MF.fold_index(f))["eval"][w.MF.GROUP])
            assert n >= w.C.N_SLOTS and C.EVAL_BUNDLES <= w.B.DEAL_LENGTH, f"{f}: {n} runs, deal {w.B.DEAL_LENGTH}"
            out[f] = f"{n} runs"
        else:
            n = _n_triples(w, f)
            assert n > 0 and C.EVAL_BUNDLES % n == 0, f"{f}: {C.EVAL_BUNDLES} bundles over {n} triples"
            out[f] = f"{n} triples"
    print(f"  {C.EVAL_BUNDLES} evaluation bundles fit every fold's evaluation split: {out}")


def _guard():
    import v3_confirm as C
    import v3_setup as V
    w = V.world()
    f = w.folds[0]
    try:
        w.B.fixed_bundles("eval", f, 20, C.EVAL_BUNDLES, w.cfg, "aligned")
    except PermissionError:
        pass
    else:
        raise AssertionError("an evaluation bundle was built before the opening")
    assert len(V.dev_bundles(f, 20, 24)) == 24
    C._guard_bundles(w)                                   # installing twice keeps one guard
    assert not getattr(w.B.fixed_bundles._frozen, "_v3_guard", False)
    print("  fixed_bundles('eval') refused before the opening; select bundles unchanged")


def _encoders():
    import v3_confirm as C
    import v3_setup as V
    w = V.world()
    shas = C.encoders(w.dataset, train=False)          # raises if a fold has no encoder or differs from its record
    assert set(shas) == set(w.folds) and shas == C.ENCODERS_FROZEN[w.dataset]
    saved = C.ENCODERS_FROZEN[w.dataset]
    try:                                                # a changed encoder is refused
        C.ENCODERS_FROZEN[w.dataset] = dict(saved, **{w.folds[0]: "0" * 64})
        try:
            C.encoders(w.dataset, train=False)
        except RuntimeError as e:
            assert "ENCODERS_FROZEN" in str(e)
        else:
            raise AssertionError("an encoder other than the listed one was accepted")
    finally:
        C.ENCODERS_FROZEN[w.dataset] = saved
    print("  every fold's encoder equals its record and the listed (frozen) hash; another encoder is refused: " +
          ", ".join(f"{f} {x[:8]}" for f, x in shas.items()))


# ── CAM-LDS ──────────────────────────────────────────────────────────────────────────────────────────────────────
@group("camlds")
def test_configure_keeps_camlds_comparator():
    import v3_confirm as C
    import v3_stage3b as B
    import v3_stage4 as S4
    d = C.DATASETS["camlds"]
    assert (B.A_BASE, tuple(B.A_ZONES), B.A_NAME, S4.TEACHER) == (d["base"], d["zones"], d["name"], d["name"])
    assert S4.SB() is B and S4.ARM_CONFIG[C.V3_ARM] == "C10" and S4.ARM_CONFIG[C.ABLATION_ARM] == "C00"
    assert S4.BUDGET == 1_392_640 and S4.KL_DECAY == 0.125 and S4.CRITIC_WARMUP == 10
    print(f"  CAM-LDS teacher {B.A_NAME}; Stage 4 values are 0.3's")


@group("camlds")
def test_eval_refused_camlds():
    _guard()


@group("camlds")
def test_eval_bundle_counts_camlds():
    _eval_counts()


@group("camlds")
def test_confirmation_refuses_unless_frozen_and_unchanged():
    """Before and after the freeze: with no frozen hash, or a hash that is not the file's, the training steps and the
    opening refuse and write nothing; a run started with other code, criteria or encoders (manifest) is refused."""
    import tempfile
    import v3_confirm as C
    tmp = Path(tempfile.mkdtemp(prefix="v3_confirm_test_"))
    saved = C.FROZEN_CRITERIA_SHA
    try:
        for value, why in ((None, "not frozen"), ("0" * 64, "differs")):
            C.FROZEN_CRITERIA_SHA = value
            for step in (C.require_frozen, lambda: C.open_dataset("camlds", tmp, 1)):
                try:
                    step()
                except PermissionError as e:
                    assert why in str(e), e
                else:
                    raise AssertionError(f"ran with FROZEN_CRITERIA_SHA = {value!r}")
        assert not any(tmp.iterdir()), "a refused step wrote files"
        C.FROZEN_CRITERIA_SHA = C.criteria_sha()          # as frozen: the hash of the file as it is
        C.require_frozen()
        try:
            C.check_manifest("camlds", tmp)
        except RuntimeError as e:
            assert "missing" in str(e)
        else:
            raise AssertionError("a run without a manifest was accepted")
        C.check_manifest("camlds", tmp, write=True)
        C.check_manifest("camlds", tmp)
        good = (tmp / "MANIFEST.json").read_text("utf-8")
        for key in ("code", "criteria_sha256", "encoders"):
            m = json.loads(good)
            m[key] = {"MF3": "0" * 64} if key == "encoders" else "0" * 64
            (tmp / "MANIFEST.json").write_text(json.dumps(m), encoding="utf-8")
            try:
                C.check_manifest("camlds", tmp)
            except RuntimeError as e:
                assert "other code" in str(e)
            else:
                raise AssertionError(f"a run started with another {key} was accepted")
    finally:
        C.FROZEN_CRITERIA_SHA = saved
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    print("  without frozen criteria (or with a changed file) training and opening refuse and write nothing; a run "
          "started with other code, criteria or encoders is refused")


@group("camlds")
def test_encoders_match_records_camlds():
    _encoders()


@group("camlds")
def test_holm_and_decision_rule():
    import numpy as np
    import v3_confirm as C
    assert C.holm([0.01, 0.04, 0.03, None]) == [0.03, 0.06, 0.06, None]
    assert C.holm([0.2, 0.001]) == [0.2, 0.002]
    rng = np.random.default_rng(0)
    base = {"E1": 10.0, "P1": 0.25, "depth": 8.0, "cost_per_engaged": 0.70}

    def summ(d):
        return {m: {"value": v} for m, v in d.items()}

    def make(shift, fold_shift=None, dataset="camlds"):
        per = {"a": {}, "x": {}}
        for f in ("F1", "F2", "F3"):
            for s in range(20, 30):
                a = {m: base[m] + 0.01 * rng.standard_normal() for m in base}
                x = {m: a[m] + shift[m] + (fold_shift or {}).get(f, {}).get(m, 0.0) + 0.01 * rng.standard_normal()
                     for m in base}
                per["a"].setdefault(f, {})[s] = summ(a)
                per["x"].setdefault(f, {})[s] = summ(x)
        return C.decide(per, "x", ("F1", "F2", "F3"), dataset)

    good = {"E1": 0.8, "P1": 0.05, "depth": 0.7, "cost_per_engaged": -0.1}
    d = make(good)
    assert all(d[m]["passed"] for m in C.METRICS), {m: d[m]["checks"] for m in C.METRICS}
    small = dict(good, E1=0.3)                            # below the E1 minimum, everything else as before
    d = make(small)
    assert not d["E1"]["passed"] and not d["E1"]["checks"]["minimum"] and d["P1"]["passed"]
    d = make(good, {"F3": {"depth": -1.5}})               # one fold worse on depth: fails, though the mean...
    assert not d["depth"]["checks"]["all_folds"] and not d["depth"]["passed"]
    d = make(dict(good, P1=-0.05))                        # P1 loss 0.05 > 0.02: the E1 guard fails
    assert not d["E1"]["checks"]["guard"] and not d["E1"]["passed"] and not d["P1"]["passed"]
    d = make(dict(good, E1=-0.8))                         # E1 loss 8% > 5%: P1 and cost guards fail
    assert not d["P1"]["checks"]["guard"] and not d["cost_per_engaged"]["checks"]["guard"]
    d = make(dict(good, cost_per_engaged=+0.1))           # worse cost: no pass
    assert not d["cost_per_engaged"]["passed"] and d["cost_per_engaged"]["gain"] < 0
    mid = dict(good, depth=0.47)                          # depth +0.47: below CAM-LDS's +0.5, above CasinoLimit's +0.45
    assert not make(mid)["depth"]["passed"] and make(mid, dataset="casinolimit")["depth"]["passed"]
    assert make(mid, dataset="casinolimit")["depth"]["minimum"] == 0.45 and make(mid)["depth"]["minimum"] == 0.5
    assert all(C.MINIMUM_OF["casinolimit"][m] == C.MINIMUM[m] for m in C.METRICS if m != "depth")
    print("  Holm; minimum, Holm sign, all three folds and the guards each stop a pass; depth minimum +0.5 on CAM-LDS, "
          "+0.45 on CasinoLimit, every other minimum the same")


# ── CasinoLimit ──────────────────────────────────────────────────────────────────────────────────────────────────
@group("casinolimit")
def test_configure_sets_casinolimit_teacher_tick_by_tick():
    import numpy as np
    import v3_cl_standing as CLS
    import v3_confirm as C
    import v3_rules as R
    import v3_setup as V
    import v3_stage3b as B
    import v3_stage4 as S4
    w = V.world()
    d = C.DATASETS["casinolimit"]
    assert (B.A_BASE, tuple(B.A_ZONES), B.A_NAME, S4.TEACHER) == (d["base"], d["zones"], d["name"], d["name"])
    assert S4.SB() is B
    f = "CL1"
    n = stand = 0
    for b in V.dev_bundles(f, 92, 12):
        a1, a2, a3 = (w.MA.FrontAdapter(w.cfg, w.crules) for _ in range(3))
        for a in (a1, a2, a3):
            a.reset(b)
        F = S4.make_features(a1.env, w.cfg, f)                       # the path Stage 4 and the opening use
        G = B.Features(a3.env, w.cfg, f, d["base"], d["zones"], "team")   # a direct build
        T = CLS.ZoneStanding(R.build(d["base"], a2.env, w.cfg, f), d["zones"])
        F.begin()
        G.begin()
        T.begin()
        while not a1.done:
            X, label, act = F.build(a1.env.view())
            X2, label2, _ = G.build(a3.env.view())
            t = np.asarray(T(a2.env.view()))
            assert np.array_equal(label, t) and np.array_equal(act, t), (label, t)
            assert np.array_equal(X, X2) and np.array_equal(label, label2)
            stand += int(sum(1 for i in d["zones"] if t[i] == 1 and X[i, B.S3.O0 + B.S3.Z_WANT] < 0.5))
            _, _, i1, _ = a1.step(act)
            _, _, i2, _ = a2.step(t)
            _, _, i3, _ = a3.step(act)
            F.observe(i1)
            T.observe(i2)
            G.observe(i3)
            n += 1
    assert stand > 0, "no standing decoy was exercised"
    print(f"  CasinoLimit teacher {B.A_NAME}: labels = the zone-standing rule on {n} ticks ({stand} standing decoys); "
          "features = a direct build")


@group("casinolimit")
def test_casinolimit_decoder_reproduces_teacher_through_play():
    import test_stage3b as TB
    import v3_headroom as HR
    import v3_rules as R
    import v3_setup as V
    import v3_stage3b as B
    w = V.world()
    f = "CL4"
    HR._R = R
    bundles = V.dev_bundles(f, 98, 24)
    rows_t, _, goals_t = HR.play(B.make_rule(B.A_BASE, B.A_ZONES, f), bundles, f)
    holder = {}

    def make(env):
        holder["p"] = B.BCPolicy(env, w.cfg, f, None, lambda X: [TB.decode_b(x) for x in X])
        return holder["p"]

    rows_s, _, goals_s = HR.play(make, bundles, f)
    assert HR.summary_of(rows_s) == HR.summary_of(rows_t) and goals_s == goals_t
    n = holder["p"].n
    assert n["agent_agree"] == n["agent_ticks"] and n["joint_agree"] == n["ticks"], n
    print("  a decoder of the rule inputs reproduces CasinoLimit's comparator (a) through play (agreement 1)")


@group("casinolimit")
def test_encoders_match_records_casinolimit():
    _encoders()


@group("casinolimit")
def test_eval_refused_casinolimit():
    _guard()


@group("casinolimit")
def test_eval_bundle_counts_casinolimit():
    _eval_counts()


# ── runner ───────────────────────────────────────────────────────────────────────────────────────────────────────
def run_group(ds):
    import v3_confirm as C
    C.configure(ds)
    bad = []
    for fn in TESTS[ds]:
        t = time.time()
        try:
            fn()
            print(f"PASS  {fn.__name__} ({time.time() - t:.0f}s)", flush=True)
        except BaseException:
            bad.append(fn.__name__)
            print(f"FAIL  {fn.__name__}\n{traceback.format_exc()}", flush=True)
    print("GROUP_RESULT " + json.dumps({"dataset": ds, "checks": len(TESTS[ds]), "failed": bad,
                                        "code": C.code_identity(ds)}), flush=True)
    return 0 if not bad else 1


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--group":
        return run_group(sys.argv[2])
    t0 = time.time()
    groups, ok = [], True
    for ds in TESTS:
        p = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--group", ds], cwd=str(HERE),
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        sys.stdout.write(p.stdout)
        sys.stderr.write(p.stderr[-4000:] if p.returncode else "")
        line = [x for x in p.stdout.splitlines() if x.startswith("GROUP_RESULT ")]
        g = json.loads(line[-1][len("GROUP_RESULT "):]) if line else {"dataset": ds, "failed": ["(crashed)"]}
        groups.append(g)
        ok &= p.returncode == 0 and not g["failed"]
    n = sum(len(v) for v in TESTS.values())
    bad = [f"{g['dataset']}:{x}" for g in groups for x in g["failed"]]
    rec = {"passed": ok, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "checks": n, "failed": bad, "groups": groups,
           "seconds": time.time() - t0}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "SELFTEST_CONFIRM.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(f"SELFTEST CONFIRM {'PASS' if ok else 'FAIL'}: {n - len(bad)}/{n} checks ({time.time() - t0:.0f}s)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
