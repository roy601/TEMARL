"""Explicit device selection, deterministic numerics and the one-stack rule.

CUDA requests never silently fall back to CPU. `configure` must run in EVERY process that does tensor work
(the main process and each spawned worker): PyTorch's deterministic mode is per process. `lock_stack` pins the
device and software of a whole study on its first production stage, so CPU and GPU (or two library versions)
can never be mixed in one results folder.
"""
import os

import torch

NEURAL_STAGES = {'encoders', 'rl', 'counterfactual', 'smoke', 'repeat-check', 'all'}
PRODUCTION_STAGES = {'encoders', 'rl', 'counterfactual', 'all'}


def configure(device, threads=1):
    """Deterministic algorithms in this process. An operation without a deterministic implementation raises
    an error instead of running nondeterministically (the smoke / repeat-check stages surface it)."""
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    torch.set_num_threads(int(threads))
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.use_deterministic_algorithms(True)


def preflight(device):
    if device == 'cpu':
        return {'device': 'cpu', 'torch': torch.__version__}
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA requested but unavailable. Install a CUDA-enabled PyTorch build and check the NVIDIA driver; CPU fallback is disabled. Use --device cpu only for an intentional CPU run.')
    try:
        x = torch.ones((16, 16), device='cuda', requires_grad=True)
        (x @ x).sum().backward()
        torch.cuda.synchronize()
    except Exception as exc:
        raise RuntimeError('CUDA forward/backward preflight failed: ' + str(exc)) from exc
    return {'device': 'cuda', 'gpu': torch.cuda.get_device_name(0),
            'torch': torch.__version__, 'cuda': torch.version.cuda,
            'memory_bytes': torch.cuda.get_device_properties(0).total_memory}


def stack(device):
    """Everything that may change floating-point results: device, GPU model, CUDA/cuDNN, libraries, CPU."""
    import platform
    import numpy
    import scipy
    return {"device": device,
            "gpu": torch.cuda.get_device_name(0) if device == "cuda" else None,
            "cuda": torch.version.cuda if device == "cuda" else None,
            "cudnn": torch.backends.cudnn.version() if device == "cuda" else None,
            "torch": torch.__version__, "numpy": numpy.__version__, "scipy": scipy.__version__,
            "python": platform.python_version(), "platform": platform.platform(),
            "processor": platform.processor(), "deterministic_algorithms": True}


def lock_stack(out, device, stage, write_json, read_json):
    """First production stage writes RUN_STACK.json; every later one must match it exactly. The repeat-check
    must have passed on the same stack before the first production stage."""
    from pathlib import Path
    out = Path(out)
    cur = stack(device)
    lock = out / "RUN_STACK.json"
    if lock.exists():
        old = read_json(lock)["stack"]
        if old != cur:
            diff = sorted(k for k in set(old) | set(cur) if old.get(k) != cur.get(k))
            raise SystemExit(f"this results folder was produced with another device/software stack "
                             f"(differs in: {', '.join(diff)}). Use the same stack, or a new empty results folder.")
        return cur
    rep = out / "REPEATABILITY.json"
    if not rep.exists() or not read_json(rep).get("pass") or read_json(rep).get("stack") != cur:
        raise SystemExit(f"run `repeat-check --device {device}` on this machine first: it must pass on exactly "
                         f"this device and software stack before the first production stage")
    import datetime
    write_json(lock, {"stack": cur, "first_stage": stage,
                      "written": datetime.datetime.now().isoformat(timespec="seconds")})
    return cur
