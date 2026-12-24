"""Unit tests for the mission learning code (python ml_run.py check)."""
import unittest

import numpy as np
import torch

import ml_core as K

MS = K.MS


def bundle(fold='CL1', split='train'):
    runs = K.corpus()[0]
    ids = K.fold_runs(fold, split)[:3]
    return [runs[r] for r in ids], 7


class Features(unittest.TestCase):
    def test_dimensions(self):
        runs, seed = bundle()
        env = MS.Mission(runs, seed)
        f = np.stack([K.local_features(o, env.tick) for o in env.observe()])
        self.assertEqual(f.shape, (K.A, K.LOCAL_DIM))
        self.assertEqual(K.critic_inputs(env, f, True).shape, (K.A, K.CENTRAL_DIM))
        self.assertEqual(K.critic_inputs(env, f, False).shape, (K.A, K.LOCAL_CRITIC_DIM))

    def test_actor_features_ignore_hidden_state(self):
        runs, seed = bundle()
        env = MS.Mission(runs, seed)
        for _ in range(12):
            env.step(MS.policy(env, env.observe(), 'coordinated_messages'))
        a = np.stack([K.local_features(o, env.tick) for o in env.observe()])
        env.targets = [(None, None)] * len(env.targets)            # hidden: must not matter to actors
        for s in env.streams:
            s['hardened'] = not s['hardened']
        b = np.stack([K.local_features(o, env.tick) for o in env.observe()])
        self.assertTrue(np.array_equal(a, b))

    def test_local_critic_has_no_privileged_state(self):
        runs, seed = bundle()
        env = MS.Mission(runs, seed)
        f = np.stack([K.local_features(o, env.tick) for o in env.observe()])
        loc = K.critic_inputs(env, f, False)
        self.assertTrue(np.array_equal(loc[:, :K.LOCAL_DIM], f))


class Environment(unittest.TestCase):
    def test_clone_is_exact(self):
        runs, seed = bundle()
        env = MS.Mission(runs, seed)
        for _ in range(9):
            env.step(MS.policy(env, env.observe(), 'centralized_rule'))
        c = K.clone(env)
        for _ in range(25):
            if env.done:
                break
            acts = MS.policy(env, env.observe(), 'coordinated_messages')
            self.assertEqual(K.step_env(env, acts), K.step_env(c, acts))
            self.assertEqual(env.observe(), c.observe())
        self.assertEqual(env.cost, c.cost)

    def test_counterfactual_reward_of_an_idle_cost(self):
        runs, seed = bundle()
        env = MS.Mission(runs, seed)
        a, b = K.clone(env), K.clone(env)
        ra, _ = K.step_env(a, [MS.Action(0)] * 4)
        rb, _ = K.step_env(b, [MS.Action(0)] * 3 + [MS.Action(1)])   # intranet is idle at tick 0
        self.assertAlmostEqual(ra - rb, 0.1)

    def test_icdf_common_draws(self):
        logits = torch.randn(5, 4, 6)
        u = torch.rand(5, 4)
        self.assertTrue(torch.equal(K.icdf(logits, u), K.icdf(logits.clone(), u.clone())))
        self.assertTrue(((K.icdf(logits, u) >= 0) & (K.icdf(logits, u) < 6)).all())
        g = torch.Generator().manual_seed(0)
        lg = torch.log(torch.tensor([0.7, 0.2, 0.1]))
        draws = K.icdf(lg.expand(20000, 3), torch.rand(20000, generator=g))
        self.assertAlmostEqual(float((draws == 0).float().mean()), 0.7, delta=0.02)

    def test_silent_actions_send_nothing(self):
        acts = K.to_actions(np.array([1, 2, 3, 0]), None)
        self.assertTrue(all(a.send == () for a in acts))
        acts = K.to_actions(np.array([1, 2, 3, 0]), np.array([0, 1, 2, 3]))
        self.assertEqual([a.send for a in acts], [(), (2,), (0,), (2,)])


class Data(unittest.TestCase):
    def test_splits_are_disjoint_and_val_matches_audit(self):
        for fold in K.FOLDS:
            tr, va, te = (set(K.fold_runs(fold, s)) for s in ('train', 'val', 'test'))
            self.assertFalse(tr & va or tr & te or va & te)
            vb = K.eval_bundles(fold, 'val')                 # asserts equality with the rule audit plan
            tb = K.eval_bundles(fold, 'test')
            self.assertEqual(len(vb), 36)
            self.assertEqual(len(tb), 36)
            self.assertTrue(all(r['id'] in te for runs, _ in tb for r in runs))


class Training(unittest.TestCase):
    HP = dict(updates=2, ticks=12, envs=2, eval_every=1, bc_episodes=6, bc_epochs=2, value_warmup=1)

    def run_tiny(self, arm, **kw):
        torch.set_num_threads(1)
        res, best, final = K.Trainer(arm, 'CL2', 11, hp=dict(self.HP, **kw), log=lambda m: None).train()
        return res

    def test_deterministic(self):
        a, b = self.run_tiny('MAPPO_CF_comm'), self.run_tiny('MAPPO_CF_comm')
        self.assertEqual([c['P1'] for c in a['curve']], [c['P1'] for c in b['curve']])
        self.assertEqual(a['train_episodes'], b['train_episodes'])

    def test_selection_excludes_the_clone(self):
        r = self.run_tiny('IPPO_comm')
        self.assertGreaterEqual(r['best_update'], 1)
        self.assertEqual(r['curve'][0]['update'], 0)
        self.assertEqual(r['final']['update'], 2)

    def test_cf_branches_and_horizon(self):
        tr = K.Trainer('MAPPO_CF_comm', 'CL2', 11, hp=dict(self.HP, cf_horizon=3), log=lambda m: None)
        tr.behaviour_clone()
        b = tr.rollout()
        self.assertTrue(b['branches'])
        self.assertTrue(all(1 <= n <= 3 for _, _, _, n, _, _ in b['branches']))
        for t0, e, i, n, _, _ in b['branches']:
            self.assertFalse(b['ACT'][t0, e, i] == 0 and b['MSG'][t0, e, i] == 0)   # null + silent: no branch
            self.assertLessEqual(t0 + n, b['R'].shape[0])
        (adv, adv_m), ret, info = tr.advantages(b)
        self.assertTrue(np.array_equal(adv, adv_m))               # horizon > 1: one credit for both heads
        null = (b['ACT'] == 0) & (b['MSG'] == 0)
        self.assertTrue(np.all(adv[null] == 0))

    def test_bc_copies_teacher(self):
        tr = K.Trainer('IPPO_comm', 'CL3', 12, hp=dict(self.HP, bc_episodes=30, bc_epochs=20), log=lambda m: None)
        info = tr.behaviour_clone()
        self.assertGreater(info['bc_response_accuracy'], 0.97)
        self.assertGreater(info['bc_message_accuracy'], 0.97)


if __name__ == '__main__':
    unittest.main()
