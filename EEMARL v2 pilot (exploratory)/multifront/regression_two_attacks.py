# -*- coding: utf-8 -*-
"""Own process, N_SLOTS = 2 (the earlier pilots' world): this folder's code must give the earlier classes' numbers.
Run by `test_two_attack_mode_equals_the_earlier_pilot`; not used by any experiment."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "goal_loss_pilot"), str(HERE.parent / "concurrent_training"), str(HERE)]

import goal_reward as GR  # noqa: E402  the earlier pilots load the shared modules with two streams
import numpy as np  # noqa: E402
import torch  # noqa: E402

import common as C  # noqa: E402

# mf_common insists on three streams; for this comparison the same source is executed with two
src = (HERE / "mf_common.py").read_text(encoding="utf-8").replace("N_SLOTS = 3 ", "N_SLOTS = 2 ", 1)
mod = type(sys)("mf_common")
mod.__file__ = str(HERE / "mf_common.py")
sys.modules["mf_common"] = mod
exec(compile(src, mod.__file__, "exec"), mod.__dict__)
import mf_actor as ACT  # noqa: E402
import mf_adapter as D  # noqa: E402
import bundles as B  # noqa: E402
import actor as OLD  # noqa: E402

assert mod.N_SLOTS == C.N_SLOTS == 2
cfg, _ = C.cells.config()
rng = np.random.default_rng(0)
fold = C.cells.fold_by_id("S2")
bundles = B.validation_bundles(dict(fold, test_runs=[]), 0, 1, 1, cfg)[::3]
hist = {}


def table(s):
    return hist.setdefault(s.run_id, np.random.default_rng(len(hist)).random((s.horizon + 1, C.H_DIM)).astype(np.float32))


GR._CONTEXT = {"penalty": 5.0, "adapters": []}
torch.manual_seed(0)
new, old = ACT.AnnounceActor(), OLD.TwoStreamGatedActor(True)
old.load_state_dict({k.replace("head.inner.", "head."): v for k, v in new.state_dict().items() if not k.startswith("listen.")})
import evaluate as EV  # noqa: E402

ticks = 0
for setting in ("primary_K1_dead0", "K2_dead0.4"):
    rules = C.S.SETTINGS[setting]
    for b in bundles:
        x, y = D.FrontAdapter(cfg, rules), GR.GoalLossAdapter(cfg, rules)
        x.reset(b, [table(s) for s in b.specs]), y.reset(b, [table(s) for s in b.specs])
        while not x.done:
            for central in (True, False):
                assert np.array_equal(x.critic_input(central), y.critic_input(central))
            with torch.no_grad():
                assert torch.equal(new.encode(*EV.actor_tensors([x], "cpu"))[0], old(*EV.actor_tensors([y], "cpu")[:4], recent=EV.actor_tensors([y], "cpu")[4]))
            a = np.where(rng.random(4) < .5, 0, rng.integers(0, 6, 4))
            r1, d1, _, n1 = x.step(a)
            r2, d2, _, n2 = y.step(a)
            assert abs(r1 - r2) < 1e-12 and (d1, n1) == (d2, n2)
            ticks += 1
        assert x.row() == y.row()
assert GR.CI.critic_dim(True) == D.critic_dim(True) == 468 and GR.CI.critic_dim(False) == D.critic_dim(False) == 238
print("REGRESSION PASS", len(bundles) * 2, "bundles,", ticks, "ticks")
