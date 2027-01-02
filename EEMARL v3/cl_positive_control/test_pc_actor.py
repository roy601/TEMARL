# -*- coding: utf-8 -*-
"""Checks of pc_actor.py (CasinoLimit world; one process). Any computer, ~3-6 min with the smoke.

  1 switches off   the view, features, Stage 3 module and start loader are the frozen ones
  2 view          switch on: same keys and values as the frozen view, carries its environment; copies are plain dicts
  3 columns       the pact columns = each attack's 'now', current command's techniques, zone and goal flag, read
                  directly from the simulator, at every tick of two development bundles
  4 features      pact features = the frozen features + the pact columns (the frozen part identical)
  5 widen         the widened actor gives the BC actor's logits exactly (extra branch at zero, and with random
                  weights when the new columns are zero: the columns sit where the frozen ones do not)
  6 smoke         tiny starts and both arms; every cell's start scores exactly as its Stage 3b result; both actors
                  train (the pact one widened); 5 also checks that the new columns get gradients
  7 GPU path      the same smoke through v3_gpu's update code with the CPU as its device

  python test_pc_actor.py [--fast] [--out results/<tag>/SELFTEST_PC.json]
"""
from __future__ import annotations

import argparse
import copy
import json
import pickle
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pc_actor as PC  # noqa: E402  (imports v3_setup first)

import numpy as np  # noqa: E402

RESULTS = []


def check(name):
    def deco(fn):
        def run():
            t0 = time.time()
            try:
                fn()
                RESULTS.append({"check": name, "passed": True, "seconds": time.time() - t0})
                print(f"PASS {name} ({time.time() - t0:.1f}s)", flush=True)
            except Exception as e:  # noqa: BLE001
                RESULTS.append({"check": name, "passed": False, "error": repr(e), "seconds": time.time() - t0})
                print(f"FAIL {name}: {e!r}", flush=True)
                traceback.print_exc()
        run.__name__ = fn.__name__
        return run
    return deco


def _adapter(fold="CL1", seed=10, k=0):
    w = PC.V.world()
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    b = PC.V.dev_bundles(fold, seed, 2)[k]
    ad.reset(b)
    return ad


@check("1 switches off = frozen code")
def t_off():
    import v3_stage3 as S3M
    import v3_stage3b as S3B
    import v3_stage4 as S4
    assert not PC.STATE["on"]
    ad = _adapter()
    v = ad.env.view()
    assert type(v) is dict, type(v)
    assert PC.STATE["frozen"]["view"](ad.env) == v
    assert S4.S3() is S3M
    w = PC.V.world()
    f = S3B.make_features(ad.env, w.cfg, "CL1")
    assert type(f) is S3B.Features, type(f)


@check("2 view with the switch on")
def t_view():
    ad = _adapter()
    with PC.pact_on():
        v = ad.env.view()
    assert isinstance(v, PC._View) and v.env is ad.env
    frozen = PC.STATE["frozen"]["view"](ad.env)
    assert dict(v) == frozen and list(v.keys()) == list(frozen.keys())
    for c in (copy.copy(v), copy.deepcopy(v), pickle.loads(pickle.dumps(v))):
        assert type(c) is dict and c == frozen


def _direct(env):
    """The pact columns computed here from the simulator (not through privileged_block)."""
    w = PC.V.world()
    NT, NP, NS = w.AD.NT, w.AD.NP, w.AD.N_SLOTS
    out = np.zeros(NS * (2 + NT + NP), np.float32)
    D = 2 + NT + NP
    for k, s in enumerate(env.streams):
        sp, t = s.spec, s.t
        if s.done or t >= sp.horizon:
            continue
        b = k * D
        out[b] = float(s.offset <= env.T)
        for tau in sp.commands[t]:
            out[b + 1 + int(tau)] = 1.0
        z = int(s.pending) if s.pending >= 0 else int(sp.positions[t])
        if z >= 0:
            out[b + 1 + NT + z] = 1.0
        out[b + 1 + NT + NP] = float(bool(sp.goal_cmd[t]))
    return out


@check("3 pact columns = the current commands, every tick")
def t_columns():
    w = PC.V.world()
    assert PC.STATE["width"] == w.AD.N_SLOTS * (2 + w.AD.NT + w.AD.NP), PC.STATE["width"]
    ticks, nonzero = 0, 0
    for k in range(2):
        ad = _adapter(k=k)
        rng = np.random.default_rng(k)
        while not ad.done:
            p = PC.priv_rows(ad.env)
            assert np.array_equal(p, _direct(ad.env)), f"bundle {k} tick {ticks}"
            nonzero += int(p.any())
            ad.step(rng.integers(0, 6, size=4).tolist())
            ticks += 1
    assert ticks > 50 and nonzero > 10, (ticks, nonzero)


@check("4 pact features = frozen features + pact columns")
def t_features():
    import v3_stage3 as S3M
    import v3_stage3b as S3B
    w = PC.V.world()
    ad = _adapter()
    f0 = S3B.make_features(ad.env, w.cfg, "CL1")
    with PC.pact_on():
        f1 = S3B.make_features(ad.env, w.cfg, "CL1")
    assert isinstance(f1, PC.STATE["features_class"])
    rng, n = np.random.default_rng(3), 0
    while not ad.done and n < 60:
        X0, l0, a0 = f0.build(PC.STATE["frozen"]["view"](ad.env))
        with PC.pact_on():
            X1, l1, a1 = f1.build(ad.env.view())
        assert X0.shape == (4, S3M.DIM) and X1.shape == (4, S3M.DIM + PC.STATE["width"])
        assert np.array_equal(X1[:, :S3M.DIM], X0) and np.array_equal(l0, l1) and np.array_equal(a0, a1)
        assert np.array_equal(X1[0, S3M.DIM:], PC.priv_rows(ad.env)) and (X1[:, S3M.DIM:] == X1[0, S3M.DIM:]).all()
        r, d, info, _ = ad.step(rng.integers(0, 6, size=4).tolist())
        f0.observe(info)
        f1.observe(info)
        n += 1
    assert n >= 20


@check("5 widened actor = BC actor exactly")
def t_widen():
    import v3_stage3 as S3M
    import v3_stage3b as S3B
    import v3_stage4 as S4
    torch = S4._torch()
    P, D0 = PC.STATE["width"], S3M.DIM
    a = S3B.make_actor(10)
    b = PC.widen(a, 10)
    rng = np.random.default_rng(5)
    X = torch.as_tensor(rng.random((64, D0 + P)).astype(np.float32))
    with torch.no_grad():
        assert torch.equal(a(X[:, :D0]), b(X)), "extra branch at zero: logits differ"
        last = a.extra[-1]
        last.weight.normal_()
        last.bias.normal_()
        b2 = PC.widen(a, 10)
        Z = X.clone()
        Z[:, D0:] = 0.0
        ya, yb = a(X[:, :D0]), b2(Z)
        assert torch.allclose(ya, yb, rtol=0, atol=1e-5), float((ya - yb).abs().max())
        assert not torch.allclose(b2(X), yb), "the new columns change nothing"
    assert b.extra[0].in_features == a.extra[0].in_features + P
    b3 = PC.widen(S3B.make_actor(11), 11)                 # learnable: the last layer first, then the new columns
    loss = (b3(X) * torch.as_tensor(rng.normal(size=(64, 6)).astype(np.float32))).sum()
    loss.backward()
    assert float(b3.extra[-1].weight.grad.abs().max()) > 0
    with torch.no_grad():
        b3.extra[-1].weight.normal_()
    b3.zero_grad()
    (b3(X) * torch.as_tensor(rng.normal(size=(64, 6)).astype(np.float32))).sum().backward()
    cut = S3M.S0 + S3M.M_DIM
    assert float(b3.extra[0].weight.grad[:, cut:cut + P].abs().max()) > 0, "no gradient on the new columns"
    c = PC.widen(S3B.make_actor(10), 10)
    assert all(torch.equal(p, q) for p, q in zip(b.parameters(), c.parameters())), "widening is not deterministic"


def _learned(tmp):
    """The pact cell trained its (widened) actor; the chosen checkpoint may be the start, so the training is read
    from the update diagnostics."""
    import v3_stage3 as S3M
    import v3_stage4 as S4
    torch = S4._torch()
    out = []
    sd = torch.load(PC.cell_dir(tmp, PC.PACT, "CL1", 10) / "actor.pt", weights_only=True)
    sc = torch.load(PC.cell_dir(tmp, PC.CONTROL, "CL1", 10) / "actor.pt", weights_only=True)
    if sd["extra.0.weight"].shape[1] != sc["extra.0.weight"].shape[1] + PC.STATE["width"]:
        out.append("the pact actor is not the widened one")
    for arm in PC.ARMS:
        r = json.loads((PC.cell_dir(tmp, arm, "CL1", 10) / "result.json").read_text("utf-8"))
        tr = [d for d in r["diagnostics"] if d["actor_trained"]]
        if not tr or not all(d["grad_actor"] > 0 for d in tr):
            out.append(f"{arm}: the actor was not trained")
        if r["values"]["critic_width"] != S4.critic_width(True) + (PC.STATE["width"] if arm == PC.PACT else 0):
            out.append(f"{arm}: critic width {r['values']['critic_width']}")
    return out


@check("6 smoke: starts and both arms, exact starts, actors trained")
def t_smoke():
    probs = PC.smoke(_learned)
    assert not probs, probs


@check("7 smoke with the GPU code path (CPU as its device)")
def t_smoke_gpu_path():
    import os
    import v3_gpu as G
    import v3_stage4 as S4
    os.environ[G.ENV_EMULATE] = "cpu"
    try:
        G.apply()
        assert S4.ppo_update is G.ppo_update_dev

        def dev(tmp):
            out = []
            for arm in PC.ARMS:
                d = json.loads((PC.cell_dir(tmp, arm, "CL1", 10) / "DEVICE.json").read_text("utf-8"))
                if not d.get("gpu_code_path_on_cpu"):
                    out.append(f"{arm}: the GPU code path did not run")
            return out + _learned(tmp)
        probs = PC.smoke(dev)
        assert not probs, probs
    finally:
        os.environ.pop(G.ENV_EMULATE, None)
        if G.STATE["frozen"] is not None:
            S4.ppo_update = G.STATE["frozen"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast", action="store_true", help="skip the smoke")
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    t0 = time.time()
    PC.configure()
    for t in (t_off, t_view, t_columns, t_features, t_widen) + (() if a.fast else (t_smoke, t_smoke_gpu_path)):
        t()
    ok = all(r["passed"] for r in RESULTS)
    rec = {"version": PC.VERSION, "passed": ok, "checks": RESULTS, "seconds": time.time() - t0,
           "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "code": PC.code_identity()}
    if a.out:
        p = Path(a.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(f"{sum(r['passed'] for r in RESULTS)}/{len(RESULTS)} checks pass ({time.time() - t0:.0f}s)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
