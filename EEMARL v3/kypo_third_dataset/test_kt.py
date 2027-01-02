# -*- coding: utf-8 -*-
"""Self-test for Step 3b-i (KYPO corpus builder + split). `python -I test_kt.py PATH/TO/data.zip`.

Checks the built corpus matches CasinoLimit's schema/contract, the split is a clean trainee partition
stratified by training, and the build is deterministic. No training, no model.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
REPO = HERE.parent.parent
import kt_build as B  # noqa: E402
import kt_corpus as C  # noqa: E402
import kt_split as S  # noqa: E402

_fail = 0


def check(name, cond, extra=""):
    global _fail
    print(("[PASS] " if cond else "[FAIL] ") + name + (f"  {extra}" if extra else ""))
    if not cond:
        _fail += 1


def run(zip_path):
    vocab = B.vocab()
    check("vocab is 66 techniques", len(vocab) == 66 and vocab == sorted(vocab))
    cl_vocab = json.loads((REPO / "casinolimit_real" / "out" / "vocab.json").read_text(encoding="utf-8"))["parent_techniques"]
    check("vocab equals CasinoLimit vocab (same order -> same indices)", vocab == cl_vocab)

    tmp = Path(tempfile.mkdtemp(prefix="kt_test_"))
    summary = B.write(zip_path, str(tmp))
    steps = C.load(str(tmp))
    V = set(vocab)

    check("267 runs", len({s["run"] for s in steps}) == 267, str(len({s["run"] for s in steps})))
    check("21108 steps", len(steps) == 21108, str(len(steps)))
    check("summary labelled matches", summary["labelled"] == sum(1 for s in steps if s["techniques_parent"]))

    need = {"run", "exec_index", "cmd", "machine", "zone_raw", "training", "cmd_type",
            "techniques_parent", "techniques_sub", "n_techniques", "occurrence", "n_occurrences",
            "source_row", "start", "end", "first_event", "labelled_by", "doubt"}
    check("every step has the schema fields", all(need <= set(s) for s in steps))
    check("techniques_parent within the 66", all(set(s["techniques_parent"]) <= V for s in steps))
    check("techniques_parent sorted", all(s["techniques_parent"] == sorted(s["techniques_parent"]) for s in steps))
    check("n_techniques matches", all(s["n_techniques"] == len(s["techniques_parent"]) for s in steps))
    check("machine is a world zone", all(s["machine"] in C.WORLD_ZONES for s in steps))
    check("zone mapping is the fixed bijection",
          all(B.ZONE_MAP[s["zone_raw"]] == s["machine"] for s in steps))

    # per-run exec_index 0..n-1 contiguous, first_event only at 0
    by = {}
    for s in steps:
        by.setdefault(s["run"], []).append(s)
    ok_idx = all([t["exec_index"] for t in sorted(q, key=lambda x: x["exec_index"])] == list(range(len(q)))
                 for q in by.values())
    check("exec_index is 0..n-1 per run", ok_idx)
    check("first_event is exactly exec_index 0",
          all((s["first_event"]) == (s["exec_index"] == 0) for s in steps))

    # source_row unique and dense
    rows = sorted(s["source_row"] for s in steps)
    check("source_row is a dense 0..N-1 permutation", rows == list(range(len(steps))))

    # occurrence / n_occurrences consistent
    from collections import Counter
    tot = Counter((s["cmd"], tuple(s["techniques_parent"])) for s in steps)
    check("n_occurrences equals the total count of (cmd,labels)",
          all(s["n_occurrences"] == tot[(s["cmd"], tuple(s["techniques_parent"]))] for s in steps))
    occ_ok = all(1 <= s["occurrence"] <= s["n_occurrences"] for s in steps)
    check("occurrence in 1..n_occurrences", occ_ok)
    firsts = [s for s in steps if s["occurrence"] == 1]
    check("each (cmd,labels) has exactly one occurrence==1", len(firsts) == len(tot))

    # split: clean partition, disjoint test sets, roles
    folds = S.folds(steps)
    allruns = {s["run"] for s in steps}
    test_union = [r for f in folds for r in f["test_runs"]]
    check("5 folds", len(folds) == 5)
    check("test sets partition all runs exactly once",
          sorted(test_union) == sorted(allruns) and len(test_union) == len(allruns))
    role_ok = True
    for i, f in enumerate(folds):
        val = folds[(i + 1) % 5]
        t, v, tr = set(f["test_runs"]), set(f["val_runs"]), set(f["train_runs"])
        if t & v or t & tr or v & tr:
            role_ok = False
        if v != set(val["test_runs"]):
            role_ok = False
        if t | v | tr != allruns:
            role_ok = False
    check("within each fold test/val/train are disjoint and cover all runs; val = next fold's test", role_ok)

    # stratified: every fold's test set spans all 7 trainings
    tr_of = {s["run"]: s["training"] for s in steps}
    n_trainings = len({tr_of[r] for r in allruns})
    spans = all(len({tr_of[r] for r in f["test_runs"]}) == n_trainings for f in folds)
    check(f"every fold's test set spans all {n_trainings} trainings", spans)

    # world_runs shape matches cl_world.runs
    f0 = folds[0]
    wr = C.world_runs(steps, f0["test_runs"], group=f0["fold"])
    lid = C.label_id()
    shape_ok = all(
        set(r) == {"id", "scenario", "group", "commands", "positions", "goal"}
        and isinstance(r["commands"], tuple)
        and all(isinstance(c, tuple) and all(isinstance(x, int) and 0 <= x < 66 for x in c) for c in r["commands"])
        and len(r["commands"]) == len(r["positions"]) == len(r["goal"])
        and all(p in C.WORLD_ZONES for p in r["positions"])
        and all(g is False for g in r["goal"])
        for r in wr)
    check("world_runs has the cl_world.runs shape", shape_ok)
    check("world_runs covers exactly the fold's test runs", {r["id"] for r in wr} == set(f0["test_runs"]))

    # determinism: build again -> identical steps.jsonl bytes
    tmp2 = Path(tempfile.mkdtemp(prefix="kt_test2_"))
    B.write(zip_path, str(tmp2))
    b1 = (tmp / "steps.jsonl").read_bytes()
    b2 = (tmp2 / "steps.jsonl").read_bytes()
    check("build is deterministic (identical steps.jsonl)", b1 == b2)

    print(("\nALL PASS" if _fail == 0 else f"\n{_fail} FAILED") + f"  ({len(steps)} steps, {len(allruns)} runs)")
    return _fail


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python -I test_kt.py PATH/TO/data.zip", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(1 if run(sys.argv[1]) else 0)
