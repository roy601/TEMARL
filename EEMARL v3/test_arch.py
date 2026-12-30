# -*- coding: utf-8 -*-
"""Self-tests of v3_arch (encoder study): the numpy predictor equals the torch network, causality, state trees.

  python test_arch.py        -> results/SELFTEST_ARCH.json
"""
from __future__ import annotations

import copy
import json
import sys
import time

import numpy as np

import v3_setup as V  # noqa: E402  first
import v3_arch as A
import v3_encoder as X

NT, NP = 7, 4
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append({"test": name, "passed": bool(ok), "detail": str(detail)})
    print(f"{'PASS' if ok else 'FAIL'} {name}{': ' + str(detail) if detail else ''}", flush=True)


def scorer(labels):
    k = tuple(sorted(labels))
    rng = np.random.default_rng(abs(hash(k)) % (2 ** 32))
    return rng.uniform(0, 1, 6)


def history(rng, L):
    cmds, zones = [], []
    for _ in range(L):
        cmds.append(tuple(sorted(set(int(t) for t in rng.integers(0, NT, rng.integers(1, 3))))))
        zones.append(int(rng.integers(0, NP)))
    return cmds, zones


def torch_scores(net, cmds, zones):
    torch = X._torch()
    x = np.stack([X.features(c, z, j > 0 and z != zones[j - 1], j, NT, NP) for j, (c, z) in enumerate(zip(cmds, zones))])
    ls = np.stack([scorer(c) for c in cmds])
    with torch.no_grad():
        o = net(torch.from_numpy(x[None].astype(np.float32)), torch.from_numpy(ls[None].astype(np.float32)))
    return o["score"][0].numpy(), o["goal"][0].numpy()


def build(arch, seeds=(0, 1)):
    nets = [A.make_net_for(arch)(NT + NP + 2, NT, s).eval() for s in seeds]
    W, _ = X.export(nets)
    W["arch_code"] = np.array([A.ARCH_CODE[arch]], np.float32)
    return nets, W


def main():
    t0 = time.time()
    rng = np.random.default_rng(7)
    Cls = A.predictor_class()
    shas = {}
    for arch in A.ARCHS:
        nets, W = build(arch)
        P = Cls(W, scorer, NT, NP)
        shas[arch] = P.sha
        cmds, zones = history(rng, 23)
        pred = P.run(cmds, zones)
        ts = np.mean([torch_scores(n, cmds, zones)[0] for n in nets], 0)
        diff = max(abs(np.asarray(p["score"]) - ts[j]).max() for j, p in enumerate(pred) if not p["novel"])
        check(f"{arch}: numpy predictor = torch network (score head, ensemble mean)", diff < 1e-5, f"max {diff:.2e}")
        sig = lambda z: 1 / (1 + np.exp(-z))
        tg = np.mean([sig(torch_scores(n, cmds, zones)[1]) for n in nets], 0)
        dg = max(abs(p["goal"] - tg[j]) for j, p in enumerate(pred))
        check(f"{arch}: goal head equal", dg < 1e-5, f"max {dg:.2e}")
        c2, z2 = list(cmds[:10]) + history(rng, 13)[0], list(zones[:10]) + history(rng, 13)[1]
        Q = Cls(W, scorer, NT, NP)
        pr2 = Q.run(c2, z2)
        same = all(np.allclose(pred[j]["score"], pr2[j]["score"], atol=0, rtol=0) for j in range(10))
        check(f"{arch}: causal (rows 0-9 do not depend on later commands)", same)
        R = copy.copy(P)
        R.reset()
        pr3 = R.run(cmds, zones)
        check(f"{arch}: copy + reset gives an empty tree and the same predictions",
              len(P.nodes) > 1 and all(np.allclose(a["score"], b["score"]) for a, b in zip(pred, pr3)))
        n_before = len(P.nodes)
        P.run(cmds, zones)
        check(f"{arch}: a repeated history reuses the tree", len(P.nodes) == n_before)
        keep = [P.tree[k] for k in list(P.tree)[-3:]]
        P.nodes = [P.nodes[0]] + [P.nodes[n] for n in keep]
        P.tree = {}
        last = P.full(len(P.nodes) - 1)
        check(f"{arch}: compaction keeps a node's state (as v3_stage4.compact)",
              np.allclose(last["score"], pred[-1]["score"]))
        params = sum(p.numel() for n, p in nets[0].named_parameters() if n.startswith(("lstm", "blocks", "lnf")))
        check(f"{arch}: recurrent-part parameters", params in (33280, 33600), params)
        nets[0].train()
        torch = X._torch()
        x = torch.zeros(2, 5, NT + NP + 2)
        o = nets[0](x, torch.zeros(2, 5, 6))
        check(f"{arch}: trains (finite outputs in train mode)", bool(torch.isfinite(o["score"]).all()))
    check("the two architectures have different weight fingerprints", shas["lstm"] != shas["transformer"])
    _, W = build("lstm")
    W.pop("arch_code")
    try:
        Cls(W, scorer, NT, NP)
        check("weights without arch_code are refused", False)
    except ValueError:
        check("weights without arch_code are refused", True)
    ok = all(r["passed"] for r in RESULTS)
    out = {"version": A.VERSION, "passed": ok, "n": len(RESULTS), "tests": RESULTS, "seconds": time.time() - t0,
           "written": time.strftime("%Y-%m-%dT%H:%M:%S")}
    (V.RESULTS / "SELFTEST_ARCH.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"{sum(r['passed'] for r in RESULTS)}/{len(RESULTS)} {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
