"""Isolation, artifact and replay checks for independent S6 IPPO."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch

import run_s6_independent as independent
from independent_ippo import Actors, LocalPPO, LOCAL_VALUE_DIM
from strict_train import E, M, Interrupted

pilot = independent.pilot


def compare_resume(root, device):
    args = dict(hp=pilot.TINY_HP, steps=64, repeats=2)
    _, uninterrupted = independent.run_cell(0, device, root / "straight", **args)
    try:
        independent.run_cell(0, device, root / "resumed", **args, stop_after_update=1)
    except Interrupted:
        pass
    else:
        raise AssertionError("Smoke did not interrupt training")
    _, resumed = independent.run_cell(0, device, root / "resumed", **args)
    if resumed["curve"] != uninterrupted["curve"]:
        raise AssertionError("Resume changed selection scores")
    path = lambda phase: independent.folder(root / phase, 0) / "checkpoints.pt"
    a, b = (torch.load(path(phase), map_location="cpu", weights_only=True) for phase in ("straight", "resumed"))
    for update in a:
        for name in a[update]:
            if not torch.equal(a[update][name], b[update][name]):
                raise AssertionError(f"Resume changed actor tensor {update}/{name}")
    if independent.run_cell(0, device, root / "resumed", **args)[0] != "skip":
        raise AssertionError("Verified cell was not reused")


class IndependentTests(unittest.TestCase):
    def test_changing_one_agents_observation_leaves_other_logits_exactly_equal(self):
        torch.manual_seed(25)
        actors = Actors("gmu")
        n = E.N_AGENTS
        local, history, recent = torch.randn(n * 2, E.LOCAL_DIM), torch.randn(n * 2, M.H_DIM), torch.ones(n * 2)
        first = actors(local, history, recent=recent)
        local[1::n].add_(10)
        history[1::n].sub_(20)
        second = actors(local, history, recent=recent)
        self.assertFalse(torch.equal(first[1::n], second[1::n]))
        mask = torch.arange(n * 2) % n != 1
        self.assertTrue(torch.equal(first[mask], second[mask]))

    def test_update_cannot_touch_other_agents_weights_or_statistics(self):
        torch.manual_seed(10)
        hp = dict(pilot.TINY_HP, n_minibatch=2)
        actors = Actors("gmu")
        learners = [LocalPPO(actor, "cpu", hp, i) for i, actor in enumerate(actors)]
        self.assertEqual(len({id(learner.norm) for learner in learners}), E.N_AGENTS)
        params = [list(learner.actor.parameters()) + list(learner.critic.parameters()) for learner in learners]
        self.assertEqual(len({p.data_ptr() for group in params for p in group}), sum(map(len, params)))
        first_linear = next(layer for layer in learners[0].critic.net if isinstance(layer, torch.nn.Linear))
        self.assertEqual(first_linear.in_features, LOCAL_VALUE_DIM)
        before = [[p.detach().clone() for p in group] for group in params]
        sample = (torch.randn(2, 2, E.LOCAL_DIM), torch.randn(2, 2, M.H_DIM), torch.ones(2, 2))
        learners[0].update(sample, torch.zeros((2, 2), dtype=torch.long), torch.zeros((2, 2)),
                           np.zeros((2, 2), np.float32), np.zeros(2, np.float32),
                           np.array([[1, 0], [0, 2]], np.float32), np.zeros((2, 2), np.float32), hp)
        self.assertTrue(any(not torch.equal(a, b) for a, b in zip(params[0], before[0], strict=True)))
        for learner, group, old in zip(learners[1:], params[1:], before[1:], strict=True):
            self.assertTrue(all(torch.equal(a, b) for a, b in zip(group, old, strict=True)))
            self.assertEqual(learner.norm.debias, 0)
            self.assertFalse(learner.opt_a.state)
            self.assertFalse(learner.opt_c.state)

    def test_training_and_evaluation_never_read_global_state(self):
        from unittest.mock import patch

        def fail(*args):
            raise AssertionError("Independent IPPO requested global state")

        with tempfile.TemporaryDirectory() as temp, patch("strict_observation.EEMARLEnv.global_state", fail):
            root = Path(temp)
            _, result = independent.run_cell(0, "cpu", root, hp=pilot.TINY_HP, steps=64, repeats=2)
            # Make the replay exercise a selected checkpoint regardless of small-run scores.
            with patch("run_s6_checkpoint.select", return_value=dict(cost_only=1, cost_and_floors=1)):
                evaluated = independent.evaluate_cell(root, result, "cpu", repeats=2, selection_repeats=2)
                self.assertTrue(evaluated["outcomes"]["1"]["rows"])
            weights = independent.folder(root, 0) / "checkpoints.pt"
            with weights.open("ab") as stream:
                stream.write(b"corrupted")
            with self.assertRaisesRegex(ValueError, "hash differs"):
                independent.run_cell(0, "cpu", root, hp=pilot.TINY_HP, steps=64, repeats=2)

    def test_exact_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            compare_resume(Path(temp), "cpu")
