# -*- coding: utf-8 -*-
"""Freeze record of protocol IDEA03-CADO 1.0.

Freezing COPIES this folder's protocol files into deception_comparison/frozen/idea03_cado_1.0/ and writes
SPEC_CADO.json there: the SHA-256 (LF-normalised) of every copied file, of the authors' simulator files
(also checked against the authors' own manifest), the software versions, and the git commit. The draft
folder stays editable; the real run uses ONLY the frozen copy, whose check() fails if anything changes.

    python spec_cado.py                       # check this folder: PASS or the list of problems
    python spec_cado.py --freeze 2026-12-01   # ONLY after the user's explicit "freeze" (from the draft folder)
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
REPO = HERE.parents[2]
SPEC = HERE / "SPEC_CADO.json"
FROZEN_ROOT = REPO / "deception_comparison" / "frozen" / "idea03_cado_1.0"
S1 = REPO / "reproductions" / "cado" / "external" / "s1"
OWN_FILES = ["PROTOCOL_IDEA03_CADO_1.0.md", "DESIGN.md", "cado_temarl.py", "run_cado.py", "evaluate_cado.py",
             "spec_cado.py", "tests/test_cado_temarl.py", "tests/test_cado_protocol.py"]
AUTHORS = ["code/run_experiments.py", "code/generate_cado_architecture.py"]
PACKAGES = ["numpy", "scipy", "pandas", "torch"]


def sha_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def versions() -> dict:
    import importlib
    out = {"python": sys.version.split()[0]}
    for p in PACKAGES:
        out[p] = importlib.import_module(p).__version__
    return out


def authors_manifest_problems() -> list:
    """The authors' simulator files must match the authors' own SHA256SUMS.txt (raw or LF bytes)."""
    sums = (S1 / "SHA256SUMS.txt").read_text(encoding="utf-8")
    bad = []
    for rel in AUTHORS:
        b = (S1 / rel).read_bytes()
        if hashlib.sha256(b).hexdigest() not in sums and hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest() not in sums:
            bad.append(f"authors' {rel} does not match their SHA256SUMS.txt")
    return bad


def record(folder: Path) -> dict:
    return {"files": {f: sha_lf(folder / f) for f in OWN_FILES},
            "authors": {f: sha_lf(S1 / f) for f in AUTHORS},
            "versions": versions()}


def check(folder: Path = None) -> list:
    """Problems with the frozen record of `folder` (empty list = PASS)."""
    folder = folder or HERE
    spec_path = folder / "SPEC_CADO.json"
    if not spec_path.exists():
        return [f"protocol IDEA03-CADO 1.0 is not frozen in {folder.name} (SPEC_CADO.json missing)"]
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    now = record(folder)
    bad = authors_manifest_problems()
    if set(spec["files"]) != set(OWN_FILES):
        bad.append("the set of pinned files differs from the frozen record")
    bad += [f"{f} changed since the freeze" for f, v in spec["files"].items() if now["files"].get(f) != v]
    bad += [f"authors' {f} changed since the freeze" for f, v in spec["authors"].items() if now["authors"].get(f) != v]
    bad += [f"{k} {now['versions'].get(k)} differs from the frozen {v}" for k, v in spec["versions"].items()
            if now["versions"].get(k) != v]
    return bad


def freeze(date: str):
    if FROZEN_ROOT.exists():
        raise SystemExit(f"{FROZEN_ROOT} exists: protocol 1.0 is already frozen; a change needs a new version")
    if HERE == FROZEN_ROOT:
        raise SystemExit("freeze from the draft folder")
    problems = authors_manifest_problems()
    if problems:
        raise SystemExit("; ".join(problems))
    rels = [(HERE / f).relative_to(REPO).as_posix() for f in OWN_FILES]
    dirty = subprocess.run(["git", "status", "--porcelain", "--"] + rels, cwd=REPO, capture_output=True,
                           text=True).stdout.strip()
    if dirty:
        raise SystemExit(f"commit the draft files first:\n{dirty}")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    for f in OWN_FILES:
        (FROZEN_ROOT / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE / f, FROZEN_ROOT / f)
    spec = {"protocol": "IDEA03-CADO 1.0", "frozen_on": date, "draft_git_head": head, **record(FROZEN_ROOT)}
    (FROZEN_ROOT / "SPEC_CADO.json").write_text(json.dumps(spec, indent=1) + "\n", encoding="utf-8")
    where = FROZEN_ROOT.relative_to(REPO) if FROZEN_ROOT.is_relative_to(REPO) else FROZEN_ROOT
    print(f"FROZEN {date}: {len(OWN_FILES)} files copied to {where} and pinned, "
          f"with the authors' 2 files and {', '.join(f'{k} {v}' for k, v in spec['versions'].items())}. "
          f"Commit that folder now.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze", metavar="DATE")
    a = ap.parse_args()
    if a.freeze:
        freeze(a.freeze)
    else:
        bad = check()
        print("spec_cado: PASS" if not bad else "spec_cado: FAIL\n  " + "\n  ".join(bad))
        sys.exit(1 if bad else 0)
