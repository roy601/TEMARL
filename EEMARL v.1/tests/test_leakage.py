# -*- coding: utf-8 -*-
"""Leakage and fairness (correction prompt Section 10). Includes deliberate attempts to read the future that
must fail."""
import copy
import inspect
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

import helpers as H
from eemarl import arms, cells
from eemarl.envs.env import E, EEMARLEnv, LeakageError
from eemarl.envs.rules import PRIMARY
from eemarl.marl import evaluate as EV
from eemarl.marl import trainer
from eemarl.metrics import compute as MC

B = H.paths.load_gate_module().B


def _alter_future(spec, t):
    """A copy of `spec` whose commands, recorded zones and goal flags from step t on are changed."""
    import dataclasses
    cmds = list(spec.commands)
    for i in range(t, len(cmds)):
        cmds[i] = tuple((c + 11) % 81 for c in cmds[i]) or (5,)
    pos, goal = copy.deepcopy(spec.positions), copy.deepcopy(spec.goal_cmd)
    pos[t:] = np.where(pos[t:] == E.AGENT_ZONE[0], E.AGENT_ZONE[1], E.AGENT_ZONE[0])
    goal[t:] = ~goal[t:]
    return dataclasses.replace(spec, commands=type(spec.commands)(cmds), positions=pos, goal_cmd=goal)


class TestDeliberateLeakageFails(unittest.TestCase):
    def setUp(self):
        self.cfg = H.cfg()
        self.specs = H.specs(H.P.runs(H.fold0(), "val"), H.R.VAL_SEED, 1)

    def test_sealed_env_refuses_next_command_and_zone(self):
        env = EEMARLEnv(self.cfg).reset(self.specs[0])
        env.future_sealed = True
        with self.assertRaises(LeakageError):
            env.peek_next_command()
        with self.assertRaises(LeakageError):
            env.peek_next_zone()

    def test_clairvoyant_policy_fails_in_a_learned_policy_evaluation(self):
        for pol in (B.ClairvoyantCoordPolicy(self.cfg), B.ClairvoyantLocalPolicy(self.cfg)):
            with self.assertRaises(LeakageError):
                EV.evaluate(None, self.specs, None, self.cfg, policy=pol)

    def test_clairvoyant_runs_only_when_explicitly_allowed(self):
        rows, _ = EV.evaluate(None, self.specs, None, self.cfg, policy=B.ClairvoyantCoordPolicy(self.cfg),
                              allow_future=True)
        self.assertEqual(len(rows), len(self.specs))

    def test_training_environments_are_sealed(self):
        class Pool:                                    # cycles through the fold's validation specs
            def __init__(self, specs):
                self.specs, self.i = specs, 0

            def next(self):
                self.i += 1
                return self.specs[(self.i - 1) % len(self.specs)]

        bank = H.R.marl.HistoryBank(None, H.R.data.W, h_zero=True)
        vec = trainer.VecEnv(3, self.cfg, PRIMARY, trainer.EpisodeSource(Pool(self.specs), bank, 4), 64)
        for e in vec.envs:
            self.assertTrue(e.future_sealed)
            with self.assertRaises(LeakageError):
                e.peek_next_command()

    def test_reference_policies_used_by_learned_comparisons_do_not_peek(self):
        G = H.paths.load_gate_module()
        train = H.P.runs(H.fold0(), "train")
        for pol in (B.NullPolicy(), B.RandomPolicy(0), B.ReactivePolicy(self.cfg), B.FixedJointPolicy((1, 2, 0, 0)),
                    G.TransitionPlanner(train, self.cfg)):
            EV.evaluate(None, self.specs, None, self.cfg, policy=pol)      # sealed: would raise if it peeked


class TestPastOnly(unittest.TestCase):
    """What a learned actor receives at decision step t (local observation, h) is unchanged when every
    command, zone and goal flag from step t on is altered."""

    @classmethod
    def setUpClass(cls):
        cls.cfg = H.cfg()
        cls.spec = max(H.specs(H.P.runs(H.fold0(), "val"), H.R.VAL_SEED, 1), key=lambda s: s.horizon)
        cls.model = H.smoke_encoder("allpos")[0]

    def test_local_observation_ignores_future(self):
        compared = differs_after = 0
        for t in (1, 3, self.spec.horizon // 2):
            obs, glob_after = [], []
            for s in (self.spec, _alter_future(self.spec, t)):
                env = EEMARLEnv(self.cfg).reset(s)
                for _ in range(t):
                    env.step(np.array([1, 0, 2, 0]))
                    if env.done:
                        break
                if env.done:
                    break
                obs.append(env.local_obs().copy())
                env.step(np.array([1, 0, 2, 0]))            # step t reveals the (altered) zone and command
                glob_after.append(env.global_state().copy())
            if len(obs) == 2:
                np.testing.assert_array_equal(obs[0], obs[1], err_msg=f"step {t}")
                compared += 1
                differs_after += not np.array_equal(glob_after[0], glob_after[1])
        self.assertGreater(compared, 0)
        self.assertGreater(differs_after, 0)                   # the alteration is real and visible afterwards

    def test_history_row_ignores_future(self):
        t = self.spec.horizon // 2
        a = H.R.marl.HistoryBank(self.model, H.R.data.W).table(self.spec)
        b = H.R.marl.HistoryBank(self.model, H.R.data.W).table(_alter_future(self.spec, t))
        np.testing.assert_array_equal(a[:t + 1], b[:t + 1])       # rows 0..t use commands [0, t) only
        self.assertFalse(np.array_equal(a[t + 1:], b[t + 1:]))   # sanity: the alteration is visible later

    def test_actor_receives_only_tensors(self):
        src = inspect.getsource(EV.evaluate)
        self.assertIn("actor(L[:, ag], Ht, return_gate=True)", src)


class TestFoldsAndSelection(unittest.TestCase):
    def test_fold_membership_disjoint(self):
        fs = cells.folds()
        self.assertEqual(len(fs), 32)
        for f in fs:
            tr, va, te = set(f["train_runs"]), set(f["val_runs"]), set(f["test_runs"])
            self.assertFalse(tr & te or va & te or tr & va, f["fold"])
            self.assertEqual({r["id"] for r in H.P.runs(f, "test")}, te)

    def test_encoder_validation_never_reads_test_windows(self):
        from eemarl.encoders import registry
        real = registry.data.fold_data

        class Guard(dict):
            def __getitem__(self, k):
                if k.startswith("test"):
                    raise AssertionError(f"encoder code read {k}")
                return super().__getitem__(k)

        model = H.smoke_encoder("allpos")[0]
        with mock.patch.object(registry.data, "fold_data", lambda f, *a, **k: Guard(real(f, *a, **k))):
            registry._validation_metrics(model, H.fold0(), "cpu")
        self.assertNotIn("test_inputs", inspect.getsource(registry))

    def test_training_and_checkpoint_selection_never_touch_test_runs(self):
        H.smoke_encoder("allpos")
        real_runs, real_specs = cells.P.runs, cells.eval_specs

        def runs(fold, split):
            if split == "test":
                raise AssertionError("a test run was requested during training or checkpoint selection")
            return real_runs(fold, split)

        def specs(fold, split, *a):
            if split == "test":
                raise AssertionError("test episodes were requested during training or checkpoint selection")
            return real_specs(fold, split, *a)

        with tempfile.TemporaryDirectory() as d, mock.patch.object(cells.P, "runs", runs), \
                mock.patch.object(cells, "eval_specs", specs):
            rec = cells.run_cell("allpos_MAPPO", H.fold0(), 0, "cpu", out=Path(d), env_steps=256, repeats=2,
                                 hp=H.tiny_hp(), enc_root=H.SMOKE / "encoders", test=False)
        self.assertIsNone(rec["sealed_test_sha256"])

    def test_incomplete_or_smoke_cell_is_never_counted(self):
        with tempfile.TemporaryDirectory() as d:
            cells.run_cell("NoHistory_IPPO", H.fold0(), 0, "cpu", out=Path(d), env_steps=256, repeats=2,
                           hp=H.tiny_hp(), test=True)
            self.assertFalse(cells.cell_complete("NoHistory_IPPO", H.fold0()["fold"], 0, Path(d)))


class TestFairness(unittest.TestCase):
    def test_same_episodes_for_every_arm(self):
        self.assertNotIn("arm", inspect.signature(cells.eval_specs).parameters)
        cfg, _ = cells.config()
        a, la = cells.eval_specs(H.fold0(), "val", 3, 2, cfg)
        b, lb = cells.eval_specs(H.fold0(), "val", 3, 2, cfg)
        self.assertEqual(la, lb)
        for x, y in zip(a, b):
            self.assertEqual((x.run_id, x.commands), (y.run_id, y.commands))
            np.testing.assert_array_equal(x.u, y.u)

    def test_same_capacity_rules_and_actions_for_every_arm(self):
        cfg, rules = cells.config()
        self.assertEqual(cfg.k_capacity, 2)
        self.assertEqual(rules, PRIMARY)
        self.assertEqual(rules.capacity, "hard")
        self.assertNotIn("arm", inspect.signature(cells.config).parameters)
        self.assertEqual(E.N_ACTIONS, 6)

    def test_information_and_parameter_counts_reported(self):
        from eemarl.fusion import gmu
        model, rec = H.smoke_encoder("allpos")
        for name in ("allpos_MAPPO", "allpos_IPPO", "NoHistory_MAPPO"):
            arm = arms.get(name)
            actor = gmu.build_actor(arm.fusion)
            a = cells.architecture(arm, model if arm.encoder else None, rec if arm.encoder else None, actor,
                                   H.R.marl.critic_dim(arm.centralised), H.fold0(), 0, 1, 1, {})
            for key in ("actor_parameters", "critic_parameters", "critic_input_dim", "encoder_parameters",
                        "learner_class", "actor_input"):
                self.assertIn(key, a)
        self.assertGreater(H.R.marl.critic_dim(True), H.R.marl.critic_dim(False) - 1)

    def test_metric_code_has_no_environment_access(self):
        src = inspect.getsource(MC)
        for banned in ("peek_next", ".spec.", "EEMARLEnv("):
            self.assertNotIn(banned, src)


if __name__ == "__main__":
    unittest.main()
