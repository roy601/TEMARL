# -*- coding: utf-8 -*-
"""Adapted ASD-TGXAI: the paper's settings, PSO / DE / Q-learning updates numerically, fitness, legal
configurations and repair, the swarm's greedy and best-keeping rules, TGXAI-Net (EEMARL's Transformer and causal
mask, Eq. 15 graph layer), the protocol 1.2 predictor rule, windows built as the policy sees them, no future
access, arbitration never denies, per-episode swarms under batched evaluation, determinism, budget, a full cell."""
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np
import torch

from common import core
from adapted_asd import asd as A

E = core.E


def _env(zone=None):
    cfg, rules = core.cells.config()
    spec = core.cells.eval_specs(core.cells.folds()[0], "val", 0, 1, cfg)[0][0]
    env = core.EEMARLEnv(cfg, core.MAX_STEPS, rules).reset(spec)
    env.future_sealed = True
    if zone is not None:
        env.zone = zone
    return env, spec, cfg, rules


_PRED = {}


def _predictor(cap=128):
    if cap not in _PRED:
        ctx = core.make_context(core.cells.folds()[0], 0, env_steps=4096, repeats=1)
        _PRED[cap] = A.train_predictor(A._specs(ctx.train_runs, ctx), ctx.val_specs, 0, cap=cap)
    return _PRED[cap]


def _random_policy(seed=0):
    q = np.random.default_rng(seed).normal(size=(A.N_STATES, A.N_CONFIGS)).astype(np.float32)
    return A.Policy(q, _predictor()["state"], seed)


class PaperSettings(unittest.TestCase):
    def test_table10_and_eemarl_values(self):
        want = {"population": 50, "pso_inertia": 0.72, "pso_c1": 1.4, "pso_c2": 1.7, "de_factor": 0.60,
                "de_crossover": 0.75, "q_alpha": 0.30, "q_gamma": 0.92, "epsilon_decay": 0.97,
                "epsilon_start": 1.0, "epsilon_min": 0.05}
        for k, v in want.items():
            self.assertEqual(A.HP[k], v, k)
        T = A.T                                                             # EEMARL protocol 1.2 rule
        self.assertEqual((A.HP["predictor_lr"], A.HP["predictor_weight_decay"], A.HP["predictor_batch"],
                          A.HP["predictor_grad_clip"], A.HP["predictor_val_every"], A.HP["predictor_min_delta"],
                          A.HP["predictor_patience"], A.HP["predictor_cap"], A.HP["window"]),
                         (5e-4, 0.01, 32, 1.0, 64, 1e-4, 16, 9152, 16))
        self.assertEqual((T.LEARNING_RATE, T.BATCH_SIZE, T.MIN_DELTA), (5e-4, 32, 1e-4))

    def test_configurations(self):
        self.assertEqual(A.CONFIGS.shape, (1152, 4))
        self.assertEqual(len({tuple(c) for c in A.CONFIGS}), 1152)
        self.assertTrue((A.IS_HIGH[A.CONFIGS].sum(1) <= 2).all())
        from eemarl.envs.rules import ACTIONS
        self.assertEqual([ACTIONS[i] for i in np.flatnonzero(A.IS_HIGH)], ["high_environment", "high_persona"])
        self.assertEqual(A.N_STATES, 1800)

    def test_repair(self):
        x, ids = A.repair(np.array([[2.2, 4.6, 5.4, 1.5]]))                 # -> 2, 5, 5, 2: four high
        np.testing.assert_array_equal(x, [[2, 5, 0, 0]])                    # later extras -> ordinary (no rng)
        np.testing.assert_array_equal(A.CONFIGS[ids], x)
        rng = np.random.default_rng(0)
        v = rng.normal(2.5, 3.0, size=(5000, 4))
        x, ids = A.repair(v, rng)
        self.assertTrue((ids >= 0).all() and (A.IS_HIGH[x].sum(1) <= 2).all())
        np.testing.assert_array_equal(A.CONFIGS[ids], x)
        legal = A.CONFIGS[:50].astype(float)                                # legal points are left unchanged
        np.testing.assert_array_equal(A.repair(legal, rng)[0], A.CONFIGS[:50])


class UpdateRules(unittest.TestCase):
    def test_pso_and_de(self):
        rng = np.random.default_rng(1)
        v, p, pb, r1, r2 = (rng.normal(size=(3, 4)) for _ in range(5))
        g = rng.normal(size=4)
        np.testing.assert_allclose(A.pso_velocity(v, p, pb, g, r1, r2),
                                   0.72 * v + 1.4 * r1 * (pb - p) + 1.7 * r2 * (g - p))
        cur = rng.normal(size=(4, 4))
        abc = np.array([[1, 2, 3], [2, 3, 0], [3, 0, 1], [0, 1, 2]])
        cross = rng.random((4, 4)) < 0.75
        want = np.where(cross, cur[abc[:, 0]] + 0.6 * (cur[abc[:, 1]] - cur[abc[:, 2]]), cur)
        np.testing.assert_allclose(A.de_trial(cur, abc, cross), want)

    def test_q_update(self):
        q = np.zeros((4, 6), np.float32)
        q[2] = [0.0, 1.0, 3.0, -1.0, 0.5, 0.0]
        q[1, 4] = 0.4
        td = A.q_update(q, 1, 4, 0.7, 2, False)
        self.assertAlmostEqual(td, 0.7 + 0.92 * 3.0 - 0.4, places=6)
        self.assertAlmostEqual(float(q[1, 4]), 0.4 + 0.3 * (0.7 + 0.92 * 3.0 - 0.4), places=5)
        A.q_update(q, 0, 0, -1.0, 2, True)                                  # no bootstrap at the end
        self.assertAlmostEqual(float(q[0, 0]), 0.3 * -1.0, places=6)

    def test_fitness(self):
        q_row = np.linspace(-1, 1, A.N_CONFIGS)
        ids = np.array([0, 100, 1151])
        np.testing.assert_allclose(A.fitness(q_row, ids), q_row[ids] - 0.01 * A.N_HIGH[ids] / 2)
        self.assertEqual(A.fitness(np.zeros(A.N_CONFIGS), np.array([0]))[0], 0.0)   # all ordinary: no cost

    def test_swarm_rules(self):
        q_row = np.random.default_rng(2).normal(size=A.N_CONFIGS)
        sw = A.Swarm(np.random.default_rng(3))
        prev = None
        for _ in range(30):
            aid = sw.choose(q_row, 0.0)
            pf = A.fitness(q_row, A.CODE_TO_ID[sw.pbest @ A.RADIX])
            self.assertEqual(aid, int(A.CODE_TO_ID[sw.pbest[int(np.argmax(pf))] @ A.RADIX]))   # P* = gbest
            if prev is not None:                                            # fixed state: gbest never worsens
                self.assertGreaterEqual(float(q_row[aid]) - 0.01 * A.N_HIGH[aid] / 2, prev - 1e-12)
            prev = float(q_row[aid]) - 0.01 * A.N_HIGH[aid] / 2
            sw.diversify()                                                  # declared addition: distinct bests
            self.assertEqual(len(np.unique(sw.pbest @ A.RADIX)), 50)
        self.assertGreater(prev, np.quantile(q_row, 0.99))                  # the search finds good configurations


class Predictor(unittest.TestCase):
    def test_attention_mask_is_eemarls(self):
        from eemarl.encoders import registry as RG
        ref = RG.variants.CausalPredictor(16, True)
        m = torch.zeros(3, 16)
        m[0, 10:] = 1
        m[1, :] = 1                                                         # row 2: empty window (t = 0)
        torch.testing.assert_close(A.attention_mask(m, 4), ref._attention_mask(m))

    def test_transformer_is_eemarls_and_graph_layer(self):
        net = A.TGXAINet(np.array([[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]], np.float32))
        layer = net.temporal.enc.layers[0]
        self.assertEqual((layer.self_attn.num_heads, layer.linear1.out_features, layer.norm_first,
                          len(net.temporal.enc.layers)), (4, 128, False, 2))
        net.eval()
        z = torch.tensor([1, -1])
        h0 = net.node_features(z)
        self.assertEqual(h0[0, 1, 4].item(), 1.0)
        self.assertEqual(h0[1, :, 4].sum().item(), 0.0)                     # undefended: no zone flagged
        a = net.adjacency
        h = h0
        for lin in net.gcn:                                                 # Eq. 15, written out per node
            h = torch.stack([torch.relu(h[:, v] @ lin.weight.T + sum(a[v, u] * h[:, u] for u in range(4))
                                        @ lin.weight.T + lin.bias) for v in range(4)], 1)
        torch.testing.assert_close(net.structural_features(z), h.reshape(2, -1))
        x = torch.zeros(2, 16, E.NT)
        m = torch.zeros(2, 16)
        x[0, -1, 3], m[0, -1] = 1.0, 1.0
        out = net(x, m, z)
        self.assertEqual(out.shape, (2, E.NT))
        self.assertTrue(torch.isfinite(out).all())                          # the empty window is defined

    def test_windows_match_decision_time(self):
        env, spec, cfg, rules = _env()
        X, M, Z, Y = A.predictor_windows([spec])
        t = 0
        while not env.done:
            x, m = env.history_window(A.W)
            np.testing.assert_array_equal(X[t], x)
            np.testing.assert_array_equal(M[t], m)
            self.assertEqual(Z[t], A.zone_input(env.zone))                  # entry zone first, then recorded
            _, _, info = env.step([E.NULL] * 4)                             # no lure: no handoff
            self.assertFalse(info["followed"])
            self.assertEqual(sorted(np.flatnonzero(Y[t])), sorted(info["labels"]))
            t += 1
        self.assertTrue(t == len(X) or env.objective)                       # windows cover the whole run

    def test_adjacency_from_training_movements(self):
        s = replace(_env()[1], positions=np.array([0, 1, 2, 2, 0, 3]), commands=((1,),) * 6)
        a = A.zone_adjacency([s])
        want = np.zeros((4, 4), np.float32)
        want[0, 1] = want[1, 0] = 1                                         # DMZ-LAN; 0 and self-moves ignored
        np.testing.assert_array_equal(a, want)

    def test_protocol_rule(self):
        p = _predictor()
        ups = [u for u, _ in p["curve"]]
        self.assertEqual(ups, list(range(64, 64 * len(ups) + 1, 64)))
        self.assertEqual(p["best_val_bce"], min(v for _, v in p["curve"]))
        self.assertEqual(p["parameters"], A.parameter_count(A.TGXAINet()))
        self.assertEqual(p["stop"], "update cap reached")
        ctx = core.make_context(core.cells.folds()[0], 0, env_steps=4096, repeats=1)
        p2 = A.train_predictor(A._specs(ctx.train_runs, ctx), ctx.val_specs, 0, cap=128)
        for k in p["state"]:
            torch.testing.assert_close(p["state"][k], p2["state"][k], rtol=0, atol=0)


class PolicyAndInformation(unittest.TestCase):
    def test_policy_reads_only_the_past_and_never_denied(self):
        pol = _random_policy(3)
        env, spec, cfg, rules = _env()
        pol.begin(env)
        decisions = []
        while not env.done:
            decisions.append(pol(env))
            _, _, info = env.step(decisions[-1])
            self.assertEqual(info["denied"], 0)
            self.assertEqual(info["proposed"], info["executed"])
        t = len(decisions) // 2
        cmds = list(spec.commands)
        cmds[t:] = [(0,)] * (len(cmds) - t)
        env2 = core.EEMARLEnv(cfg, core.MAX_STEPS, rules).reset(replace(spec, commands=tuple(cmds)))
        env2.future_sealed = True
        pol.begin(env2)
        for k in range(t + 1):
            self.assertEqual(pol(env2), decisions[k])
            env2.step(decisions[k])

    def test_state_before_command_0(self):
        env, *_ = _env(zone=2)
        probs = np.zeros(E.NT)
        s = A.q_state(env, probs)
        self.assertEqual(s, A.q_state(env, probs))
        digits = []
        for r in reversed(A.STATE_RADIX):
            digits.append(s % r)
            s //= r
        phase, zone, load, comp, step, risk = reversed(digits)
        self.assertEqual((zone, load, comp, step, risk), (E.ZONE_AGENT[2] + 1, 0, 0, 0, 0))

    def test_batch_size_invariance(self):
        cfg, rules = core.cells.config()
        va, _ = core.cells.eval_specs(core.cells.folds()[0], "val", 0, 2, cfg)
        pol = _random_policy(4)
        r1, _ = core.EV.evaluate(None, va, None, cfg, core.MAX_STEPS, rules, policy=pol, batch=1)
        r2, _ = core.EV.evaluate(None, va, None, cfg, core.MAX_STEPS, rules, policy=pol, batch=len(va))
        self.assertEqual(core.paths.fingerprint(r1), core.paths.fingerprint(r2))
        r3, _ = core.EV.evaluate(None, va, None, cfg, core.MAX_STEPS, rules, policy=_random_policy(4), batch=3)
        self.assertEqual(core.paths.fingerprint(r1), core.paths.fingerprint(r3))


class Training(unittest.TestCase):
    STEPS = 4096

    def _train(self, seed=0):
        ctx = core.make_context(core.cells.folds()[0], seed, env_steps=self.STEPS, repeats=1)
        return A.train(ctx, predictor_cap=128), ctx

    def test_deterministic_budget_selection_epsilon(self):
        a, ctx = self._train()
        b, _ = self._train()
        for k in a["params"]:
            np.testing.assert_array_equal(a["params"][k], b["params"][k])
        x = a["extra"]
        self.assertEqual(x["q_final_sha256"], b["extra"]["q_final_sha256"])
        self.assertEqual(x["env_steps_taken"], ctx.env_steps)
        self.assertEqual([c["env_steps"] for c in a["curve"]], ctx.checks)
        self.assertIn(a["best_step"], ctx.checks)
        self.assertAlmostEqual(x["epsilon_final"], max(0.05, 0.97 ** a["episodes"]))
        self.assertEqual(x["denied_requests"], 0)
        self.assertGreater(x["q_final_nonzero"], 0)
        c, _ = self._train(seed=1)
        self.assertNotEqual(x["q_final_sha256"], c["extra"]["q_final_sha256"])

    def test_full_cell(self):
        f = core.cells.folds()[0]
        with tempfile.TemporaryDirectory() as d:
            rec = core.run_cell(A, f, 0, out=Path(d), env_steps=self.STEPS, repeats=2)
            self.assertTrue(core.cell_complete(A, f, 0, out=Path(d), env_steps=self.STEPS, repeats=2))
            self.assertEqual(rec["method"], "adapted_asd_tgxai")
            self.assertGreater(rec["val_trace_steps_replayed"], 0)


if __name__ == "__main__":
    unittest.main()
