"""Regression tests for local-only inputs and the matched experiment lifecycle."""
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch

import run_strict as pilot
from eemarl import arms, paths
from eemarl.envs.env import E, EEMARLEnv
from eemarl.fusion.gmu import build_actor
from eemarl.fusion.reliability import RecentError
from strict_observation import EncoderCache, LocalEpisodes, actor_logits, critic_input
from strict_train import Interrupted, budget


def compare_resume(root, device, objective=None, *, fold="S2"):
    kwargs = dict(hp=pilot.TINY_HP, steps=64, repeats=2, objective=objective)
    for learner in pilot.LEARNERS:
        continuous = root / "continuous"
        resumed = root / "resumed"
        args = (fold, 0, learner, device)
        pilot.run_cell(*args, continuous, **kwargs)
        try:
            pilot.run_cell(*args, resumed, stop_after_update=1, **kwargs)
        except Interrupted:
            pass
        else:
            raise AssertionError("Training did not stop at the requested checkpoint")
        pilot.run_cell(*args, resumed, **kwargs)
        before = pilot.cell_path(continuous, fold, 0, learner, objective)
        after = pilot.cell_path(resumed, fold, 0, learner, objective)
        a, b = [paths.read_json(folder / "result.json") for folder in (before, after)]
        for key in ("identity_sha256", "best_update", "final", "diagnostics", "parameter_change", "reward_accounting"):
            if a[key] != b[key]:
                raise AssertionError(f"{learner}: resume changed {key}")
        if (before / "rows.json.gz").read_bytes() != (after / "rows.json.gz").read_bytes():
            raise AssertionError(f"{learner}: resume changed episode rows")
        x, y = [torch.load(folder / "actor.pt", map_location="cpu", weights_only=True)
                for folder in (before, after)]
        if x.keys() != y.keys() or any(not torch.equal(x[name], y[name]) for name in x):
            raise AssertionError(f"{learner}: resume changed actor tensors")
        status, _ = pilot.run_cell(*args, resumed, **kwargs)
        if status != "skip":
            raise AssertionError(f"{learner}: complete cell was not reused")


def smoke_job(item):
    fold, learner, device, root, objective = item
    pilot.devices.configure(device, pilot.THREADS)
    status, result = pilot.run_cell(fold, 0, learner, device, root,
                                    steps=4096, repeats=2, hp=dict(pilot.HP, n_evals=1), objective=objective)
    if result["env_steps_achieved"] != 4096:
        raise AssertionError("Smoke worker did not complete the production-size PPO update")
    return status, f"{fold}/{learner}: production-size PPO update verified"


def smoke_workers(root, device, objective=None, *, folds=("S2", "S3")):
    outcome = pilot.workers.run_jobs(
        [(fold, learner, device, root, objective) for fold, learner in zip(folds, pilot.LEARNERS, strict=True)],
        "test_strict:smoke_job", 2,
        lambda kind, message: print(kind, message, flush=True),
    )
    if outcome["done"] != 2 or outcome["failed"]:
        raise AssertionError(f"Spawned-worker smoke failed: {outcome}")


class StrictTests(unittest.TestCase):
    def test_s6_fixed_reward_cohort(self):
        self.assertEqual(pilot.OBJECTIVES["goal_loss_depth"], (5.0, 0.2))
        self.assertEqual(pilot.planned_cells(False, True),
                         [("S6", seed, learner, "goal_loss_depth")
                          for seed in range(5) for learner in ("MAPPO", "IPPO")])
        self.assertEqual(len(pilot.planned_cells(True)), 60)
        _, _, training, _, final, _ = pilot.designs("S6", 0, 2)
        self.assertTrue({r["id"] for r in training}.isdisjoint({spec.run_id for spec in final}))
        self.assertTrue(any(spec.p1 for spec in final))

    @classmethod
    def setUpClass(cls):
        pilot.devices.configure("cpu", pilot.THREADS)
        cls.model, cls.record = pilot.load_encoder("S2", 0, "cpu")
        cls.actor = build_actor(arms.get("allpos_MAPPO").fusion).eval()
        cls.actor.configure_reliability(cls.model)
        cls.recent = RecentError.from_actor(cls.actor)
        cls.cfg, cls.rules, _, _, specs, _ = pilot.designs("S2", 0, 2)
        cls.spec = specs[0]

    def vec(self, specs, centralised=False, strict_feedback=False):
        bank = EncoderCache(self.model, self.record["window"], "cpu")
        return LocalEpisodes(bank, self.recent, self.cfg, self.rules, 64, specs, centralised=centralised,
                             strict_feedback=strict_feedback)

    def test_matched_cohort_and_old_world(self):
        self.assertEqual(len(set(pilot.plan())), 20)
        self.assertEqual(E.N_AGENTS, 4)
        self.assertEqual(self.cfg.k_capacity, 2)
        self.assertEqual(budget(pilot.STEPS), (250, 1_024_000))
        for fold in pilot.FOLDS:
            _, _, training, select, final, labels = pilot.designs(fold, 0, 2)
            self.assertTrue(set(run["id"] for run in training).isdisjoint(label["run"] for label in labels))
            self.assertEqual([spec.run_id for spec in select], [spec.run_id for spec in final])
            self.assertFalse(np.array_equal(select[0].u, final[0].u))

    def test_observations_identical_and_only_central_critic_changes(self):
        a = self.vec([self.spec], True, strict_feedback=True)
        b = self.vec([self.spec], strict_feedback=True)
        actions = np.array([[0, 2, 1, 0]])
        for _ in range(min(5, self.spec.horizon)):
            for field in ("local", "hcur", "rcur"):
                np.testing.assert_array_equal(getattr(a, field), getattr(b, field))
            self.assertIsNone(b.glob)
            self.assertEqual(a.glob[0, E.S_REMAIN], 0)
            np.testing.assert_array_equal(a.local[:, :, [E.O_LOAD, E.O_STEP, E.O_WIRED]], 0)
            x = critic_input(True, a.local, a.hcur, a.rcur, a.glob)
            y = critic_input(False, b.local, b.hcur, b.rcur, None)
            self.assertEqual(x.shape, y.shape)
            np.testing.assert_array_equal(x[:, :-E.GLOBAL_DIM], y[:, :-E.GLOBAL_DIM])
            np.testing.assert_array_equal(y[:, -E.GLOBAL_DIM:], 0)
            altered = critic_input(True, a.local, a.hcur, a.rcur, a.glob + 1)
            self.assertFalse(np.array_equal(x, altered))
            np.testing.assert_array_equal(y, critic_input(False, b.local, b.hcur, b.rcur, a.glob + 1))
            ra, da, _ = a.step(actions)
            rb, db, _ = b.step(actions)
            np.testing.assert_array_equal(ra, rb)
            np.testing.assert_array_equal(da, db)
            if da[0]:
                break

    def test_other_zone_label_and_future_suffix_do_not_enter_local_features(self):
        positions = self.spec.positions.copy()
        positions[0] = E.AGENT_ZONE[0]
        goal = self.spec.goal_cmd.copy()
        goal[0] = False
        original = replace(self.spec, positions=positions, goal_cmd=goal, commands=((0,),) + self.spec.commands[1:])
        altered = replace(original, commands=((1,),) + original.commands[1:])
        future = replace(original, commands=original.commands[:1] + ((2,),) + original.commands[2:-1],
                         positions=positions[:-1], goal_cmd=goal[:-1], u=original.u[:, :-1])
        zone_agent = 0
        vec = self.vec([original, altered, future], True, strict_feedback=True)
        np.testing.assert_array_equal(vec.local[:, :, E.O_SIGHTED], 0)
        np.testing.assert_array_equal(vec.hcur, 0)
        vec.step(np.zeros((3, E.N_AGENTS), np.int64))
        others = [i for i in range(E.N_AGENTS) if i != zone_agent]
        self.assertNotEqual(vec.windows[0][zone_agent], vec.windows[1][zone_agent])
        self.assertTrue(all(not vec.windows[row][agent] for row in range(3) for agent in others))
        for field in ("local", "hcur", "rcur"):
            data = getattr(vec, field)
            np.testing.assert_array_equal(data[0, others], data[1, others])
            np.testing.assert_array_equal(data[0], data[2])
        np.testing.assert_array_equal(vec.glob[0], vec.glob[2])
        with torch.no_grad():
            logits = actor_logits(self.actor, vec.local, vec.hcur, vec.rcur, "cpu").reshape(3, E.N_AGENTS, -1)
        torch.testing.assert_close(logits[0, others], logits[1, others], rtol=0, atol=0)
        torch.testing.assert_close(logits[0], logits[2], rtol=0, atol=0)

    def test_proposal_replay_preserves_original_transitions(self):
        env = EEMARLEnv(self.cfg, 64, self.rules)
        env.reset(self.spec)
        vec = self.vec([self.spec])
        rng = np.random.default_rng(190)
        while not env.done:
            act = rng.integers(0, E.N_ACTIONS, E.N_AGENTS)
            reward, terminal, _ = env.step(act)
            rewards, done, final = vec.step(act[None])
            self.assertEqual(np.float32(reward), rewards[0])
            self.assertEqual(terminal, done[0])
        self.assertEqual(final, [env.episode_stats()])

    def test_local_recent_error_never_updates_another_agent(self):
        vec = self.vec([self.spec])
        zone = E.AGENT_ZONE[0]
        labels = (0, 1)
        i, ag, key = vec.observe(0, zone, labels)
        vec.hcur[i, ag] = vec.bank.embeddings([key])[0]
        other_before = vec.rcur[0, 1:].copy()
        vec.observe(0, zone, (2,))
        self.assertEqual(len(vec.scores[0][0]), 1)
        self.assertTrue(all(not scores for scores in vec.scores[0][1:]))
        np.testing.assert_array_equal(vec.rcur[0, 1:], other_before)
        self.assertIsNone(vec.observe(0, -1, labels))

    def test_redirect_uses_the_executed_zone(self):
        goal = np.zeros_like(self.spec.goal_cmd)
        spec = replace(self.spec, goal_cmd=goal)
        vec = self.vec([spec])
        partner = E.AGENT_ZONE[1]
        vec.envs[0].pending = partner
        vec.step(np.zeros((1, E.N_AGENTS), np.int64))
        self.assertEqual(vec.envs[0].zone, partner)
        self.assertEqual(tuple(vec.windows[0][1]), (spec.commands[0],))
        self.assertTrue(all(not vec.windows[0][agent] for agent in (0, 2, 3)))

    def test_reward_pilot_allowlist(self):
        self.assertEqual(len(set(pilot.planned_cells(True))), 60)
        bank = EncoderCache(self.model, self.record["window"], "cpu")
        vec = LocalEpisodes(bank, self.recent, self.cfg, self.rules, 64, [self.spec], objective="control")
        env = vec.envs[0]
        env.t, env.zone, env.cur_cmd = 1, E.AGENT_ZONE[0], (1,)
        vec.obs(0)
        before = vec.local.copy()
        env.compromised[:] = 1
        env.load = 2
        env.t += 1
        env.pending = E.AGENT_ZONE[0]
        vec.obs(0)
        np.testing.assert_array_equal(vec.local, before)
        self.assertEqual(before[0, 0, E.O_TECH + 1], 1)
        np.testing.assert_array_equal(before[0, 1:, E.O_TECH + 1], 0)
        self.assertIsNone(vec.glob)

    def test_reward_terms_use_eligible_losses_and_distinct_new_techniques(self):
        bank = EncoderCache(self.model, self.record["window"], "cpu")
        for eligible, expected_penalty in ((True, 5), (False, 0)):
            spec = replace(self.spec, p1=eligible)
            vec = LocalEpisodes(bank, self.recent, self.cfg, self.rules, 64, [spec],
                                objective="goal_loss_depth")
            env = vec.envs[0]
            transitions = iter([(False, {0, 1}), (False, {0, 1}), (True, {0, 1, 2})])

            def step(_):
                terminal, depth = next(transitions)
                env.depth_set = depth
                return 1.0, terminal, dict(objective=terminal, zone=-1, labels=())

            with patch.object(env, "step", side_effect=step):
                rewards = [vec.step(np.zeros((1, E.N_AGENTS), np.int64))[0][0] for _ in range(3)]
            np.testing.assert_allclose(rewards, [1.4, 1.0, 1.2 - expected_penalty], atol=1e-7)
            self.assertEqual(vec.accounting["eligible_losses"], int(eligible))
            self.assertEqual(vec.accounting["new_techniques"], 3)
            self.assertAlmostEqual(vec.accounting["depth_bonus"], 0.6)

    def test_full_lifecycle_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            compare_resume(root, "cpu")
            dest = pilot.cell_path(root / "resumed", "S2", 0, "IPPO")
            (dest / "rows.json.gz").write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "file hash mismatch"):
                pilot.run_cell("S2", 0, "IPPO", "cpu", root / "resumed",
                               hp=pilot.TINY_HP, steps=64, repeats=2)
            pilot.results_lock(root, "cpu", write=True)
            with patch.object(pilot, "stack_of", return_value={"device": "different"}):
                with self.assertRaisesRegex(RuntimeError, "device stack differs"):
                    pilot.results_lock(root, "cpu")


if __name__ == "__main__":
    unittest.main()
