# -*- coding: utf-8 -*-
"""Freeze record of protocol IDEA03-CADO 1.0: SHA-256 (LF-normalised) of every pinned file + git commit.

    python spec_cado.py                    # check: PASS or the list of problems
    python spec_cado.py --freeze 2026-12-01   # ONLY after the user's explicit "freeze"; refuses if frozen
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SPEC = HERE / "SPEC_CADO.json"
S1 = REPO / "reproductions" / "cado" / "external" / "s1" / "code"
PINNED = [HERE / "PROTOCOL_IDEA03_CADO_1.0.md", HERE / "DESIGN.md", HERE / "cado_temarl.py",
          HERE / "run_cado.py", HERE / "evaluate_cado.py", S1 / "run_experiments.py",
          S1 / "generate_cado_architecture.py"]


def sha_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def rel(p: Path) -> str:
    return p.relative_to(REPO).as_posix()


def current() -> dict:
    return {rel(p): sha_lf(p) for p in PINNED}


def check() -> list:
    """Problems with the frozen record (empty list = PASS)."""
    if not SPEC.exists():
        return ["protocol IDEA03-CADO 1.0 is not frozen (SPEC_CADO.json missing)"]
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    now = current()
    return [f"{k} changed since the freeze" for k, v in spec["files"].items() if now.get(k) != v]


def freeze(date: str):
    if SPEC.exists():
        raise SystemExit("already frozen: a change needs a new protocol version")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--"] + [rel(p) for p in PINNED], cwd=REPO,
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        raise SystemExit(f"commit the pinned files first:\n{dirty}")
    SPEC.write_text(json.dumps({"protocol": "IDEA03-CADO 1.0", "frozen_on": date, "git_head": head,
                                "files": current()}, indent=1) + "\n", encoding="utf-8")
    print(f"FROZEN {date} at {head[:10]}: {len(PINNED)} files pinned -> {SPEC.name}")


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
