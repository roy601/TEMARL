"""Checks for selection, completed artifacts and resumed checkpoint capture."""
import tempfile
import unittest
from pathlib import Path

import torch

import run_s6_cost as cost
from strict_train import Interrupted

pilot = cost.pilot


def candidate(update, expense, protection, engagement, depth):
    return {"update": update, "val_cost": expense, "val_P1": protection, "val_E1": engagement,
            "val_depth": depth}


class CostTests(unittest.TestCase):
    def test_selection_prefers_protection_under_each_cap(self):
        rows = [candidate(1, 3.90, 0.20, 4, 4), candidate(2, 4.30, 0.30, 4, 4),
                candidate(3, 4.31, 0.90, 9, 9), candidate(4, 3.80, 0.10, 7, 7),
                candidate(5, 3.90, 0.20, 4, 4)]
        expected = {"e1_first": 3, "cost_3_90": 1, "cost_4_30": 2}
        self.assertEqual(cost.pick(rows), expected)
        self.assertEqual(cost.pick(rows[::-1]), expected)
        self.assertEqual(cost.pick(rows[2:3]), {"e1_first": 3, "cost_3_90": None, "cost_4_30": None})

    def test_selection_rejects_nonfinite_metrics(self):
        with self.assertRaisesRegex(ValueError, "finite"):
            cost.pick([candidate(1, float("nan"), 0.2, 5, 5)])

    def test_report_uses_common_seeds_and_keeps_reporting_cap_breaches(self):
        records = []
        for seed, learner in cost.cohort():
            row = candidate(1, 3.8, 0.2, 4, 4)
            selected = cost.pick([row])
            if seed == 0 and learner == "MAPPO":
                row = candidate(1, 4.0, 0.2, 4, 4)
                selected = cost.pick([row])
            records.append({"seed": seed, "learner": learner, "selected": selected, "curve": [row],
                            "final": {"1": {"E1": 100 if seed == 0 else 4, "P1": .2,
                                            "depth": 4, "cost": 4.4}}})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cost.report(root, records)
            report = (root / "SUMMARY.md").read_text(encoding="utf-8")
        self.assertIn("same 4/5 seeds", report)
        self.assertIn("| cost_3_90 | MAPPO | 4/5 | 4/4 | 4.000 | 20.00% | 4.000 | 4.400 |", report)
        self.assertIn("| 0 | MAPPO | cost_3_90 | Infeasible |", report)


def compare_resume(root, device):
    for learner in pilot.LEARNERS:
        kwargs = dict(hp=pilot.TINY_HP, steps=64, repeats=2)
        args = (0, learner, device)
        _, a = cost.run_cell(*args, root / "full", **kwargs)
        try:
            cost.run_cell(*args, root / "resume", stop_after_update=1, **kwargs)
        except Interrupted:
            pass
        else:
            raise AssertionError("Interrupted run unexpectedly finished")
        _, b = cost.run_cell(*args, root / "resume", **kwargs)
        for key in ("selected", "final", "diagnostics", "reward_accounting"):
            if a[key] != b[key]:
                raise AssertionError(f"{learner}: resume changed {key}")
        paths = [pilot.cell_path(root / phase, cost.FOLD, 0, learner, cost.OBJECTIVE)
                 for phase in ("full", "resume")]
        x, y = [torch.load(path / "checkpoints.pt", map_location="cpu", weights_only=True) for path in paths]
        if x.keys() != y.keys() or any(not torch.equal(weights[k], y[update][k])
                                       for update, weights in x.items() for k in weights):
            raise AssertionError(f"{learner}: resume changed candidate weights")
        if cost.run_cell(*args, root / "resume", **kwargs)[0] != "skip":
            raise AssertionError(f"{learner}: completed cell was not reused")


def smoke_job(item):
    learner, device, root = item
    pilot.devices.configure(device, pilot.THREADS)
    status, result = cost.run_cell(0, learner, device, root, hp=dict(pilot.HP, n_evals=1),
                                   steps=4096, repeats=2)
    if result["env_steps_achieved"] != 4096:
        raise AssertionError("Production-size PPO update was incomplete")
    return status, learner


def smoke(root, device):
    compare_resume(root, device)
    outcome = pilot.workers.run_jobs(
        [(learner, device, root / "parallel") for learner in pilot.LEARNERS], "test_s6_cost:smoke_job", 2,
        lambda kind, msg: print(kind, msg, flush=True))
    if outcome.get("done") != 2 or outcome.get("failed"):
        raise RuntimeError(f"S6 matched-cost parallel smoke failed: {outcome}")
    print("S6 MATCHED-COST SMOKE PASS: both learners, exact capture and resume, parallel PPO", flush=True)
