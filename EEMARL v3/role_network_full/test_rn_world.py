"""World checks: the corrected rules F1-F3, the stress switches, information boundaries, and step-for-step
equivalence with aarf_v1_pilot/world.py when the corrections are switched off (WorldRules.legacy())."""
import dataclasses
import importlib
import sys
import unittest
import numpy as np
import torch
from torch import nn
from rn_common import A, H, NT, CFG, E, HERE, Source, cells, runs, bundles
from rn_world import (Bank, Network, WorldRules, LOCAL, GDIM, GDIM_V02, TRAP_EDGES, COLLECT_EDGES, TRAP, COLLECT,
                      NEED, stress_rules)
import rn_rules as RR
import rn_topology as TOPO


class DummyEncoder(nn.Module):
    def __init__(self):
        super().__init__(); self.head = nn.Linear(H, NT)
        nn.init.zeros_(self.head.weight); nn.init.zeros_(self.head.bias)
        self.reliability_scores = torch.ones(5); self.reliability_prior = .5
        for p in self.parameters():
            p.requires_grad_(False)

    def history(self, x, m):
        v = (x.sum(-1) * m).sum(-1) / (100 * m.sum(-1).clamp_min(1))
        return v[:, None].repeat(1, H)


class Scorer:
    """Label 1 is only compatible with high_persona; every other label with everything but low_network."""
    def response_score(self, lab, d):
        return ([0., 0., 0., 0., 0., .9] if 1 in lab else [0., .1, .9, .9, .9, .9])[d]


def fixture(n=12, engage=.2, burn=.999, dead=.999, move=0.):
    cfg = dataclasses.replace(cells.config()[0], beta=0.2)
    raw = Source('S3', 10, cfg).next(); specs = []
    for i, s in enumerate(raw[0]):
        u = np.ones((E.N_U, n)); u[E.U_ENGAGE] = engage; u[E.U_BURN] = burn; u[E.U_DEAD] = dead; u[E.U_MOVE] = move
        commands = tuple((1,) if t == 10 else (0,) for t in range(n))
        goal = np.zeros(n, bool); goal[10] = True
        specs.append(dataclasses.replace(s, run_id=f'fixture_{i}', commands=commands,
            positions=np.full(n, E.AGENT_ZONE[1], np.int64), entry=E.AGENT_ZONE[1], target=E.AGENT_ZONE[1],
            goal_cmd=goal, u=u, p1=True))
    return cfg, (tuple(specs), (0, 20))


def network(rules=None, handoffs=True, messages=True, **kw):
    if rules is None:
        rules = dataclasses.replace(WorldRules.default(), collection_persistent=False, quality_exposure=False, topology_active=False)
    cfg, b = fixture(**kw); e = Network(Bank(DummyEncoder()), cfg, handoffs, messages, rules=rules); e.reset(b)
    e.scorer = Scorer()
    return e, b


def trap_at_lan(e):
    """Two ticks of a ready high_environment at LAN capture stream 0 in a LAN trap (role-2 warning to Admin)."""
    for _ in range(2):
        e.step(np.array([0, 2, 0, 0], np.int64))
    assert e.ss[0].stage == 1 and e.ss[0].owner == 1, (e.ss[0].stage, e.ss[0].owner)
    return e.ss[0]


PILOT = HERE.parent / 'aarf_v1_pilot'


def _drop_pilot_paths():
    """The pilot's role_common puts its folder on sys.path; take it off again so nothing else resolves there."""
    from pathlib import Path
    sys.path[:] = [p for p in sys.path if not p or Path(p).resolve() != PILOT.resolve()]


def pilot_module(name):
    """A module of aarf_v1_pilot (read-only, never edited), imported under its own names."""
    sys.path.insert(0, str(PILOT))
    try:
        return importlib.import_module(name)
    finally:
        _drop_pilot_paths()


def tushit_world():
    for k in ('world', 'role_common', 'topology', 'audit', 'learning'):
        sys.modules.pop(k, None)
    return pilot_module('world')


def project(events):
    return [{k: v for k, v in ev.items() if k != 'rn'} for ev in events]


class Corrections(unittest.TestCase):
    def test_lure_that_does_not_engage_never_moves_the_attacker(self):
        e, _ = network(engage=.95)          # every lure misses (score .9 < .95); high_environment too
        e.ss[0].stage = 1; e.ss[0].owner = 1; e.ss[0].trap_left = 6; e._request(e.ss[0], 1, 2)
        e.last[3] = 5; e.run[3] = 3          # Admin collector already serving and ready
        for _ in range(4):
            e.step(np.array([0, 3, 0, 5], np.int64))
        self.assertEqual(e.handoffs_done, 0); self.assertEqual(e.collection_commands, 0)
        self.assertFalse(any(ev['rn']['bait_taken'] for ev in e.events))

    def test_engaged_lure_moves_on_the_next_command_to_a_ready_receiver(self):
        e, _ = network()
        s = trap_at_lan(e)
        self.assertEqual(e.requests[s.spec.run_id]['dest'], 3)
        e.step(np.array([0, 3, 0, 5], np.int64))     # lure engages; Admin cold this tick
        self.assertTrue(e.trace[-1]['streams'][0]['rn']['bait_taken'])
        self.assertEqual(s.stage, 1); self.assertEqual(s.follow['dest'], 3)
        e.step(np.array([0, 3, 0, 5], np.int64))     # Admin ready now: the attacker arrives
        self.assertEqual(s.stage, 2); self.assertEqual(s.owner, 3); self.assertEqual(e.handoffs_done, 1)
        self.assertTrue(e.trace[-1]['streams'][0]['virtual'])
        self.assertEqual(e.trace[-1]['streams'][0]['executed_node'], 'admin_collect')

    def test_bait_to_an_unready_receiver_is_a_dead_end(self):
        for dead, burned in ((.39, True), (.41, False)):
            e, _ = network(dead=dead)
            s = trap_at_lan(e)
            e.step(np.array([0, 3, 0, 0], np.int64))     # bait taken, Admin not serving
            e.step(np.array([0, 2, 0, 0], np.int64))
            ev = e.trace[-1]['streams'][0]
            self.assertTrue(ev['rn']['dead_end']); self.assertEqual(ev['rn']['dead_end_exposed'], burned)
            self.assertEqual(s.burned, burned); self.assertEqual(e.handoffs_done, 0)
            self.assertEqual(s.stage, 0 if burned else 1)   # without exposure the attacker stays in the trap

    def test_collection_serves_its_own_class(self):
        e, _ = network(rules=WorldRules.default()); s = e.ss[0]
        s.stage = 2; s.owner = 3; e.last[3] = 5; e.run[3] = 2
        class OnlyLow(Scorer):
            def response_score(inner, lab, d): return .9 if d == 1 else 0.
        e.scorer = OnlyLow()
        e.step(np.array([0, 0, 0, 5], np.int64))
        self.assertFalse(e.trace[-1]['streams'][0]['engaged'])   # own class 5 scores 0; v0.2 would take class 1
        e2, _ = network(rules=dataclasses.replace(WorldRules.default(), collection='full_image')); s2 = e2.ss[0]
        s2.stage = 2; s2.owner = 3; e2.last[3] = 5; e2.run[3] = 2; e2.scorer = OnlyLow()
        e2.step(np.array([0, 0, 0, 5], np.int64))
        self.assertTrue(e2.trace[-1]['streams'][0]['engaged'])

    def test_failed_command_inside_a_decoy_is_exposed_with_beta(self):
        for burn, exposed in ((.19, True), (.21, False)):
            e, _ = network(engage=.95, burn=burn); s = e.ss[0]
            s.stage = 1; s.owner = 1; s.trap_left = 6
            e.step(np.array([0, 0, 0, 0], np.int64))
            self.assertEqual(e.trace[-1]['streams'][0]['rn']['failed_exposed'], exposed)
            self.assertEqual(s.burned, exposed)
        e, _ = network(engage=.95, burn=.19)                      # production: a miss is never an exposure
        e.step(np.array([0, 0, 0, 0], np.int64))
        self.assertFalse(e.ss[0].burned)
        e, _ = network(rules=WorldRules.legacy(), engage=.95, burn=.0); s = e.ss[0]
        s.stage = 1; s.owner = 1; s.trap_left = 6
        e.step(np.array([0, 0, 0, 0], np.int64))
        self.assertFalse(s.burned)                                 # v0.2's free hold

    def test_exposure_penalty_applies_to_every_exposure_cause(self):
        e, _ = network(engage=.95, burn=.19); s = e.ss[0]
        s.stage = 1; s.owner = 1; s.trap_left = 6
        r, _, _ = e.step(np.array([0, 0, 0, 0], np.int64))
        self.assertAlmostEqual(r, -cells.config()[0].exposure_penalty)

    def test_no_handoffs_means_no_bait_and_no_dead_end(self):
        e, _ = network(handoffs=False)
        trap_at_lan(e)
        for _ in range(4):
            e.step(np.array([0, 3, 0, 0], np.int64))
        self.assertEqual(e.counts['follows'], 0); self.assertEqual(e.counts['dead_ends'], 0)

    def test_warning_stays_while_the_attacker_follows_the_bait(self):
        e, _ = network()
        s = trap_at_lan(e); s.trap_left = 1
        e.step(np.array([0, 3, 0, 5], np.int64))         # last trap tick, bait taken
        self.assertEqual(s.trap_left, 0); self.assertIsNotNone(s.follow)
        self.assertEqual(e.local()[3, E.O_WIRED], 1.)
        e.step(np.array([0, 3, 0, 5], np.int64))
        self.assertEqual(s.stage, 2)


class Stress(unittest.TestCase):
    def test_detection_hides_only_unengaged_production_commands(self):
        r = dataclasses.replace(WorldRules.default(), detect=.5)
        e, _ = network(rules=r, engage=.95, move=.6)
        e.step(np.zeros(A, np.int64))
        self.assertEqual(e.local()[1, E.O_SIGHTED], 0.); self.assertEqual(e.counts['unobserved'], 1)
        e, _ = network(rules=r, engage=.95, move=.4)
        e.step(np.zeros(A, np.int64)); self.assertEqual(e.local()[1, E.O_SIGHTED], 1.)
        e, _ = network(rules=r, engage=.95, move=.6); s = e.ss[0]; s.stage = 1; s.owner = 1; s.trap_left = 6
        e.step(np.zeros(A, np.int64)); self.assertEqual(e.local()[1, E.O_SIGHTED], 1.)   # decoys see everything

    def test_preparation_ticks(self):
        for prep, ready_after in ((1, 2), (2, 3)):
            e, _ = network(rules=dataclasses.replace(WorldRules.default(), prep=prep))
            for k in range(1, 4):
                e.step(np.array([0, 2, 0, 0], np.int64))
                self.assertEqual(bool(e.trace[-1]['ready'][1]), k >= ready_after)

    def test_decoy_detection_scales_beta(self):
        e, _ = network(rules=dataclasses.replace(WorldRules.default(), beta_scale=2.), engage=.95, burn=.39); s = e.ss[0]
        s.stage = 1; s.owner = 1; s.trap_left = 6
        e.step(np.zeros(A, np.int64)); self.assertTrue(s.burned)

    def test_named_stress_worlds(self):
        self.assertEqual(stress_rules('stealthy_attacker').detect, .5)
        self.assertEqual(stress_rules('slow_deployment').prep, 2)
        self.assertEqual(stress_rules('better_decoy_detection').beta_scale, 2.)
        self.assertEqual(stress_rules('default'), WorldRules.default())
        for name in CFG['stress']:
            self.assertNotEqual(stress_rules(name), WorldRules.default())


class Boundaries(unittest.TestCase):
    def test_role_edges_join_physically_linked_zones(self):
        links = TOPO.gateway_links()
        for a, b in TRAP_EDGES | COLLECT_EDGES:
            za, zb = (E.POSITIONS[E.AGENT_ZONE[x]] for x in (a, b))
            self.assertIn((za, zb), links, (a, b))
        for a, b in TRAP_EDGES:
            self.assertIn(b, TRAP)
        for a, b in COLLECT_EDGES:
            self.assertIn(b, COLLECT); self.assertIn(a, TRAP)
        self.assertEqual(NEED, {1: 2, 2: 5})

    def test_legacy_annotation_never_changes_metrics(self):
        from unittest.mock import patch

        def play():
            e, _ = network()
            while not e.done:
                e.step(RR.actions(e.local(), 'protocol', e.scorer))
            return {k: v for k, v in e.summary().items() if k not in ('trace_sha256', 'trace_steps')}
        base = play()
        with patch.object(TOPO, 'route', lambda a, b: (a, b)), patch.object(TOPO, 'host', lambda r, z: 'h'), \
                patch.object(TOPO, 'decoy', lambda a, s=1: 'd'):
            other = play()
        self.assertEqual(base, other)
        self.assertGreater(base['collection_commands'] + base['handoffs'] + base['E1'], 0)

    def test_follow_state_is_critic_only(self):
        e, _ = network()
        trap_at_lan(e); e.step(np.array([0, 3, 0, 5], np.int64))
        x = e.local().copy(); g = e.global_state(x)
        f = e.ss[0].follow; e.ss[0].follow = None
        np.testing.assert_array_equal(x, e.local())
        self.assertFalse(np.array_equal(g, e.global_state(e.local())))
        e.ss[0].follow = f
        self.assertEqual(g.shape, (GDIM,)); self.assertEqual(GDIM - GDIM_V02, 2 * (A + 4))

    def test_future_commands_and_draws_never_enter_inputs(self):
        e, _ = network(); before = e.local().copy(); g = e.global_state(before).copy()
        s = e.ss[0]; commands = list(s.spec.commands); commands[-1] = (2,)
        s.spec = dataclasses.replace(s.spec, commands=tuple(commands), u=1 - s.spec.u)
        np.testing.assert_array_equal(before, e.local()); np.testing.assert_array_equal(g, e.global_state(e.local()))

    def test_other_zone_logs_never_enter_actor(self):
        e, _ = network(); before = e.local()[0].copy()
        e.logs[1]['private'] = [(0,), (1,)]; e.labels[1, 1] = 1
        np.testing.assert_array_equal(before, e.local()[0])

    def test_no_free_metric_for_warnings_or_preparation(self):
        e, _ = network(engage=.999)
        reward, _, _ = e.step(np.array([0, 2, 0, 5], np.int64))
        self.assertEqual(sum(s.engaged for s in e.ss), 0); self.assertLess(reward, 0)

    def test_snapshot_preserves_draws_and_does_not_mutate_parent(self):
        e, _ = network(); trap_at_lan(e); e.step(np.array([0, 3, 0, 5], np.int64))
        shadow = e.clone(); before = e.local().copy(); follow = dict(e.ss[0].follow)
        shadow.step(np.array([0, 3, 0, 5], np.int64))
        self.assertEqual(shadow.ss[0].stage, 2)
        self.assertEqual(e.ss[0].follow, follow); self.assertEqual(e.ss[0].stage, 1)
        np.testing.assert_array_equal(before, e.local())

    def test_capacity_and_invalid_actions(self):
        e, _ = network(); e.step(np.full(A, 5, np.int64))
        self.assertEqual(sum(a in (2, 5) for a in e.last), CFG['k']); self.assertEqual(e.denials, A - CFG['k'])
        for a in (np.full(A, 6), np.full(A, -1), np.full(A, 2.5)):
            with self.assertRaises(ValueError):
                e.step(a)

    def test_collection_requires_two_distinct_agents(self):
        for source, receiver in ((3, 0), (0, 5)):
            e, _ = network()
            while not e.done:
                a = np.zeros(A, np.int64); a[1] = source; a[3] = receiver; e.step(a)
            self.assertEqual(e.collection_commands, 0)

    def test_training_split_disjointness_and_test_closed(self):
        for f in CFG['folds']:
            train = {r['id'] for r in runs(f, 'train')}; val = {r['id'] for r in runs(f, 'val')}
            self.assertFalse(train & val)
            self.assertFalse((train | val) & set(cells.fold_by_id(f)['test_runs']))
            source = Source(f, 10)
            for _ in range(10):
                self.assertTrue({s.run_id for s in source.next()[0]} <= train)
            with self.assertRaises(ValueError):
                runs(f, 'test')
            with self.assertRaises(RuntimeError):
                bundles(f, 10, 1, split='test', opened=True)


class LegacyEquivalence(unittest.TestCase):
    """With F1-F3 off the fork is the pilot's world: same rewards, inputs, traces and summaries, step by step."""
    @classmethod
    def setUpClass(cls):
        cls.W = tushit_world()
        import role_common as TRC
        cls.TRC = TRC
        for k in ('k', 'trap_ticks', 'request_ttl', 'goal_loss_penalty'):
            assert TRC.CFG[k] == CFG[k], k

    def compare(self, bundle, policy, rng):
        enc = DummyEncoder()
        old = self.W.Network(self.W.Bank(enc)); new = Network(Bank(enc), rules=WorldRules.legacy())
        old.reset(bundle); new.reset(bundle); steps = 0
        while not old.done:
            np.testing.assert_array_equal(old.local(), new.local())
            np.testing.assert_array_equal(old.global_state(old.local()), new.global_state(new.local())[:GDIM_V02])
            a = policy(new, rng)
            r0, d0, i0 = old.step(a.copy()); r1, d1, i1 = new.step(a.copy())
            self.assertEqual((r0, d0, i0['executed'], i0['transfers']), (r1, d1, i1['executed'], i1['transfers']))
            self.assertEqual(i0['streams'], project(i1['streams'])); steps += 1
        self.assertTrue(new.done)
        s0, s1 = old.summary(), new.summary()
        skip = ('trace_sha256', 'trace_steps', 'world')
        self.assertEqual({k: v for k, v in s0.items() if k not in skip}, {k: v for k, v in s1.items() if k not in skip})
        t1 = [dict({k: v for k, v in t.items() if k != 'follow_after'}, streams=project(t['streams']))
              for t in s1['trace_steps']]
        self.assertEqual(s0['trace_steps'], t1)
        return s1['handoffs'], s1['collection_commands'], steps

    def test_random_and_protocol_policies_on_training_draws(self):
        def biased(e, rng): return rng.choice(6, A, p=[.2, .1, .25, .15, .1, .2]).astype(np.int64)
        def protocol(e, rng): return RR.actions(e.local(), 'protocol', e.scorer)
        handoffs = collection = steps = 0
        for f in CFG['folds']:
            source = Source(f, 77); rng = np.random.default_rng(5)
            for _ in range(12):
                b = source.next()
                for policy in (biased, protocol):
                    h, c, n = self.compare(b, policy, rng); handoffs += h; collection += c; steps += n
        self.assertGreater(handoffs, 0); self.assertGreater(collection, 0); self.assertGreater(steps, 1000)

    def test_protocol_rule_matches_pilot_audit_rule(self):
        audit = pilot_module('audit')
        rng = np.random.default_rng(3); sc = Network(Bank(DummyEncoder())).scorer
        for _ in range(400):
            x = np.zeros((A, LOCAL + H + 1), np.float32)
            x[:, E.O_SIGHTED] = rng.random(A) < .5; x[:, E.O_MYCOMP] = rng.random(A) < .3
            x[:, E.O_LOAD] = rng.random(A) < .2; x[:, E.O_WIRED] = rng.choice([0, .5, 1.], A)
            x[:, E.O_TECH:E.O_TECH + NT] = rng.random((A, NT)) < .03
            for kind in ('protocol', 'local_greedy', 'fixed_3', 'idle_fixed_1', 'idle_local_greedy', 'ordinary'):
                np.testing.assert_array_equal(audit.actions(x, kind, sc), RR.actions(x, kind, sc))


if __name__ == '__main__':
    unittest.main()
