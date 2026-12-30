# -*- coding: utf-8 -*-
"""Self-tests of v3_gpu (encoder study, GPU update), on any computer: with the CPU as its device, v3_gpu's update path
equals the frozen v3_stage4.ppo_update bit for bit, and a whole smoke cell equals the frozen one; slots; records;
the probe's processes with the CPU standing in for the GPU. (The GPU itself is checked by `v3_gpu.py --probe` on the
computer that has it.)

  python test_gpu.py        -> results/SELFTEST_GPU.json
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import v3_setup as V  # noqa: E402  first
import v3_gpu as G

RESULTS = []
DATASET = "camlds"


def check(name, ok, detail=""):
    RESULTS.append({"test": name, "passed": bool(ok), "detail": str(detail)})
    print(f"{'PASS' if ok else 'FAIL'} {name}{': ' + str(detail) if detail else ''}", flush=True)


def _eq(a, b):
    """Exact equality of nested optimizer states / dicts of tensors and numbers."""
    import torch
    if isinstance(a, torch.Tensor) or isinstance(b, torch.Tensor):
        return isinstance(a, torch.Tensor) and isinstance(b, torch.Tensor) and a.shape == b.shape and \
            a.dtype == b.dtype and bool(torch.equal(a, b))
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(_eq(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return isinstance(b, (list, tuple)) and len(a) == len(b) and all(_eq(x, y) for x, y in zip(a, b))
    return a == b


def same_pack(p, q):
    """What differs between two packs after their updates (empty: nothing)."""
    import torch
    bad = []
    for k in ("actor", "critic"):
        if not all(torch.equal(x, y) for x, y in zip(p[k].parameters(), q[k].parameters())):
            bad.append(f"{k} weights")
    for k in ("opt_a", "opt_c"):
        if not _eq(p[k].state_dict(), q[k].state_dict()):
            bad.append(f"{k} state")
    if (p["vnorm"].m, p["vnorm"].m2, p["vnorm"].debias) != (q["vnorm"].m, q["vnorm"].m2, q["vnorm"].debias):
        bad.append("value normaliser")
    if not torch.equal(p["gen"].get_state(), q["gen"].get_state()):
        bad.append("random generator")
    return bad


def update_cases(S4):
    frozen = G.STATE["frozen"] or S4.ppo_update
    via = lambda *a: G.ppo_on("cpu", *a)
    small = G.synthetic(DATASET, n_envs=16)
    hp = small["hp"]
    cases = [("1 minibatch, actor trained, 2 updates in a row", small, dict(hp), True, 2),
             ("4 minibatches, actor trained", small, dict(hp, n_minibatch=4), True, 1),
             ("actor frozen (critic warm-up)", small, dict(hp), False, 1)]
    for name, s, h, train_actor, n_upd in cases:
        p, q = G.fresh(s), G.fresh(s)
        sp = [G.one_update(frozen, p, s, h, 0.1, train_actor) for _ in range(n_upd)]
        sq = [G.one_update(via, q, s, h, 0.1, train_actor) for _ in range(n_upd)]
        bad = same_pack(p, q) + ([] if sp == sq else ["statistics"])
        check(f"update, CPU as the device = frozen bit for bit: {name} ({h['ppo_epochs']} epochs, "
              f"{s['adv'].size} rows)", not bad, "; ".join(bad) or f"loss_v {sp[-1]['loss_v']:.6f}")
    full = G.synthetic(DATASET)
    p, q = G.fresh(full), G.fresh(full)
    t0 = time.time()
    sp = G.one_update(frozen, p, full)
    t1 = time.time()
    sq = G.one_update(via, q, full)
    bad = same_pack(p, q) + ([] if sp == sq else ["statistics"])
    check(f"update, CPU as the device = frozen bit for bit: a real update's size ({full['adv'].size} rows, "
          f"{full['hp']['ppo_epochs']} epochs)", not bad, "; ".join(bad) or f"frozen {t1 - t0:.1f} s, "
                                                                           f"this path {time.time() - t1:.1f} s")


def slot_cases():
    keep = {k: os.environ.get(k) for k in (G.ENV_DEVICE, G.ENV_SLOTS, G.ENV_SLOT_DIR, G.ENV_EMULATE)}
    tmp = Path(tempfile.mkdtemp(prefix="v3_gpu_test_slots_"))
    real = os.getpid
    try:
        os.environ.pop(G.ENV_EMULATE, None)
        os.environ.update({G.ENV_DEVICE: "cuda", G.ENV_SLOTS: "2", G.ENV_SLOT_DIR: str(tmp / "slots")})
        G.clear_slots()
        a, a2 = G.claim(), G.claim()
        os.getpid = lambda: 999_991
        b = G.claim()
        os.getpid = lambda: 999_992
        c = G.claim()
        os.getpid = real
        files = sorted(f.name for f in (tmp / "slots").iterdir())
        check("slots: two of three processes get the GPU, a process keeps its slot",
              (a, a2, b, c) == ("cuda", "cuda", "cuda", "cpu") and files == ["slot0.pid", "slot1.pid"],
              f"{(a, a2, b, c)}, {files}")
        G.clear_slots()
        check("slots: emptied before a pool", list((tmp / "slots").iterdir()) == [])
        os.environ[G.ENV_SLOTS] = "0"
        d0 = G.claim()
        os.environ[G.ENV_SLOTS] = "2"
        os.environ[G.ENV_DEVICE] = "cpu"
        d1 = G.claim()
        check("slots: none without V3_DEVICE=cuda or without slots", (d0, d1) == ("cpu", "cpu"), (d0, d1))
    finally:
        os.getpid = real
        for k, v in keep.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)


def dispatch_case(S4):
    """V3_DEVICE=cuda but no free slot: the worker runs the frozen CPU function itself."""
    keep = {k: os.environ.get(k) for k in (G.ENV_DEVICE, G.ENV_SLOTS, G.ENV_SLOT_DIR, G.ENV_EMULATE)}
    tmp = Path(tempfile.mkdtemp(prefix="v3_gpu_test_dispatch_"))
    try:
        os.environ.pop(G.ENV_EMULATE, None)
        os.environ.update({G.ENV_DEVICE: "cuda", G.ENV_SLOTS: "0", G.ENV_SLOT_DIR: str(tmp)})
        G.STATE["device"] = None
        s = G.synthetic(DATASET, n_envs=8)
        p, q = G.fresh(s), G.fresh(s)
        sp = G.one_update(G.STATE["frozen"], p, s)
        sq = G.one_update(G.ppo_update_dev, q, s)
        bad = same_pack(p, q) + ([] if sp == sq else ["statistics"])
        check("no slot free: the frozen CPU update runs (device recorded as cpu)",
              not bad and G.STATE["device"] == "cpu" and G.record()["device"] == "cpu", "; ".join(bad))
    finally:
        G.STATE["device"] = None
        for k, v in keep.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)


def smoke_cell_case(C, S4):
    """A whole smoke cell (BC start, training with its updates, evaluation, selection) through v3_gpu's path with the
    CPU as its device equals the frozen cell; the cell's DEVICE.json is written."""
    tmp = Path(tempfile.mkdtemp(prefix="v3_gpu_test_cell_"))
    try:
        C.run_starts(DATASET, tmp, 1, smoke=True)
        fold, seed = C.SMOKE["folds"][DATASET][0], C.SMOKE["seeds"][0]
        out = {}
        for k in ("frozen", "gpu_path"):
            d = tmp / k / "cell"
            job = ("mappo_cf", fold, seed, str(d), True, str(C.start_root(tmp)))
            G.STATE["device"] = None
            if k == "frozen":
                S4.ppo_update = G.STATE["frozen"]
                try:
                    G.STATE["cell_job"](job)
                finally:
                    S4.ppo_update = G.ppo_update_dev
            else:
                G.cell_job(job)
            out[k] = (json.loads((d / "result.json").read_text("utf-8")), d)
        strip = lambda r: {k: ([{a: b for a, b in x.items() if not a.startswith("seconds")} for x in v]
                               if k == "diagnostics" else v) for k, v in r.items() if k != "seconds"}
        a, b = strip(out["frozen"][0]), strip(out["gpu_path"][0])
        diff = sorted(k for k in a if a[k] != b.get(k))
        check("smoke cell through v3_gpu (CPU as the device) = frozen cell (weights, curve, scores, diagnostics)",
              not diff and a["weights_sha256"] == b["weights_sha256"], diff or a["weights_sha256"][:12])
        dev = out["gpu_path"][1] / "DEVICE.json"
        rec = json.loads(dev.read_text("utf-8")) if dev.exists() else {}
        check("the cell's DEVICE.json says where its updates ran",
              rec.get("device") == "cpu" and rec.get("gpu_code_path_on_cpu") is True and
              not (out["frozen"][1] / "DEVICE.json").exists(), rec)
    finally:
        G.STATE["device"] = None
        shutil.rmtree(tmp, ignore_errors=True)


def fake_probe_case():
    """The probe end to end with the CPU standing in for the GPU (V3_GPU_FAKE_CUDA=1): two processes started,
    ready, timed together; slots and workers computed; the record written. The CUDA calls are checked on the GPU's
    own computer by the real probe."""
    keep = os.environ.get(G.ENV_FAKE)
    tmp = Path(tempfile.mkdtemp(prefix="v3_gpu_test_probe_"))
    try:
        os.environ[G.ENV_FAKE] = "1"
        r = G.probe(DATASET, 2, tmp / "GPU_PROBE.json", n_child=1)
        on_disk = json.loads((tmp / "GPU_PROBE.json").read_text("utf-8"))
        check("probe with a fake GPU: processes started and timed together, slots and workers set, record written",
              r["ok"] and on_disk["ok"] and r["slots"] >= 1 and r["workers"] >= r["slots"] and r["k_processes"] >= 1
              and r["relative_difference"] == {"actor": 0.0, "critic": 0.0} and r["fake_gpu_test"] is True,
              {k: r.get(k) for k in ("k_processes", "slots", "workers", "why")})
    finally:
        G.STATE["gpu_name"] = None
        if keep is None:
            os.environ.pop(G.ENV_FAKE, None)
        else:
            os.environ[G.ENV_FAKE] = keep
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    t0 = time.time()
    import v3_confirm as C
    import v3_stage4 as S4
    C.configure(DATASET)
    os.environ.pop(G.ENV_DEVICE, None)
    os.environ[G.ENV_EMULATE] = "cpu"
    orig = (S4.ppo_update, C._cell_job, C._pool)
    G.apply()
    G.apply()
    check("apply: replaces Stage 4's update, the cell job and the pool once (a second call changes nothing)",
          (S4.ppo_update, C._cell_job, C._pool) == (G.ppo_update_dev, G.cell_job, G.pool) and
          (G.STATE["frozen"], G.STATE["cell_job"], G.STATE["pool"]) == orig and bool(os.environ.get(G.ENV_SLOT_DIR)))
    ident = G.identity()
    check("identity names this file and the device policy", ident["gpu_file"] == G._FILE_SHA and
          ident["emulated"] is True and ident["device_policy"] == "cpu", ident)
    update_cases(S4)
    slot_cases()
    dispatch_case(S4)
    smoke_cell_case(C, S4)
    fake_probe_case()
    ok = all(r["passed"] for r in RESULTS)
    out = {"version": G.VERSION, "passed": ok, "n": len(RESULTS), "tests": RESULTS, "seconds": time.time() - t0,
           "written": time.strftime("%Y-%m-%dT%H:%M:%S")}
    (V.RESULTS / "SELFTEST_GPU.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"{sum(r['passed'] for r in RESULTS)}/{len(RESULTS)} {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
