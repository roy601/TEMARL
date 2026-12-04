# -*- coding: utf-8 -*-
"""Environment: exact D1.0 equivalence with the new rules off; each declared rule tested in isolation."""
import copy
import unittest

import numpy as np

import helpers as H
from eemarl.envs import rules as RL
from eemarl.envs.env import EEMARLEnv, action_costs

E = H.E
FROZEN_INFO = ("engaged", "exposed", "zone", "labels", "rho", "phi", "wired", "followed")


def _lure_spec(u_dead=0.3):
    """A real run's spec, edited so step 0 executes in LAN with a credential-engageable command."""
    run = H.all_runs()[0]
    sp = copy.deepcopy(H.specs([run], 1)[0])
    cred = E.ACTIONS.index("decoy_credential")
    lab = next(i for i in range(E.NT) if E.PAYOFF[i, cred] > 0.5)
    sp.commands = tuple([(lab,)] * sp.horizon)
    sp.positions = np.full(sp.horizon, E.POS_ID["LAN"], np.int64)
    sp.goal_cmd = np.zeros(sp.horizon, bool)
    sp.u = sp.u.copy()
    sp.u[E.U_ENGAGE, :] = 0.0          # engage whenever rho > 0
    sp.u[E.U_BURN, :] = 1.0            # never exposed by the engagement itself
    sp.u[E.U_DEAD, :] = u_dead
    sp.u[E.U_WIRE, :] = 0.0
    return sp


def _joint(**zone_action):
    a = [E.NULL] * E.N_AGENTS
    for zone, name in zone_action.items():
        a[E.ZONE_AGENT[E.POS_ID[zone]]] = E.ACTIONS.index(name)
    return a


class Equivalence(unittest.TestCase):
    def test_equivalence_mode_reproduces_d1(self):
        """Every recorded run, 3 repeats, random joint actions biased to lures and over-capacity: rewards,
        done, info, local and global observations and episode statistics equal frozen D1.0 at every step."""
        rng = np.random.default_rng(7)
        frozen, new = E.CommandEngagementEnv(H.cfg(), 64), EEMARLEnv(H.cfg(), 64, RL.D1_EQUIVALENT)
        seen = {"lure_chains": 0, "dead_ends": 0, "exposed": 0, "objective": 0, "violations": 0}
        p = np.array([0.35, 0.1, 0.1, 0.2, 0.2, 0.05])
        for sp in H.specs(H.all_runs(), 11, repeats=3):
            frozen.reset(sp)
            new.reset(sp)
            while not frozen.done:
                np.testing.assert_array_equal(frozen.local_obs(), new.local_obs())
                np.testing.assert_array_equal(frozen.global_state(), new.global_state())
                a = rng.choice(E.N_ACTIONS, E.N_AGENTS, p=p)
                r1, d1, i1 = frozen.step(a)
                r2, d2, i2 = new.step(a)
                self.assertEqual((r1, d1), (r2, d2))
                for k in FROZEN_INFO:
                    self.assertEqual(i1[k], i2[k], k)
            self.assertTrue(new.done)
            s1, s2 = frozen.episode_stats(), new.episode_stats()
            for k, v in s1.items():
                self.assertEqual(v, s2[k], k)
            seen["lure_chains"] += s1["lure_chains"]
            seen["dead_ends"] += s1["dead_ends"]
            seen["exposed"] += s1["exposed"]
            seen["objective"] += 1.0 - s1["protected"]
            seen["violations"] += s1["capacity_violations"]
        for k, v in seen.items():                 # every branch of step() was exercised
            self.assertGreater(v, 0, k)


class DeclaredRules(unittest.TestCase):
    def test_primary_keeps_soft_k2(self):
        self.assertEqual(RL.PRIMARY.capacity, "soft")
        env = EEMARLEnv(H.cfg(), 64, RL.PRIMARY).reset(_lure_spec())
        _, _, info = env.step([1, 1, 1, 1])
        self.assertAlmostEqual(info["phi"], 2 / 4)

    def test_hard_capacity_switch(self):
        env = EEMARLEnv(H.cfg(), 64, RL.HARD_CAPACITY).reset(_lure_spec())
        _, _, info = env.step([1, 1, 1, 0])
        self.assertEqual(info["phi"], 0.0)
        self.assertFalse(info["engaged"])
        self.assertEqual(env.st["hard_collisions"], 1)

    def test_typed_lure_needs_receiver(self):
        """A credential lure with only a low-interaction partner: D1.0 wires it; EEMARL dead-ends it (and
        exposes it with probability 0.4 instead of 0.2)."""
        joint = _joint(LAN="decoy_credential", User="decoy_persona")
        d1 = EEMARLEnv(H.cfg(), 64, RL.D1_EQUIVALENT).reset(_lure_spec(u_dead=0.3))
        _, _, i1 = d1.step(joint)
        self.assertTrue(i1["engaged"] and i1["lure"])
        self.assertEqual(i1["wired"], E.POS_ID["User"])
        ee = EEMARLEnv(H.cfg(), 64, RL.PRIMARY).reset(_lure_spec(u_dead=0.3))
        _, _, i2 = ee.step(joint)
        self.assertTrue(i2["dead_end"] and i2["dead_end_exposed"] and i2["exposed"])
        self.assertEqual(i2["wired"], -1)
        ok = EEMARLEnv(H.cfg(), 64, RL.PRIMARY).reset(_lure_spec(u_dead=0.3))
        _, _, i3 = ok.step(_joint(LAN="decoy_credential", User="decoy_environment"))
        self.assertEqual(i3["wired"], E.POS_ID["User"])

    def test_chain_bonus_and_cost(self):
        env = EEMARLEnv(H.cfg(), 64, RL.PRIMARY).reset(_lure_spec())
        j0 = _joint(LAN="decoy_credential", User="decoy_network_resource")
        r0, _, i0 = env.step(j0)
        costs = action_costs(RL.PRIMARY)
        self.assertAlmostEqual(i0["r_cost"], -(0.1 + 0.5))
        self.assertAlmostEqual(r0, i0["r_engage"] + i0["r_depth"] + i0["r_expose"] + i0["r_chain"] + i0["r_cost"])
        self.assertEqual(i0["wired"], E.POS_ID["User"])
        j1 = _joint(User="decoy_credential")          # the lured command lands in User and is engaged there
        r1, _, i1 = env.step(j1)
        self.assertTrue(i1["followed"] and i1["engaged"] and i1["chain"])
        self.assertEqual(i1["r_chain"], 1.0)
        self.assertAlmostEqual(i1["r_cost"], -costs[E.ACTIONS.index("decoy_credential")])
        self.assertEqual(env.st["chain_bonus_events"], 1)

    def test_lure_redirect_knockout(self):
        env = EEMARLEnv(H.cfg(), 64, RL.Rules(lure_redirect=False)).reset(_lure_spec())
        _, _, i = env.step(_joint(LAN="decoy_credential", User="decoy_network_resource"))
        self.assertTrue(i["lure"] and i["wired"] == -1 and not i["dead_end"])

    def test_deterministic_given_spec(self):
        sp = H.specs(H.all_runs()[:3], 5)
        a = np.random.default_rng(3).integers(0, E.N_ACTIONS, (200, E.N_AGENTS))
        outs = []
        for _ in range(2):
            env, rows = EEMARLEnv(H.cfg(), 64), []
            for s in sp:
                env.reset(s)
                k = 0
                while not env.done:
                    rows.append(env.step(a[k % 200])[0])
                    k += 1
            outs.append(rows)
        self.assertEqual(outs[0], outs[1])


if __name__ == "__main__":
    unittest.main()
