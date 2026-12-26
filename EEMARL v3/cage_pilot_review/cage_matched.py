"""Matched rule audit for the cage_pilot: rules on EACH learner seed's own select bundles (the bundles its learning
curve was evaluated on: learning.train_cell -> evaluation_bundles(fold, seed, select_bundles)). Writes only to the output folder it is given.
  python cage_matched.py ../cage_pilot matched MF1 10        (run from this folder; the output folder must exist)"""
import json, sys, time
from pathlib import Path
PILOT, OUTD, FOLD, SEED = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4])
sys.path.insert(0, str(PILOT)); sys.path.insert(0, str(Path(__file__).parent))
import cage_audit_local as L
import cage_common as K
from environment import History, Mission
from learning import aggregate
t0 = time.time()
bank = History(L.Zero())
bundles = K.evaluation_bundles(FOLD, SEED, K.CFG["select_bundles"])
out = {}
for kind in ("ordinary", "fixed_low", "local", "local_no_lure", "messages", "joint_local", "joint_privileged"):
    rows = []
    for b in bundles:
        e = Mission(bank); e.reset(b)
        while not e.done:
            e.step(L.policy(kind, e))
        rows.append(e.summary())
    out[kind] = aggregate(rows)
(OUTD / f"{FOLD}_s{SEED}.json").write_text(json.dumps(out, indent=1))
print(FOLD, SEED, "done", round(time.time() - t0), "s", flush=True)
