# -*- coding: utf-8 -*-
"""Paths, read-only loading of the frozen D1.0 modules, hashing and atomic JSON writing.

EEMARL never edits a file outside `EEMARL v.1/`. The frozen CAM-LDS modules are imported from their own
folders, and `spec_d1.require()` refuses to run if any file pinned by protocol D1.0 changed.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

PKG = Path(__file__).resolve().parent
ROOT = PKG.parent                                   # "EEMARL v.1"


def _find_repo(start: Path) -> Path:
    for p in (start, *start.parents):
        if (p / "camlds_real_full_arch").is_dir() and (p / "camlds_encoder").is_dir():
            return p
    raise RuntimeError("repository root not found above " + str(start))


REPO = _find_repo(ROOT)
RESULTS = ROOT / "results_response"
POLICY_PY = REPO / "Temarl_Test_v1_L1" / "thesis_system" / "temarl_v2" / "policy.py"
ENCODER_OUT = REPO / "camlds_encoder" / "out"
STAGE1 = REPO / "camlds_encoder" / "out_test" / "STAGE1_RESULTS.json"

_LOADED = {}


def load_camlds(check_freeze: bool = True):
    """The D1.0 runner module `run_d1`, unchanged. It exposes P (pipeline), env (env_cmd), marl (mappo_cmd),
    data, variants and port. `spec_d1.require()` verifies every pinned D1.0 file first."""
    if "camlds" not in _LOADED:
        if "cl_world" in sys.modules:
            raise RuntimeError("CasinoLimit is loaded in this process; CAM-LDS needs its own process")
        sys.path.insert(0, str(REPO / "camlds_real_full_arch"))
        import run_d1  # noqa: E402
        import spec_d1  # noqa: E402
        if check_freeze:
            spec_d1.require()
        _LOADED["camlds"] = run_d1
    return _LOADED["camlds"]


def load_gate_module():
    """D1.0's gate module (TransitionPlanner, score) and the frozen reference policies (B)."""
    load_camlds()
    import gate_d1  # noqa: E402
    return gate_d1


def load_evaluate_d1():
    load_camlds()
    import evaluate_d1  # noqa: E402
    return evaluate_d1


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sha_lf(path) -> str:
    """SHA-256 with CRLF -> LF (the convention of spec_d1 and pipeline.sha), so Windows checkouts agree."""
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def git_commit(path) -> str:
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%H", "--", str(path)], cwd=REPO,
                             capture_output=True, text=True, check=True).stdout.strip()
        return out or "untracked"
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _clean(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    if hasattr(value, "item") and callable(value.item) and getattr(value, "shape", None) == ():
        return _clean(value.item())
    return value


def _canonical(o):
    import numpy as np
    if isinstance(o, np.ndarray):
        a = np.ascontiguousarray(o)
        if a.dtype.byteorder == ">":
            a = a.astype(a.dtype.newbyteorder("<"))
        return {"ndarray": a.dtype.str, "shape": list(a.shape), "sha256": sha_bytes(a.tobytes())}
    if isinstance(o, np.generic):
        return _canonical(o.item())
    if isinstance(o, dict):
        return {str(k): _canonical(v) for k, v in sorted(o.items(), key=lambda kv: str(kv[0]))}
    if isinstance(o, (list, tuple)):
        return [_canonical(v) for v in o]
    if o is None or isinstance(o, (str, bool, int, float)):
        return o
    if hasattr(o, "__dict__"):
        return {"type": type(o).__name__, "fields": _canonical(vars(o))}
    raise TypeError(f"no canonical form for {type(o).__name__}")


def fingerprint(obj) -> str:
    """SHA-256 of a canonical JSON form of `obj`: keys sorted, tuples as lists, arrays as dtype + shape + SHA-256
    of their little-endian bytes, objects by their fields. Unlike pickle it does not depend on library versions,
    so a fingerprint written on one machine can be checked on another."""
    return sha_bytes(json.dumps(_canonical(obj), sort_keys=True, allow_nan=True).encode("utf-8"))


def execution_code_identity():
    """Reject stale artifacts after code changes even without a protocol freeze.

    Hash current EEMARL modules and actual borrowed source bytes, rather than
    trusting only a version label or a saved manifest's claimed hashes.
    Documentation and tests do not affect numerical execution identity.
    """
    files = set(PKG.rglob("*.py"))
    manifest = read_json(ROOT / "SOURCE_MANIFEST.json")
    files.update(REPO / row["path"] for row in manifest["sources"])
    return fingerprint({p.relative_to(REPO).as_posix(): sha_lf(p) for p in sorted(files)})


def write_json(path, obj):
    """Atomic write (temporary file + replace), NaN/inf -> null, retried on Windows sharing errors."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    tmp.write_text(json.dumps(_clean(obj), indent=1, allow_nan=False), encoding="utf-8")
    for attempt in range(12):
        try:
            os.replace(tmp, path)
            return path
        except PermissionError:
            if attempt == 11:
                raise
            time.sleep(min(0.1 * 2 ** attempt, 2.0))
    return path


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def software() -> dict:
    """The software and hardware a result was produced with. Floating-point results can differ between machines
    and library versions, so every result records this and all cells of one study must share it."""
    import platform
    import numpy
    import torch
    return {"python": platform.python_version(), "numpy": numpy.__version__, "torch": torch.__version__,
            "platform": platform.platform(), "machine": platform.machine(), "processor": platform.processor(),
            "cpu_count": os.cpu_count(), "torch_threads": torch.get_num_threads()}


def write_bytes(path, data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+"."+uuid.uuid4().hex+".tmp")
    tmp.write_bytes(data); os.replace(tmp,path)
    return path
