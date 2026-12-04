"""Validation-only pilot (no test data): python checks/pilot.py <repo> <world> <arm> <steps> [n_checks] [device]."""
import sys, time
from pathlib import Path
import torch
torch.set_num_threads(1)
REPO = Path(sys.argv[1]); world = sys.argv[2]; arm = sys.argv[3]; steps = int(sys.argv[4])
DC = REPO / "deception_comparison"
sys.path.insert(0, str(DC / "adapted" / "hawkeyes")); sys.path.insert(1, str(DC / "track_a_our_env")); sys.path.insert(2, str(DC / "d1_2"))
import common as CM, run_d12 as RD
CM.load_world(world)
import hawkeyes_adapter as H
fold = RD.world_folds(world)[0]
cfg, ms = RD.config(world)
if world == "camlds":
    import run_d1; tr = run_d1.P.runs(fold, "train")
else:
    import cl_world; tr = cl_world.runs(fold, "train")
va = RD.specs(world, fold, "val", 0, cfg)
t0 = time.time()
res = H.train(CM.E, CM.evaluate, CM.summary, world, tr, va, cfg, 0, steps, ms, arm, n_checks=int(sys.argv[5]) if len(sys.argv) > 5 else 5, verbose=True,
              device=sys.argv[6] if len(sys.argv) > 6 else "cpu")
dt = time.time() - t0
print(f"{sys.argv[6] if len(sys.argv) > 6 else 'cpu'} {world} {arm} fold {fold['fold']}: {steps} steps in {dt:.0f} s -> {dt/steps*2e6/60:.0f} min per 2M; best {res['best_val']} at {res['best_step']}; init {res['init_zones']}")
