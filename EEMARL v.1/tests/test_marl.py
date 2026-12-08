# -*- coding: utf-8 -*-
"""MAPPO and IPPO correctness (correction prompt Section 4), budget convention and interrupted-run resume."""
import inspect
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import numpy as np
import torch

import helpers as H
from eemarl import arms
from eemarl.envs.env import EEMARLEnv
from eemarl.fusion import gmu
from eemarl.marl import evaluate as EV
from eemarl.marl import trainer

E, M = H.E, H.R.marl


def _state_with_two_decoys():
    f = H.fold0()
    sp = H.specs(H.P.runs(f, "train")[:1], 3)[0]
    env = EEMARLEnv(H.cfg(), 64).reset(sp)
    env.step([1, 2, 0, 0])
    env.step([1, 2, 0, 0])
    return env


class MAPPOTests(unittest.TestCase):
    def test_actor_reads_local_observation_only(self):
        actor = gmu.GatedActor(True)
        self.assertEqual(actor.trunk.state_dim, E.LOCAL_DIM)
        with self.assertRaises(RuntimeError):                     # a global state does not fit the actor
            actor(torch.zeros(2, E.GLOBAL_DIM), torch.zeros(2, gmu.H_DIM))
        src = inspect.getsource(trainer.train) + inspect.getsource(EV.evaluate)
        for call in ("actor(Lt, Ht", "actor(Lb[ix], Hb[ix], recent=RCb[ix])", "actor(L[:, ag], Ht"):
            self.assertIn(call, src)
        self.assertNotIn("critic", inspect.getsource(EV))           # the critic never acts at execution

    def test_centralised_critic_gets_global_state(self):
        self.assertEqual(M.critic_dim(True), E.GLOBAL_DIM + gmu.H_DIM + E.N_AGENTS)
        env = _state_with_two_decoys()
        loc, h = env.local_obs()[None], np.zeros((1, gmu.H_DIM), np.float32)
        g1 = env.global_state()[None]
        x1 = M.critic_input(True, loc, h, g1)
        x2 = M.critic_input(True, loc, h, g1 + 1.0)
        self.assertFalse(np.array_equal(x1, x2))

    def test_team_reward_and_no_agent_masks(self):
        """One shared scalar reward per step reaches every agent's advantage; all 4 agents act every step."""
        env = _state_with_two_decoys()
        r, _, _ = env.step([0, 0, 0, 0])
        self.assertIsInstance(r, float)
        rew = np.ones((3, 2), np.float32)
        vals = np.zeros((3, 2, E.N_AGENTS), np.float32)
        adv, _ = M.compute_gae(rew, np.zeros((3, 2), np.float32), vals, np.zeros((2, E.N_AGENTS), np.float32),
                               0.99, 0.95)
        self.assertTrue(np.allclose(adv, adv[..., :1]))           # identical for all agents given equal values
        with self.assertRaises(ValueError):
            env.step([0, 0, 0])                                   # every agent must act (no masks)

    def test_actor_and_critic_update(self):
        for name in ("allpos_MAPPO", "allpos_IPPO"):
            pc = H.tiny_train(name)["parameter_change"]
            self.assertGreater(pc["actor_final_vs_init_l2"], 0.0, name)
            self.assertGreater(pc["critic_final_vs_init_l2"], 0.0, name)

    def test_removing_other_agents_changes_centralised_critic(self):
        critic = H.tiny_train("allpos_MAPPO")["critic"]
        env = _state_with_two_decoys()
        loc, h, g = env.local_obs()[None], np.zeros((1, gmu.H_DIM), np.float32), env.global_state()[None]
        full = critic(torch.as_tensor(M.critic_input(True, loc, h, g))).detach()
        g2 = g.copy()
        g2[0, E.S_DECOYS:E.S_DECOYS + E.N_AGENTS * E.N_ACTIONS] = 0.0
        for i in range(E.N_AGENTS):
            g2[0, E.S_DECOYS + i * E.N_ACTIONS + E.NULL] = 1.0       # every agent's decoy shown as "none"
        less = critic(torch.as_tensor(M.critic_input(True, loc, h, g2))).detach()
        self.assertFalse(torch.allclose(full, less))


class IPPOTests(unittest.TestCase):
    def test_ippo_critic_has_no_centralised_input(self):
        self.assertEqual(M.critic_dim(False), E.LOCAL_DIM + gmu.H_DIM)
        env = _state_with_two_decoys()
        x = M.critic_input(False, env.local_obs()[None], np.zeros((1, gmu.H_DIM), np.float32),
                           np.full((1, E.GLOBAL_DIM), np.nan, np.float32))
        self.assertFalse(np.isnan(x).any())                       # the global state cannot reach it

    def test_same_actor_boundary_as_mappo(self):
        for enc in ("allpos", "lstm", "gru", "NoHistory"):
            a, b = arms.get(f"{enc}_MAPPO"), arms.get(f"{enc}_IPPO")
            self.assertEqual((a.encoder, a.fusion), (b.encoder, b.fusion))
            self.assertNotEqual(a.centralised, b.centralised)

    def test_ippo_learns_parameters(self):
        pc = H.tiny_train("NoHistory_IPPO")["parameter_change"]
        self.assertGreater(pc["actor_final_vs_init_l2"], 0.0)
        self.assertGreater(pc["critic_final_vs_init_l2"], 0.0)


class BudgetAndDiagnostics(unittest.TestCase):
    def test_non_divisible_minibatches_preserve_every_sample(self):
        for n, count in ((10,3),(16,4),(5,5)):
            permutation=torch.randperm(n)
            batches=trainer.minibatches(permutation,count)
            self.assertEqual(len(batches),count)
            self.assertTrue(all(len(b) > 0 for b in batches))
            self.assertTrue(torch.equal(torch.cat(batches),permutation))
            self.assertEqual(torch.cat(batches).unique().numel(),n)
        for count in (0,11,2.5,True):
            with self.assertRaises(ValueError): trainer.minibatches(torch.arange(10),count)

    def test_invalid_budget_and_epochs_fail_before_training(self):
        for steps in (0,-1,1.5,True):
            with self.assertRaises(ValueError): trainer.budget(steps)
        for name in ('ppo_epochs','n_evals','n_minibatch'):
            hp=H.tiny_hp(); hp[name]=0
            with self.assertRaises(ValueError):
                trainer.train(arms.get('NoHistory_IPPO'),None,H.cfg(),[],[],0,256,16,hp=hp)

    def test_d1_budget_convention(self):
        self.assertEqual(trainer.budget(2_000_000), (488, 1_998_848))
        self.assertEqual(trainer.HP, dict(M.HP))                  # D1.0 hyperparameters, unchanged

    def test_diagnostics_logged_every_update(self):
        res = H.tiny_train("allpos_MAPPO")
        self.assertEqual(len(res["diagnostics"]), res["n_updates"])
        need = {"loss_pi", "loss_v", "entropy", "approx_kl", "clip_frac", "grad_norm_actor", "grad_norm_critic",
                "explained_variance", "action_freq", "action_freq_agent", "gate_mean", "gate_mean_agent"}
        self.assertTrue(need <= set(res["diagnostics"][0]))
        self.assertEqual(len(res["curve"]), 2)

    def test_checkpoint_rule_e1_then_p1_then_earliest(self):
        k = trainer._key
        self.assertGreater(k({"E1": 2.0, "P1": 0.1}), k({"E1": 1.0, "P1": 0.9}))
        self.assertGreater(k({"E1": 1.0, "P1": 0.5}), k({"E1": 1.0, "P1": 0.4}))
        self.assertFalse(k({"E1": 1.0, "P1": 0.5}) > k({"E1": 1.0, "P1": 0.5}))   # tie: the earlier stays


class Resume(unittest.TestCase):
    def test_changed_execution_code_rejects_old_resume(self):
        f=H.fold0(); hp=H.tiny_hp(2)
        va=H.specs(H.P.runs(f,'val'),H.R.VAL_SEED,1)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'state.pkl'
            args=(arms.get('NoHistory_IPPO'),None,H.cfg(),H.P.runs(f,'train'),va,0,256,H.R.data.W)
            with self.assertRaises(trainer.Interrupted):
                trainer.train(*args,hp=hp,resume_path=p,stop_after_update=2)
            with mock.patch.object(trainer.paths,'execution_code_identity',return_value='changed-code'):
                with self.assertRaisesRegex(RuntimeError,'another cell or configuration'):
                    trainer.train(*args,hp=hp,resume_path=p)

    def test_execution_identity_hashes_actual_source_bytes(self):
        paths=trainer.paths
        before=paths.execution_code_identity()
        real=paths.sha_lf
        with mock.patch.object(paths,'sha_lf',side_effect=lambda p: 'changed' if Path(p)==paths.PKG/'envs/env.py' else real(p)):
            self.assertNotEqual(before,paths.execution_code_identity())

    def test_interrupt_and_resume_is_bit_identical(self):
        f = H.fold0()
        va = H.specs(H.P.runs(f, "val"), H.R.VAL_SEED, 2)
        enc = H.smoke_encoder("allpos")[0]
        arm, steps, hp = arms.get("allpos_MAPPO"), 4 * 16 * 4, H.tiny_hp(2)

        def run(path, stop=None):
            return trainer.train(arm, enc, H.cfg(), H.P.runs(f, "train"), va, 5, steps, H.R.data.W, hp=hp,
                                 resume_path=path, stop_after_update=stop)
        with tempfile.TemporaryDirectory() as d:
            straight = run(Path(d) / "a.pkl")
            with self.assertRaises(trainer.Interrupted):
                run(Path(d) / "b.pkl", stop=2)
            resumed = run(Path(d) / "b.pkl")
        self.assertEqual(straight["curve"][-1]["val_E1"], resumed["curve"][-1]["val_E1"])
        self.assertEqual([c["val_E1"] for c in straight["curve"]], [c["val_E1"] for c in resumed["curve"]])
        self.assertEqual(straight["diagnostics"][-1]["loss_pi"], resumed["diagnostics"][-1]["loss_pi"])
        for a, b in zip(straight["actor"].state_dict().values(), resumed["actor"].state_dict().values()):
            self.assertTrue(torch.equal(a, b))
        for a, b in zip(straight["critic"].state_dict().values(), resumed["critic"].state_dict().values()):
            self.assertTrue(torch.equal(a, b))


if __name__ == "__main__":
    unittest.main()


class ValueCoordinates(unittest.TestCase):
    def test_rescaling_preserves_raw_values_and_clipping_reference(self):
        critic=M.Critic(M.critic_dim(False))
        opt=torch.optim.Adam(critic.parameters())
        norm=M.ValueNorm()
        x=torch.randn(7,M.critic_dim(False))
        before=critic(x).detach().numpy()
        trainer.update_value_scale(critic,opt,norm,torch.tensor([100.,200.,300.]))
        raw=norm.denormalize(critic(x).detach().numpy())
        np.testing.assert_allclose(raw,before,atol=3e-5)
        np.testing.assert_allclose(norm.normalize(before),critic(x).detach().numpy(),atol=1e-6)
        before=raw.copy()
        trainer.update_value_scale(critic,opt,norm,torch.tensor([-900.,300.,1200.]))
        np.testing.assert_allclose(norm.denormalize(critic(x).detach().numpy()),before,atol=1e-4)
