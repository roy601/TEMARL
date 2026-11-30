# -*- coding: utf-8 -*-
"""Freeze record of protocol D1.2.

Freezing COPIES this folder's files and the comparator code (flat) into deception_comparison/frozen/d1_2/
and writes SPEC_D12.json there: SHA-256 (LF-normalised) of every copied file, of the external files the
results depend on (the Hawkeyes rebuild, D1.0's statistics, both studies' freeze records and CasinoLimit's
runner), and the package versions. The draft stays editable; runs use ONLY the frozen copy.

    python spec_d12.py                       # check this folder: PASS or the problems
    python spec_d12.py --freeze 2026-12-01   # ONLY after the user's explicit "freeze" (from the draft folder)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _find_repo(start: Path) -> Path:
    for p in start.parents:
        if (p / "camlds_real_full_arch").is_dir() and (p / "casinolimit_d1").is_dir():
            return p
    raise RuntimeError("repository root not found")


REPO = _find_repo(HERE / "x")
SPEC = HERE / "SPEC_D12.json"
FROZEN_ROOT = REPO / "deception_comparison" / "frozen" / "d1_2"
TRACK_A = REPO / "deception_comparison" / "track_a_our_env"
OWN_FILES = ["PROTOCOL_D1.2.md", "run_d12.py", "evaluate_d12.py", "spec_d12.py", "tests/test_d12.py"]
COMPARATORS = {"common.py": "common.py", "hawkeyes_d12.py": "hawkeyes/hawkeyes_d12.py",
               "qmix_d12.py": "qmix/qmix_d12.py", "HAWKEYES_DESIGN.md": "hawkeyes/DESIGN.md",
               "QMIX_DESIGN.md": "qmix/DESIGN.md"}                  # frozen name -> draft path in TRACK_A
EXTERNAL = ["reproductions/hawkeyes2025/run.py", "reproductions/hawkeyes2025/hawk_env.py",
            "camlds_real_full_arch/evaluate_d1.py", "camlds_real_full_arch/SPEC_D1.json",
            "casinolimit_d1/SPEC_CL_D1.json", "casinolimit_d1/run_cl.py", "casinolimit_d1/cl_world.py",
            "casinolimit_d1/spec_cl_d1.py"]
PACKAGES = ["numpy", "scipy", "torch"]


def sha_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def versions() -> dict:
    import importlib
    return {"python": sys.version.split()[0], **{p: importlib.import_module(p).__version__ for p in PACKAGES}}


def record(folder: Path) -> dict:
    return {"files": {f: sha_lf(folder / f) for f in OWN_FILES + list(COMPARATORS)},
            "external": {f: sha_lf(REPO / f) for f in EXTERNAL}, "versions": versions()}


def check(folder: Path = None) -> list:
    folder = folder or HERE
    p = folder / "SPEC_D12.json"
    if not p.exists():
        return [f"protocol D1.2 is not frozen in {folder.name} (SPEC_D12.json missing)"]
    spec = json.loads(p.read_text(encoding="utf-8"))
    now = record(folder)
    bad = []
    if set(spec["files"]) != set(OWN_FILES) | set(COMPARATORS):
        bad.append("the set of pinned files differs from the frozen record")
    bad += [f"{f} changed since the freeze" for f, v in spec["files"].items() if now["files"].get(f) != v]
    bad += [f"{f} changed since the freeze" for f, v in spec["external"].items() if now["external"].get(f) != v]
    bad += [f"{k} {now['versions'].get(k)} differs from the frozen {v}" for k, v in spec["versions"].items()
            if now["versions"].get(k) != v]
    return bad


def freeze(date: str):
    if FROZEN_ROOT.exists():
        raise SystemExit(f"{FROZEN_ROOT} exists: D1.2 is already frozen; a change needs a new version")
    if HERE == FROZEN_ROOT:
        raise SystemExit("freeze from the draft folder")
    sources = [HERE / f for f in OWN_FILES] + [TRACK_A / s for s in COMPARATORS.values()]
    rels = [p.relative_to(REPO).as_posix() for p in sources] + EXTERNAL
    dirty = subprocess.run(["git", "status", "--porcelain", "--"] + rels, cwd=REPO, capture_output=True,
                           text=True).stdout.strip()
    if dirty:
        raise SystemExit(f"commit these files first:\n{dirty}")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    for f in OWN_FILES:
        (FROZEN_ROOT / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE / f, FROZEN_ROOT / f)
    for name, src in COMPARATORS.items():
        shutil.copyfile(TRACK_A / src, FROZEN_ROOT / name)
    spec = {"protocol": "D1.2", "frozen_on": date, "draft_git_head": head, **record(FROZEN_ROOT)}
    (FROZEN_ROOT / "SPEC_D12.json").write_text(json.dumps(spec, indent=1) + "\n", encoding="utf-8")
    where = FROZEN_ROOT.relative_to(REPO) if FROZEN_ROOT.is_relative_to(REPO) else FROZEN_ROOT
    print(f"FROZEN {date}: {len(OWN_FILES) + len(COMPARATORS)} files copied to {where} and pinned, with "
          f"{len(EXTERNAL)} external files and {', '.join(f'{k} {v}' for k, v in spec['versions'].items())}. "
          f"Commit that folder now.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze", metavar="DATE")
    a = ap.parse_args()
    if a.freeze:
        freeze(a.freeze)
    else:
        bad = check()
        print("spec_d12: PASS" if not bad else "spec_d12: FAIL\n  " + "\n  ".join(bad))
        sys.exit(1 if bad else 0)
