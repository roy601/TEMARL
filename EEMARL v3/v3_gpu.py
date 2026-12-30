# -*- coding: utf-8 -*-
"""EEMARL v3 encoder study: Stage 4's PPO update on a GPU (the study owner's choice of 2026-12-30; exploratory).

Why. About 70% of a cell's time is v3_stage4.ppo_update: one full batch of 16,384 rows (64 environments x 64 ticks x
4 honeypots), 10 or 15 epochs, on the CPU with one thread per process. Everything else stays on the CPU, unchanged:
the simulator, the features, the encoder predictor, the counterfactual branches, the evaluations, the BC starts and
the opening.

What changes. Only where the update's arithmetic runs. ppo_on does the frozen function's CPU part exactly as it is
(the tensors, the value-scale update, the value normalisation, the advantage normalisation), copies the actor, the
start, the critic and both Adam states to the GPU, runs the same epochs there, and copies the weights and the Adam
states back. The minibatch permutation still comes from the cell's CPU generator, so the random numbers are drawn
exactly as on the CPU. On the GPU: float32 without TF32, deterministic algorithms during the update. GPU sums are not
the CPU's sums bit for bit, so a GPU cell is a different, equally valid run of the same training, not a copy of a CPU
cell. Every cell records its device in DEVICE.json next to its result.

Hybrid. At most V3_GPU_SLOTS processes use the GPU (the probe sets the number from the GPU's free memory and from
measured update times); the other workers keep the frozen CPU update. A worker takes a slot at its first update (a
PID file in V3_GPU_SLOT_DIR, emptied before each process pool) and keeps it, so all of its cells use one device.

Checks.
  test_gpu.py  any computer: this file's update, run with the CPU as its device, equals the frozen ppo_update bit
               for bit (weights, Adam states, value normaliser, random generator, statistics; 1 and 4 minibatches,
               actor frozen or trained, two updates in a row), and a whole smoke cell equals the frozen one; slots
  --probe      on the computer with the GPU (Run-Arch.ps1 -Device cuda runs it first and stops if it fails): CUDA,
               one update on the CPU and on the GPU from the same state (the two weight changes must agree within 1%),
               GPU memory per process, K processes updating at once, the number of slots, the expected speed-up

  python v3_gpu.py --probe --dataset camlds --workers 26 --out results/<root>/GPU_PROBE.json
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

import v3_setup as V  # noqa: E402  first

VERSION = "EEMARL v3 gpu update 0.1 (2026-12-30)"
HERE = V.HERE
_FILE_SHA = hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
ENV_DEVICE = "V3_DEVICE"            # "cuda": workers may use the GPU; anything else: the frozen CPU update
ENV_SLOTS = "V3_GPU_SLOTS"          # how many processes may use the GPU at once
ENV_SLOT_DIR = "V3_GPU_SLOT_DIR"    # the slots' PID files
ENV_EMULATE = "V3_GPU_EMULATE"      # tests only: "cpu" runs this file's update path with the CPU as its device
ENV_FAKE = "V3_GPU_FAKE_CUDA"       # tests only: "1" lets the probe run on a computer without a GPU (the CPU stands in)
CUBLAS = ("CUBLAS_WORKSPACE_CONFIG", ":4096:8")      # deterministic cuBLAS (set before the first CUDA call)
MAX_REL = 0.01                      # probe: |GPU change - CPU change| / |CPU change| of one update, actor and critic
CELL_GB = 1.5                       # host memory of one cell worker (Run-Arch.ps1's figure)
KEYS = ("loss_pi", "loss_v", "entropy", "approx_kl", "clip_frac", "kl_start", "grad_actor", "grad_critic")
STATE = {"device": None, "frozen": None, "cell_job": None, "pool": None, "gpu_name": None}


def wanted():
    return os.environ.get(ENV_DEVICE, "cpu") == "cuda"


def emulated():
    return os.environ.get(ENV_EMULATE) == "cpu"


# ── slots ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def slot_dir():
    d = os.environ.get(ENV_SLOT_DIR)
    return Path(d) if d else None


def clear_slots():
    d = slot_dir()
    if d is not None:
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True, exist_ok=True)


def claim():
    """'cuda' if this process holds (or now takes) one of the V3_GPU_SLOTS slots, else 'cpu'."""
    n, d = int(os.environ.get(ENV_SLOTS, "0") or 0), slot_dir()
    if not wanted() or n <= 0 or d is None:
        return "cpu"
    d.mkdir(parents=True, exist_ok=True)
    me = str(os.getpid())
    for k in range(n):
        f = d / f"slot{k}.pid"
        try:
            fd = os.open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                if f.read_text().strip() == me:
                    return "cuda"
            except OSError:
                pass
            continue
        os.write(fd, me.encode())
        os.close(fd)
        return "cuda"
    return "cpu"


class _FakeCuda:
    """Tests only (V3_GPU_FAKE_CUDA=1): the few torch.cuda calls of the probe, with the CPU in the GPU's place."""
    is_available = staticmethod(lambda: True)
    get_device_name = staticmethod(lambda i=0: "fake GPU (the CPU; test)")
    synchronize = staticmethod(lambda: None)
    reset_peak_memory_stats = staticmethod(lambda: None)
    empty_cache = staticmethod(lambda: None)
    max_memory_reserved = staticmethod(lambda: 300 * 2 ** 20)
    mem_get_info = staticmethod(lambda: (8 * 2 ** 30, 12 * 2 ** 30))


def fake():
    return os.environ.get(ENV_FAKE) == "1"


def _cuda():
    import torch
    return _FakeCuda if fake() else torch.cuda


def _gpu():
    return "cpu" if fake() else "cuda"


def setup_cuda():
    os.environ.setdefault(*CUBLAS)
    import torch
    if not _cuda().is_available():
        raise RuntimeError(f"{ENV_DEVICE}=cuda but torch {torch.__version__} sees no CUDA GPU")
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    STATE["gpu_name"] = _cuda().get_device_name(0)


def device():
    """This process's update device, decided at its first update: 'cuda', 'cpu' or 'emulate' (tests)."""
    if STATE["device"] is None:
        if emulated():
            STATE["device"] = "emulate"
        else:
            STATE["device"] = claim()
            if STATE["device"] == "cuda":
                setup_cuda()
    return STATE["device"]


def record():
    d = STATE["device"]
    return {"device": {"emulate": "cpu", None: "none (no update in this process)"}.get(d, d),
            "gpu_code_path_on_cpu": d == "emulate", "gpu": STATE["gpu_name"] if d == "cuda" else None,
            "gpu_slots": int(os.environ.get(ENV_SLOTS, "0") or 0), "gpu_update": VERSION, "gpu_file": _FILE_SHA,
            "pid": os.getpid(), "computer": platform.node()}


# ── the update ────────────────────────────────────────────────────────────────────────────────────────────────────
def _replica(module, opt, D):
    rep = copy.deepcopy(module).to(D)
    ro = type(opt)(rep.parameters(), **opt.defaults)
    ro.load_state_dict(opt.state_dict())
    return rep, ro


def _copy_back(module, opt, rep, ro):
    import torch
    with torch.no_grad():
        for p, q in zip(module.parameters(), rep.parameters()):
            p.copy_(q.detach().to("cpu"))
    opt.load_state_dict(ro.state_dict())


def _epochs(D, actor, start, critic, opt_a, opt_c, X, act, logp, C, v_old, target, ad, N, hp, kl_coef, train_actor,
            gen):
    """The frozen function's epochs, on device D, with replicas of the networks and optimizers (copied back)."""
    import v3_stage4 as S4
    torch = S4._torch()
    F = torch.nn.functional
    trainer, M = V.world().C.trainer, V.world().C.M
    ra, oa = _replica(actor, opt_a, D)
    rc, oc = _replica(critic, opt_c, D)
    rs = copy.deepcopy(start).to(D)
    X, act, logp, C, v_old, target, ad = (x.to(D) for x in (X, act, logp, C, v_old, target, ad))
    with torch.no_grad():
        p0 = torch.softmax(rs(X), -1)
        lp0 = torch.log(p0.clamp_min(1e-30))
    out = dict.fromkeys(KEYS, 0.0)
    n = 0
    for _ in range(hp["ppo_epochs"]):
        for ix in trainer.minibatches(torch.randperm(N, generator=gen), hp["n_minibatch"]):
            if len(ix) == N:
                g = (lambda v: v)
            else:
                ixd = ix.to(D)
                g = (lambda v, ixd=ixd: v[ixd])
            lp_all = torch.log_softmax(ra(g(X)), -1)
            new = lp_all.gather(-1, g(act).unsqueeze(-1)).squeeze(-1)
            ent = -(lp_all.exp() * lp_all).sum(-1)
            kl0 = (g(p0) * (g(lp0) - lp_all)).sum(-1).mean()
            ga = torch.zeros((), device=D)
            if train_actor:
                loss = M.clipped_policy_loss(new, g(logp), g(ad), ent, hp["clip"], hp["entropy_coef"]) + kl_coef * kl0
                oa.zero_grad(set_to_none=True)
                loss.backward()
                ga = torch.nn.utils.clip_grad_norm_(ra.parameters(), hp["max_grad_norm"])
                oa.step()
            else:
                loss = M.clipped_policy_loss(new, g(logp), g(ad), ent, hp["clip"], hp["entropy_coef"]).detach()
            v = rc(g(C))
            vc = g(v_old) + torch.clamp(v - g(v_old), -hp["clip"], hp["clip"])
            loss_v = torch.max(F.huber_loss(v, g(target), delta=hp["huber_delta"], reduction="none"),
                               F.huber_loss(vc, g(target), delta=hp["huber_delta"], reduction="none")).mean()
            oc.zero_grad(set_to_none=True)
            loss_v.backward()
            gc = torch.nn.utils.clip_grad_norm_(rc.parameters(), hp["max_grad_norm"])
            oc.step()
            with torch.no_grad():
                d = new - g(logp)
                for k, val in (("loss_pi", loss), ("loss_v", loss_v), ("entropy", ent.mean()), ("approx_kl", -d.mean()),
                               ("clip_frac", ((d.exp() - 1).abs() > hp["clip"]).float().mean()), ("kl_start", kl0),
                               ("grad_actor", ga), ("grad_critic", gc)):
                    out[k] += float(val)
            n += 1
    _copy_back(actor, opt_a, ra, oa)
    _copy_back(critic, opt_c, rc, oc)
    return {k: v / n for k, v in out.items()}


def ppo_on(D, actor, start, critic, opt_a, opt_c, vnorm, b, adv, ret, old_values, hp, kl_coef, train_actor, gen):
    """v3_stage4.ppo_update with its epochs on device D ("cuda", or "cpu" for the tests). The part before the epochs
    is the frozen function's own code, on the CPU."""
    import v3_stage4 as S4
    torch = S4._torch()
    trainer = V.world().C.trainer
    T, NE, A = adv.shape
    N = T * NE * A
    actor.train()
    critic.train()
    t = lambda v: torch.as_tensor(np.asarray(v))
    X, act, logp = t(b["x"].reshape(N, -1)), t(b["act"].reshape(N)), t(b["logp"].reshape(N))
    C, R = t(b["critic"][:T].reshape(N, -1)), t(np.asarray(ret, np.float32).reshape(N))
    trainer.update_value_scale(critic, opt_c, vnorm, R)
    v_old = t(np.asarray(vnorm.normalize(np.asarray(old_values).reshape(N)), np.float32))
    target = t(np.asarray(vnorm.normalize(R.numpy()), np.float32))
    ad = t(adv.reshape(N))
    ad = (ad - ad.mean()) / (ad.std() + 1e-8)
    args = (actor, start, critic, opt_a, opt_c, X, act, logp, C, v_old, target, ad, N, hp, kl_coef, train_actor, gen)
    if D == "cpu":
        out = _epochs(torch.device("cpu"), *args)
    else:
        det, warn = torch.are_deterministic_algorithms_enabled(), torch.is_deterministic_algorithms_warn_only_enabled()
        torch.use_deterministic_algorithms(True, warn_only=True)
        try:
            out = _epochs(torch.device(D), *args)
        finally:
            torch.use_deterministic_algorithms(det, warn_only=warn)
        torch.cuda.empty_cache()                         # between updates a process keeps only its CUDA context
    if not all(np.isfinite(v) for v in out.values()):
        raise FloatingPointError("non-finite loss or gradient norm")
    return out


def ppo_update_dev(actor, start, critic, opt_a, opt_c, vnorm, b, adv, ret, old_values, hp, kl_coef, train_actor, gen):
    """This process's update: on the GPU if it holds a slot, else the frozen CPU function itself."""
    dv = device()
    if dv == "cpu":
        return STATE["frozen"](actor, start, critic, opt_a, opt_c, vnorm, b, adv, ret, old_values, hp, kl_coef,
                               train_actor, gen)
    return ppo_on("cpu" if dv == "emulate" else "cuda", actor, start, critic, opt_a, opt_c, vnorm, b, adv, ret,
                  old_values, hp, kl_coef, train_actor, gen)


# ── the replacement in memory ─────────────────────────────────────────────────────────────────────────────────────
def active():
    return wanted() or emulated()


def apply():
    """In this process (V3_DEVICE=cuda, or the tests' emulation only): v3_stage4.ppo_update -> ppo_update_dev;
    v3_confirm._pool empties the slot folder before it starts its workers; v3_confirm._cell_job also writes the
    cell's DEVICE.json. The workers inherit the slot folder (set here when missing)."""
    if not active():
        return False
    import v3_confirm as C
    import v3_stage4 as S4
    if STATE["frozen"] is None:
        STATE["frozen"], STATE["cell_job"], STATE["pool"] = S4.ppo_update, C._cell_job, C._pool
        S4.ppo_update, C._cell_job, C._pool = ppo_update_dev, cell_job, pool
    if not os.environ.get(ENV_SLOT_DIR):
        os.environ[ENV_SLOT_DIR] = str(Path(tempfile.gettempdir()) / f"v3_gpu_slots_{os.getpid()}")
    return True


def pool(*a, **k):
    clear_slots()
    return STATE["pool"](*a, **k)


def cell_job(job):
    if STATE["cell_job"] is None:
        raise RuntimeError("v3_gpu.apply() did not run in this process")
    r = STATE["cell_job"](job)
    d = Path(job[3])
    if d.exists():
        (d / "DEVICE.json").write_text(json.dumps(record(), indent=1), encoding="utf-8")
    return r


def identity():
    """Part of the encoder study's code identity when the GPU update is on (not the slot count: it may differ)."""
    return {"gpu_update": VERSION, "gpu_file": _FILE_SHA, "device_policy": "cuda" if wanted() else "cpu",
            "emulated": emulated()}


# ── probe (on the computer with the GPU) ─────────────────────────────────────────────────────────────────────────
def _smi():
    exe = shutil.which("nvidia-smi") or r"C:\Windows\System32\nvidia-smi.exe"
    try:
        r = subprocess.run([exe, "--query-gpu=name,memory.total,memory.used,driver_version",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=60)
        name, tot, used, drv = [x.strip() for x in r.stdout.strip().splitlines()[0].split(",")]
        return {"name": name, "total_mb": float(tot), "used_mb": float(used), "driver": drv}
    except Exception:  # noqa: BLE001
        return None


def synthetic(dataset, seed=10, n_envs=None):
    """A batch with a real mappo_cf update's shapes (C10: 64 x 64 x 4 rows, the central critic) and fresh networks
    (n_envs: fewer environments, for quick tests)."""
    import v3_confirm as C
    import v3_stage4 as S4
    C.configure(dataset)
    torch = S4._torch()
    hp = S4.hp_of(False, "mappo_cf")
    T, NE, A = hp["rollout_len"], int(n_envs or hp["n_envs"]), 4
    rng = np.random.default_rng(seed)
    D, CW = S4.S3().DIM, S4.critic_width(True)
    actor = S4.make_actor(seed)
    with torch.no_grad():
        actor.extra[-1].weight.normal_(0, 0.01, generator=torch.Generator().manual_seed(seed))
    start = copy.deepcopy(actor).eval()
    critic = V.world().C.M.Critic(CW)
    x = rng.normal(0, 1, (T, NE, A, D)).astype(np.float32)
    with torch.no_grad():
        lp = torch.log_softmax(actor(torch.as_tensor(x.reshape(-1, D))), -1).numpy()
    act = rng.integers(0, lp.shape[1], (T * NE * A,))
    b = {"x": x, "act": act.reshape(T, NE, A),
         "logp": lp[np.arange(len(act)), act].reshape(T, NE, A).astype(np.float32),
         "critic": rng.normal(0, 1, (T + 1, NE, A, CW)).astype(np.float32)}
    adv = rng.normal(0, 1, (T, NE, A)).astype(np.float32)
    ret = rng.normal(0, 3, (T, NE, A))
    old = rng.normal(0, 3, (T, NE, A))
    return {"hp": hp, "actor": actor, "start": start, "critic": critic, "b": b, "adv": adv, "ret": ret, "old": old}


def fresh(s, gen_seed=123):
    """Independent copies of the networks with new Adam optimizers, value normaliser and generator."""
    import v3_stage4 as S4
    torch = S4._torch()
    a, c = copy.deepcopy(s["actor"]), copy.deepcopy(s["critic"])
    return {"actor": a, "start": s["start"], "critic": c,
            "opt_a": torch.optim.Adam(a.parameters(), lr=s["hp"]["lr"], eps=1e-5),
            "opt_c": torch.optim.Adam(c.parameters(), lr=s["hp"]["lr"], eps=1e-5),
            "vnorm": V.world().C.M.ValueNorm(), "gen": torch.Generator().manual_seed(gen_seed)}


def one_update(fn, p, s, hp=None, kl_coef=0.1, train_actor=True):
    """fn(actor, start, ...) on pack p with the synthetic batch s."""
    return fn(p["actor"], p["start"], p["critic"], p["opt_a"], p["opt_c"], p["vnorm"], s["b"], s["adv"], s["ret"],
              s["old"], hp or s["hp"], kl_coef, train_actor, p["gen"])


def _avail_gb():
    """Free host memory (GB), without psutil (Windows API; psutil elsewhere, when there)."""
    if os.name == "nt":
        import ctypes

        class MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + \
                       [(k, ctypes.c_ulonglong) for k in ("total", "avail", "tpage", "apage", "tvirt", "avirt", "aext")]
        m = MS()
        m.dwLength = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.avail / 2 ** 30
    import psutil
    return psutil.virtual_memory().available / 2 ** 30


def _rss_mb():
    """This process's working set (MB), without psutil on Windows."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + \
                       [(k, ctypes.c_size_t) for k in ("peak_ws", "ws", "qpp", "qp", "qpnp", "qnp", "pf", "peak_pf")]
        c = PMC()
        c.cb = ctypes.sizeof(PMC)
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        ctypes.windll.psapi.GetProcessMemoryInfo(wintypes.HANDLE(k32.GetCurrentProcess()), ctypes.byref(c), c.cb)
        return c.ws / 2 ** 20
    import psutil
    return psutil.Process().memory_info().rss / 2 ** 20


def _flat(m):
    import torch
    return torch.cat([q.detach().reshape(-1).double() for q in m.parameters()])


def _child(dataset, n, go, q):
    """One of the probe's K processes: load the world, warm up, wait for the common start, time n GPU updates."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        import v3_stage4 as S4
        torch = S4._torch()
        setup_cuda()
        s = synthetic(dataset)
        gpu = lambda *a: ppo_on(_gpu(), *a)
        one_update(gpu, fresh(s), s)                     # warm-up
        _cuda().synchronize()
        p = fresh(s)
        q.put(("ready", os.getpid()))
        if not go.wait(timeout=3600):
            raise TimeoutError("no common start within an hour")
        t0 = time.time()
        for _ in range(n):
            one_update(gpu, p, s)
        _cuda().synchronize()
        q.put(("ok", (time.time() - t0) / n))
    except Exception as e:  # noqa: BLE001
        q.put(("error", repr(e)))


def _gather(q, ps, kind, want, deadline):
    """Messages of `kind` from the probe's processes until `want` arrived; an error, a process that ended without its
    message, or the deadline stops it. Returns (values, errors)."""
    import queue
    got, errors = [], []
    while len(got) < want and not errors:
        try:
            m = q.get(timeout=5)
        except queue.Empty:
            dead = sum(not p.is_alive() for p in ps)       # after "ok" a process may end; before it, none may
            if dead > (len(got) if kind == "ok" else 0):
                errors.append(f"a process ended before it sent '{kind}' (exit codes {[p.exitcode for p in ps]})")
            elif time.time() > deadline:
                errors.append(f"timed out waiting for '{kind}'")
            continue
        if m[0] == kind:
            got.append(m[1])
        elif m[0] == "error":
            errors.append(m[1])
    return got, errors


def _run_seconds(dataset, key):
    """Median per-update seconds of the confirmation's mappo_cf cells (the GRU run on PC 1, 26 workers)."""
    vals = []
    for p in sorted((V.RESULTS / f"confirm_{dataset}_final" / "cells" / "mappo_cf").glob("**/result.json"))[:10]:
        vals += [x[key] for x in json.loads(p.read_text("utf-8"))["diagnostics"]]
    return float(np.median(vals)) if vals else None


def probe(dataset, workers, out_path=None, n_child=3):
    import multiprocessing as mp
    import v3_stage4 as S4
    torch = S4._torch()
    rec = {"version": VERSION, "dataset": dataset, "computer": platform.node(), "workers_asked": workers,
           "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "torch": torch.__version__, "cuda_build": torch.version.cuda,
           "ok": False, "why": []}

    def done():
        if out_path:
            Path(out_path).parent.mkdir(parents=True, exist_ok=True)
            Path(out_path).write_text(json.dumps(rec, indent=1, default=float), encoding="utf-8")
        return rec

    smi0 = None if fake() else _smi()
    rec["nvidia_smi"], rec["fake_gpu_test"] = smi0, fake()
    if not _cuda().is_available():
        rec["why"].append(f"torch {torch.__version__} sees no CUDA GPU")
        return done()
    s = synthetic(dataset)
    rss_world = _rss_mb()
    rec["host_mb_per_process"] = rss_world
    setup_cuda()
    rec["gpu"] = STATE["gpu_name"]
    z = torch.ones(512, 512, device=_gpu())
    float((z @ z).sum())
    _cuda().synchronize()
    smi1 = None if fake() else _smi()
    rec["context_mb"] = (smi1["used_mb"] - smi0["used_mb"]) if (smi0 and smi1) else None
    rec["host_extra_mb_per_gpu_process"] = max(0.0, _rss_mb() - rss_world)
    rec["rows_per_update"] = int(np.prod(s["adv"].shape))
    rec["ppo_epochs"] = s["hp"]["ppo_epochs"]
    gpu = lambda *a: ppo_on(_gpu(), *a)
    p_cpu, p_gpu = fresh(s), fresh(s)
    a0, c0 = _flat(s["actor"]), _flat(s["critic"])
    t0 = time.time()
    st_cpu = one_update(S4.ppo_update, p_cpu, s)
    rec["cpu_update_s_here"] = time.time() - t0
    one_update(gpu, fresh(s), s)                         # warm-up (kernels, cuBLAS)
    _cuda().synchronize()
    _cuda().reset_peak_memory_stats()
    t0 = time.time()
    st_gpu = one_update(gpu, p_gpu, s)
    _cuda().synchronize()
    rec["gpu_update_s_one_process"] = time.time() - t0
    rec["peak_reserved_mb"] = _cuda().max_memory_reserved() / 2 ** 20
    rel = lambda x, y, x0: float((y - x).norm() / max(float((x - x0).norm()), 1e-30))
    rec["relative_difference"] = {"actor": rel(_flat(p_cpu["actor"]), _flat(p_gpu["actor"]), a0),
                                  "critic": rel(_flat(p_cpu["critic"]), _flat(p_gpu["critic"]), c0)}
    rec["stats_cpu"], rec["stats_gpu"] = st_cpu, st_gpu
    for k, v in rec["relative_difference"].items():
        if not v < MAX_REL:
            rec["why"].append(f"one update: the GPU's {k} change differs from the CPU's by {v:.2e} (limit {MAX_REL})")
    _cuda().empty_cache()
    free_mb, total_mb = (x / 2 ** 20 for x in _cuda().mem_get_info())
    ctx = rec["context_mb"] if rec["context_mb"] and rec["context_mb"] > 0 else 600.0
    per = ctx + rec["peak_reserved_mb"]
    rec["gpu_total_mb"], rec["gpu_free_mb"], rec["mb_per_gpu_process"] = total_mb, free_mb, per
    by_gpu = int(max(0.0, (free_mb + ctx - 1024.0) // (per * 1.15)))
    avail_gb = _avail_gb()
    by_host = int(max(1.0, (avail_gb - 2.0) // ((rss_world + rec["host_extra_mb_per_gpu_process"]) / 1024)))
    rec["host_available_gb"] = avail_gb
    K = min(by_gpu, workers, by_host)
    rec["k_by_gpu_memory"], rec["k_by_host_memory"], rec["k_processes"] = by_gpu, by_host, K
    if K < 1:
        rec["why"].append(f"the GPU has room for no process ({free_mb:.0f} MB free, {per:.0f} MB per process)")
        return done()
    ctx_mp = mp.get_context("spawn")
    q, go = ctx_mp.Queue(), ctx_mp.Event()
    ps = [ctx_mp.Process(target=_child, args=(dataset, n_child, go, q), daemon=True) for _ in range(K)]
    t_spawn = time.time()
    for p in ps:
        p.start()
    _, errors = _gather(q, ps, "ready", K, time.time() + 3600)
    times = []
    if not errors:
        rec["k_processes_ready_s"] = time.time() - t_spawn
        go.set()
        times, errors = _gather(q, ps, "ok", K, time.time() + 3600)
    for p in ps:
        p.join(timeout=60)
        if p.is_alive():
            p.terminate()
    if errors:
        rec["why"].append(f"{K} processes on the GPU at once: " + "; ".join(errors[:3]))
        return done()
    u_k = float(np.mean(times))
    u1 = rec["gpu_update_s_one_process"]
    roll, u_cpu = _run_seconds(dataset, "seconds_rollout"), _run_seconds(dataset, "seconds_update")
    roll = roll if roll else 4.0
    u_cpu = u_cpu if u_cpu else rec["cpu_update_s_here"]
    rec.update({"gpu_update_s_k_processes": u_k, "run_rollout_s": roll, "run_cpu_update_s": u_cpu})
    cap = K / u_k                                        # GPU updates per second when K processes update non-stop
    slots = int(min(K, max(1, np.floor(cap * (roll + u1)))))
    u_g = max(u1, slots / cap - roll)                    # a GPU process's update when `slots` processes share the GPU
    if not u_g < u_cpu:
        rec["why"].append(f"the GPU update ({u_g:.2f} s) is not faster than the CPU's ({u_cpu:.2f} s)")
    W = int(min(workers, max(slots, (avail_gb - slots * rec["host_extra_mb_per_gpu_process"] / 1024) // CELL_GB)))
    rec.update({"slots": slots, "workers": W, "gpu_update_s_expected": u_g,
                "expected_speedup": ((slots / (roll + u_g) + (W - slots) / (roll + u_cpu)) /
                                     (workers / (roll + u_cpu)))})
    rec["ok"] = not rec["why"]
    return done()


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--probe", action="store_true", required=True)
    ap.add_argument("--dataset", choices=("camlds", "casinolimit"), default="camlds")
    ap.add_argument("--workers", type=int, default=26)
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    os.environ.setdefault(*CUBLAS)
    r = probe(a.dataset, a.workers, a.out or None)
    keys = ("gpu", "relative_difference", "cpu_update_s_here", "gpu_update_s_one_process", "gpu_update_s_k_processes",
            "k_processes", "mb_per_gpu_process", "slots", "workers", "expected_speedup")
    print("GPU PROBE " + ("PASS" if r["ok"] else "FAIL: " + "; ".join(r["why"])))
    print(json.dumps({k: r.get(k) for k in keys}, default=float))
    return 0 if r["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
