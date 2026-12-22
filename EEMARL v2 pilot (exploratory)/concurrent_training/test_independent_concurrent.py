"""Test local visibility, separated policies, and the masked rollout boundary."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import torch

from adapter import A, L_OCC, L_GRANTED, L_SIGHTED, L_TECH
from common import E, H_DIM, S, cells
from local_concurrent import Actors, LocalAdapter, actor_inputs
import run_independent_pilot as pilot
from train_independent_concurrent import critic_inputs, masked_gae


class LocalPilotTests(unittest.TestCase):
    def test_local_actor_rows_and_no_global_ippo_path(self):
        cfg, _ = cells.config()
        bank = SimpleNamespace(model=SimpleNamespace(reliability_prior=0.4),
                               embeddings=lambda windows: [np.full(H_DIM, w[-1][0] + 1) for w in windows])
        env = LocalAdapter(cfg, S.PRIMARY_RULES, bank)
        bundle = pilot.B.validation_bundles(pilot.C.pilot_fold("S2"), 0, 1, pilot.B.FINAL_SEED, cfg, max_offset=0)[0]
        env.reset(bundle)
        self.assertFalse(env.sighted.any())
        self.assertFalse(env.stored.any())
        high = next(iter(S.HIGH))
        _, _, count = env.step(np.full(A, high, dtype=np.int64))
        self.assertEqual(count, 2)
        self.assertEqual(env.ct["grants"], 1)
        self.assertEqual(env.ct["denials"], A - 1)
        self.assertFalse(env.local[:, L_OCC:L_GRANTED].any())
        for ag in range(A):
            self.assertEqual(bool(env.local[ag, L_SIGHTED]), bool(env.visible[ag].any()))
            self.assertTrue(np.all(env.histories[ag, ~env.stored[ag].astype(bool)] == 0))
            if not env.visible[ag].any():
                self.assertFalse(env.local[ag, L_TECH:L_TECH + E.NT].any())
        inputs = actor_inputs([env], "cpu")
        with patch.object(env, "global_critic_inputs", side_effect=AssertionError("global input read")):
            critic_inputs(inputs, [env], True)
            with self.assertRaises(AssertionError):
                critic_inputs(inputs, [env], False)

    def test_independent_actor_update_does_not_change_other_actors(self):
        actors = Actors(True, None)
        self.assertEqual(len(actors), A)
        peers = list(actors)[1:]
        untouched = [p.detach().clone() for actor in peers for p in actor.parameters()]
        opt = torch.optim.Adam(actors[0].parameters(), lr=0.01)
        sum(p.sum() for p in actors[0].parameters()).backward()
        opt.step()
        current = [p.detach() for actor in peers for p in actor.parameters()]
        self.assertTrue(all(torch.equal(a, b) for a, b in zip(untouched, current, strict=True)))

    def test_other_agents_inputs_do_not_change_local_logits(self):
        from adapter import LOCAL2_DIM
        from common import N_SLOTS

        args = (torch.randn(2, A, LOCAL2_DIM), torch.randn(2, A, N_SLOTS, H_DIM),
                torch.ones(2, A, N_SLOTS), torch.ones(2, A, N_SLOTS), torch.ones(2, A, N_SLOTS))
        for independent in (False, True):
            actors = Actors(independent, None).eval()
            before = actors(args)
            changed = [x.clone() for x in args]
            changed[0][:, 0] += 5
            changed[1][:, 0] *= 10
            after = actors(changed)
            self.assertTrue(torch.equal(before[:, 1:], after[:, 1:]))
            self.assertFalse(torch.equal(before[:, 0], after[:, 0]))

    def test_padding_keeps_bootstrap_and_terminal_behavior(self):
        reward = np.array([[1., 2.], [9., 3.]])
        values = np.ones((2, 2, 1))
        done = np.array([[0., 1.], [0., 0.]])
        valid = np.array([[True, True], [False, True]])
        a, _ = masked_gae(reward, done, values, np.array([[4.], [5.]]), valid, 1, 1)
        self.assertTrue(np.array_equal(a[:, :, 0], [[4., 1.], [0., 7.]]))

    def test_pair_plan_has_both_methods_for_every_seed(self):
        plan = pilot.cohort()
        self.assertEqual(len(plan), 20)
        for m, i in zip(plan[::2], plan[1::2], strict=True):
            self.assertEqual(m[:2], i[:2])
            self.assertEqual((m[-1], i[-1]), pilot.LEARNERS)
