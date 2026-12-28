# -*- coding: utf-8 -*-
"""Stage 3b checks of EEMARL v3 (CAM-LDS world, one process; test_v3's random stub encoder weights).

  python test_stage3b.py             every check; writes results/SELFTEST_STAGE3B.json

  rule          ZoneStanding with every zone acts exactly as v3_rules.Standing ('+low'); with no zone, as the base
  teacher       the labels of the 3b feature builder are exactly ZoneStanding's actions, tick by tick
  sufficiency   a hand decoder that reads only RULE_IDX_B (Stage 3's rule inputs + the own zone) gives exactly the
                teacher's action, and through v3_headroom.play exactly the teacher's summary (agreement 1)
  actor         a fresh actor depends on RULE_IDX_B only, and BC leaves the extra branch exactly zero
  training      a smoke cell is deterministic (weights and summaries)
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESTS = []


def check(fn):
    TESTS.append(fn)
    return fn


def _setup():
    import v3_setup as V
    V.load("camlds")
    import test_v3 as T
    import v3_headroom as HR
    HR._init("camlds", None)
    T._install_stubs()
    return V, T


def decode_b(x):
    """The teacher's action of ONE honeypot from its RULE_IDX_B inputs only."""
    import numpy as np
    import v3_stage3 as S
    import v3_stage3b as B
    y = np.zeros(S.DIM)
    idx = list(B.RULE_IDX_B)
    y[idx] = np.asarray(x, np.float64)[idx]
    a = S.decode_rule(y)
    me = int(np.argmax(y[S.G_ME:S.G_ME + S.N_AG]))
    if a == 0 and y[S.O0 + S.Z_WANT] < 0.5 and me in B.A_ZONES:
        a = 1
    return a


@check
def test_zone_standing_matches_standing_and_base():
    import numpy as np
    import v3_rules as R
    import v3_setup as V
    import v3_stage3b as B
    w = V.world()
    f = w.dev_folds[0]
    n = 0
    for b in V.dev_bundles(f, 91, 12):
        ads = [w.MA.FrontAdapter(w.cfg, w.crules) for _ in range(4)]
        for ad in ads:
            ad.reset(b)
        r_low = R.build(B.A_BASE + "+low", ads[0].env, w.cfg, f)
        r_all = B.ZoneStanding(R.build(B.A_BASE, ads[1].env, w.cfg, f), range(4))
        r_base = R.build(B.A_BASE, ads[2].env, w.cfg, f)
        r_none = B.ZoneStanding(R.build(B.A_BASE, ads[3].env, w.cfg, f), ())
        rules = [r_low, r_all, r_base, r_none]
        for r in rules:
            r.begin()
        while not ads[0].done:
            acts = [np.asarray(r(ad.env.view())) for r, ad in zip(rules, ads)]
            assert np.array_equal(acts[0], acts[1]) and np.array_equal(acts[2], acts[3]), acts
            for r, ad, a in zip(rules, ads, acts):
                _, _, info, _ = ad.step(a)
                r.observe(info)
            n += 1
        assert all(ad.done for ad in ads)
    print(f"  ZoneStanding(all) = '+low' and ZoneStanding(none) = base on {n} ticks")


@check
def test_labels_are_the_teacher_and_rule_inputs_suffice():
    import numpy as np
    import v3_rules as R
    import v3_setup as V
    import v3_stage3b as B
    w = V.world()
    f = w.dev_folds[0]
    n = stand = 0
    for b in V.dev_bundles(f, 92, 12):
        a1, a2 = w.MA.FrontAdapter(w.cfg, w.crules), w.MA.FrontAdapter(w.cfg, w.crules)
        a1.reset(b)
        a2.reset(b)
        F = B.make_features(a1.env, w.cfg, f)
        T = B.ZoneStanding(R.build(B.A_BASE, a2.env, w.cfg, f), B.A_ZONES)
        F.begin()
        T.begin()
        while not a1.done:
            X, label, act = F.build(a1.env.view())
            t = np.asarray(T(a2.env.view()))
            assert np.array_equal(label, t) and np.array_equal(act, t), (label, t)
            assert [decode_b(x) for x in X] == t.tolist()
            stand += int(sum(1 for i in B.A_ZONES if t[i] == 1 and X[i, B.S3.O0 + B.S3.Z_WANT] < 0.5))
            _, _, i1, _ = a1.step(act)
            _, _, i2, _ = a2.step(t)
            F.observe(i1)
            T.observe(i2)
            n += 1
    assert stand > 0, "no standing decoy was exercised"
    print(f"  labels = ZoneStanding and the RULE_IDX_B decoder = teacher on {n} ticks ({stand} standing decoys)")


@check
def test_decoder_policy_reproduces_the_teacher_through_play():
    import v3_headroom as HR
    import v3_setup as V
    import v3_stage3b as B
    w = V.world()
    f = w.dev_folds[0]
    bundles = V.dev_bundles(f, 98, 24)
    rows_t, _, goals_t = HR.play(B.make_rule(B.A_BASE, B.A_ZONES, f), bundles, f)
    holder = {}

    def make(env):
        holder["p"] = B.BCPolicy(env, w.cfg, f, None, lambda X: [decode_b(x) for x in X])
        return holder["p"]

    rows_s, _, goals_s = HR.play(make, bundles, f)
    assert HR.summary_of(rows_s) == HR.summary_of(rows_t) and goals_s == goals_t
    n = holder["p"].n
    assert n["agent_agree"] == n["agent_ticks"] and n["joint_agree"] == n["ticks"], n
    print("  decoder in the 3b policy wrapper = the teacher's summary through play, agreement 1")


@check
def test_actor_reads_only_rule_inputs_under_bc():
    import numpy as np
    import v3_stage3b as B
    S = B.S3
    torch = S._torch()
    actor = B.make_actor(5)
    g = np.random.default_rng(1)
    X = g.normal(size=(128, S.DIM)).astype(np.float32)
    Y = g.normal(size=(128, S.DIM)).astype(np.float32)
    idx = list(B.RULE_IDX_B)
    Y[:, idx] = X[:, idx]
    opt = torch.optim.Adam(actor.bc_parameters(), lr=1e-2)
    loss = torch.nn.functional.cross_entropy(actor(torch.as_tensor(X)), torch.as_tensor(g.integers(0, 6, 128)))
    opt.zero_grad()
    loss.backward()
    opt.step()
    with torch.no_grad():
        assert torch.equal(actor(torch.as_tensor(X)), actor(torch.as_tensor(Y)))
        assert float(actor.extra_logits(torch.as_tensor(Y)).abs().max()) == 0.0
    Z = X.copy()
    Z[:, S.G_ME:S.G_ME + S.N_AG] = 0.0
    Z[:, S.G_ME + 3] = 1.0
    with torch.no_grad():
        assert not torch.equal(actor(torch.as_tensor(X)), actor(torch.as_tensor(Z))), "own zone not read"
    print(f"  the 3b actor reads its {B.RULE_DIM_B} rule inputs (own zone included); extra branch zero under BC")


@check
def test_smoke_cell_is_deterministic():
    import v3_setup as V
    import v3_stage3b as B
    f = V.world().dev_folds[0]
    with tempfile.TemporaryDirectory(prefix="v3_stage3b_test_") as tmp:
        r1 = B.run_cell(f, 10, Path(tmp) / "a", smoke=True)
        r2 = B.run_cell(f, 10, Path(tmp) / "b", smoke=True)
    for k in ("weights_sha256", "student", "teacher_summary", "agreement", "bundle_keys_sha256"):
        assert r1[k] == r2[k], k
    print(f"  two smoke cells identical (weights {r1['weights_sha256'][:12]})")


def main():
    t0 = time.time()
    V, _ = _setup()
    import v3_stage3b as B
    bad = []
    for fn in TESTS:
        t = time.time()
        try:
            fn()
            print(f"PASS  {fn.__name__} ({time.time() - t:.0f}s)", flush=True)
        except BaseException:
            bad.append(fn.__name__)
            print(f"FAIL  {fn.__name__}\n{traceback.format_exc()}", flush=True)
    ok = not bad
    rec = {"passed": ok, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "checks": len(TESTS), "failed": bad,
           "code": B.code_identity(), "seconds": time.time() - t0}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "SELFTEST_STAGE3B.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(f"SELFTEST STAGE 3B {'PASS' if ok else 'FAIL'}: {len(TESTS) - len(bad)}/{len(TESTS)} checks "
          f"({time.time() - t0:.0f}s)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
