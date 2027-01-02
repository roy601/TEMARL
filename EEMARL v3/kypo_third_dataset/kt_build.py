# -*- coding: utf-8 -*-
"""Step 3b-i: build the KYPO corpus in CasinoLimit's `steps.jsonl` schema (EEMARL v3).

Turns the KYPO zip (read by kypo_source) + the frozen rule labels (kypo_label 1.1) into
`out/steps.jsonl` + `out/vocab.json`, shaped exactly like `casinolimit_real/out/steps.jsonl`, so the
frozen CL-D1.0 world (`casinolimit_d1/cl_world.py`) and encoder (`casinolimit_encoder/cl_*`) can read
KYPO with no change to any frozen file.

Reads only the zip (passed as an argument); writes only inside the --out directory.

Zone mapping (the four CasinoLimit world zones are fixed labels; KYPO has at most three live hosts):

    attacker -> start      (entry zone: the attacker's own box, where commands are typed)
    server   -> bastion
    client   -> meet
    unused   -> intranet   (never occupied: KYPO sandboxes have <= 3 hosts)

This is a fixed bijection; the world's payoff depends only on each command's ATT&CK tactic, never on the
zone name, so the mapping changes nothing about the deception dynamics. `zone_raw` keeps the original
KYPO host name for traceability.

steps.jsonl fields (superset of what cl_data / cl_world / cl_split read):
  run, exec_index, cmd, machine (mapped zone), zone_raw, training, cmd_type,
  techniques_parent (sorted list over the 66), techniques_sub ([]), n_techniques,
  occurrence, n_occurrences (per (cmd, label-set) across the corpus in order),
  source_row (global 0-based index), start, end (UTC seconds), first_event, labelled_by, doubt.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kypo_label as L  # noqa: E402  (frozen rule labeller 1.1)
import kypo_source as K  # noqa: E402  (hash-pinned reader)

ZONE_MAP = {"attacker": "start", "server": "bastion", "client": "meet", "unused": "intranet"}
WORLD_ZONES = ("start", "bastion", "meet", "intranet")     # == casinolimit_d1/cl_world.MACHINES
LABELLED_BY = "kypo_rule_1.1"
VERSION = "kt_build 1.0 (2027-01-02)"


def vocab() -> list:
    """The 66 parent techniques (CasinoLimit's label space), sorted. Identical to casinolimit vocab.json."""
    return L.vocab()


def build_steps(zip_path: str, verify: bool = True) -> list:
    """Every KYPO command as one step dict, in UTC order within each run, runs sorted by id."""
    data = K.read(zip_path, verify=verify)
    steps = []
    occ = collections.Counter()                 # (cmd, label-set) -> running count
    source_row = 0
    for run in sorted(data["runs"], key=lambda r: r["run"]):
        recs = run["records"]                   # already UTC-ordered, ties by file order (kypo_source)
        for i, rec in enumerate(recs):
            cmd = rec.get("cmd") or ""
            labels = sorted(L.label(cmd, rec["cmd_type"], rec["machine"]))
            key = (cmd, tuple(labels))
            occ[key] += 1
            steps.append({
                "run": run["run"], "exec_index": i, "cmd": cmd,
                "machine": ZONE_MAP[rec["machine"]], "zone_raw": rec["machine"],
                "training": run["training"], "cmd_type": rec["cmd_type"],
                "techniques_parent": labels, "techniques_sub": [], "n_techniques": len(labels),
                "occurrence": occ[key], "source_row": source_row,
                "start": rec["t"], "end": rec["t"], "first_event": (i == 0),
                "labelled_by": LABELLED_BY, "doubt": False,
            })
            source_row += 1
    # n_occurrences = total count of each (cmd, label-set)
    for s in steps:
        s["n_occurrences"] = occ[(s["cmd"], tuple(s["techniques_parent"]))]
    return steps


def write(zip_path: str, out_dir: str, verify: bool = True) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    steps = build_steps(zip_path, verify=verify)
    with (out / "steps.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for s in steps:
            fh.write(json.dumps(s, ensure_ascii=False, sort_keys=True) + "\n")
    (out / "vocab.json").write_text(
        json.dumps({"parent_techniques": vocab()}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    runs = len({s["run"] for s in steps})
    labelled = sum(1 for s in steps if s["techniques_parent"])
    summary = {"version": VERSION, "labeller": L.VERSION, "zip_sha256": K.read(zip_path, verify=verify)["hashes"]["sha256"],
               "runs": runs, "steps": len(steps), "labelled": labelled,
               "zones_used": sorted({s["machine"] for s in steps})}
    (out / "BUILD.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("usage: python -I kt_build.py PATH/TO/data.zip OUTDIR", file=sys.stderr)
        raise SystemExit(2)
    s = write(sys.argv[1], sys.argv[2])
    print(f"runs {s['runs']}  steps {s['steps']}  labelled {s['labelled']}  zones {s['zones_used']}")
    print(f"wrote {sys.argv[2]}/steps.jsonl + vocab.json + BUILD.json")
