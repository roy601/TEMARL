"""Fixtures and regression tests for world_v2 / rules_v2 / ledger / the audit gate.

Run: python -m unittest test_world_v2 -v      (CPU, about 2 minutes; set V2_QUICK=1 for a 3-scenario regression)
"""
import copy, dataclasses, os, sys, unittest
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import world_v2 as W                                  # noqa: E402
import rules_v2                                       # noqa: E402
import common                                         # noqa: E402  (camlds_diagnostic, read-only)
import run_ack                                        # noqa: E402
import ledger                                         # noqa: E402
import audit_v2                                       # noqa: E402

common.C.setup()
E = common.E
SAVED_RULES = ('fixed_1', 'fixed_4', 'local_greedy', 'protocol', 'no_handoffs')


def net(v2=None, handoffs=True, messages=True, **rules):
    return W.Network(common.RuleBank(), rules=dataclasses.replace(W.WorldRules.default(), **rules),
                     handoffs=handoffs, messages=messages, v2=v2 or W.V2Rules())


def advance_until_native(e, s, limit=40):
    """Step with ordinary responses until session s has its next command inside a controlled zone."""
    for _ in range(limit):
        if not s.done and e._native_agent(s) is not None:
            return e._native_agent(s)
        e.step(np.zeros(4, np.int64))
    raise AssertionError('session never entered a controlled zone')


class ParentEquivalence(unittest.TestCase):
    def test_default_flags_reproduce_saved_pc1_audit(self):
        scenarios = ('1', '3', '6') if os.environ.get('V2_QUICK') else tuple(common.CFG['scenarios'])
        checked = 0
        for s in scenarios:
            for seed in common.CFG['seeds']:
                saved = common.load_rows(common.OUT / 'audit' / ('S' + s) / f's{seed}.json.gz')
                for rule in SAVED_RULES:
                    e = net(handoffs=rule != 'no_handoffs'); hashes = []
                    for b in common.bundles(s, seed):
                        e.reset(b)
                        while not e.done:
                            e.step(run_ack.policy(e, rule))
                        hashes.append(e.summary()['trace_sha256'])
                    self.assertEqual(hashes, [r['trace_sha256'] for r in saved[rule]], (s, seed, rule))
                    checked += 1
        self.assertEqual(checked, len(scenarios) * 3 * len(SAVED_RULES))


class LeaseLifecycle(unittest.TestCase):
    def setup_lease(self, cleanup, burn=False, source_offset=0):
        e = net(W.V2Rules(lease_cleanup=cleanup)); e.reset(common.bundles('1', 10)[0])
        s = e.ss[0]; ag = advance_until_native(e, s); key = s.spec.run_id
        src = (ag + source_offset) % 4
        e.leases[key] = dict(source=src, dest=1 if src != 1 else 2, role=1, until=e.tick + 6)
        if burn:
            s.burned = True
        return e, s, key, ag

    def test_burned_session_releases_lease_only_with_fix(self):
        for cleanup in (False, True):
            e, s, key, _ = self.setup_lease(cleanup, burn=True)
            dest = e.leases[key]['dest']
            e.step(np.zeros(4, np.int64))
            self.assertEqual(key in e.leases, not cleanup)
            e.step(np.zeros(4, np.int64))
            forced = e.trace[-1]['executed'][dest]
            self.assertEqual(forced, 0 if cleanup else W.NEED[1], 'a stale lease keeps forcing the receiver service')

    def test_lease_released_when_command_handled_elsewhere(self):
        e, s, key, ag = self.setup_lease(True, source_offset=1)
        e.step(np.zeros(4, np.int64))
        self.assertNotIn(key, e.leases)
        self.assertGreaterEqual(e.stale_released, 1)

    def test_lease_kept_while_source_still_handles_session(self):
        e, s, key, ag = self.setup_lease(True)
        e.step(np.zeros(4, np.int64))
        if not s.done and not s.burned:
            self.assertIn(key, e.leases)

    def test_cleanup_reads_no_future_position_or_command(self):
        base = common.bundles('3', 11)[0]
        outcomes = []
        for perturb in (False, True):
            specs = list(base[0])
            e = net(W.V2Rules(lease_cleanup=True)); e.reset((tuple(specs), base[1]))
            s = e.ss[0]; ag = advance_until_native(e, s); key = s.spec.run_id; t = s.t
            if perturb:
                pos = s.spec.positions.copy(); pos[t + 1:] = (pos[t + 1:] % 4) + 1
                cmds = s.spec.commands[:t + 1] + tuple((0,) for _ in s.spec.commands[t + 1:])
                s.spec = dataclasses.replace(s.spec, positions=pos, commands=cmds)
            e.leases[key] = dict(source=ag, dest=1 if ag != 1 else 2, role=1, until=e.tick + 6)
            e.step(np.zeros(4, np.int64))
            outcomes.append(sorted(e.leases))
        self.assertEqual(outcomes[0], outcomes[1])


class ModelChoices(unittest.TestCase):
    def count_stages(self, v2, rule='fixed_2', scenario='1', handoffs=False):
        e = net(v2, handoffs=handoffs); stages = set()
        for b in common.bundles(scenario, 10)[:12]:
            e.reset(b)
            policy = rules_v2.build(rule, e.scorer, None) if not rule.startswith('coord') else \
                rules_v2.build(rule, e.scorer, None, direct=v2.direct_redirect)
            while not e.done:
                e.step(policy(e))
                stages |= {ev['stage'] for ev in e.trace[-1]['streams']}
        return stages

    def test_auto_trap_flag(self):
        self.assertIn(1, self.count_stages(W.V2Rules()))                    # parent: local high_environment traps
        self.assertNotIn(1, self.count_stages(W.V2Rules(auto_trap=False)))  # v2 choice: no trap without a handoff

    def test_direct_redirect_requests_a_collector(self):
        e = net(W.V2Rules(lease_cleanup=True, auto_trap=False, direct_redirect=True)); e.reset(common.bundles('1', 10)[0])
        seen = []
        while not e.done and not seen:
            e.step(np.full(4, 4, np.int64))
            seen = list(e.requests.values())
        self.assertTrue(seen)
        for r in seen:
            self.assertEqual(r['role'], 2)
            self.assertIn((r['source'], r['dest']), W.COLLECT_EDGES)

    def test_direct_redirect_handoffs_skip_the_trap(self):
        stages = self.count_stages(W.V2Rules(lease_cleanup=True, auto_trap=False, direct_redirect=True),
                                   rule='coord:lure_file', handoffs=True)
        self.assertIn(2, stages); self.assertNotIn(1, stages)


class InformationBoundary(unittest.TestCase):
    def test_rules_ignore_hidden_and_future_state(self):
        seqs = [r['commands'] for r in common.runs('3', 'train')]
        names = audit_v2.CFG['local_controls'] + audit_v2.CFG['coordinated_rules'] + ['protocol']
        rng = np.random.default_rng(5)
        for direct in (False, True):
            v2 = W.V2Rules(lease_cleanup=True, auto_trap=not direct, direct_redirect=direct)
            for b in common.bundles('3', 12)[:4]:
                e = net(v2); e.reset(b)
                policies = {n: rules_v2.build(n, e.scorer, seqs, direct=direct) for n in names if not (direct and n == 'protocol')}
                driver = policies['coord:lure_file']
                while not e.done:
                    twin = e.clone()
                    for s in twin.ss:
                        t = s.t; u = s.spec.u.copy(); u[:] = rng.random(u.shape)
                        pos = s.spec.positions.copy(); pos[t:] = rng.integers(0, 6, len(pos) - t)
                        cmds = s.spec.commands[:t] + tuple((int(rng.integers(0, E.NT)),) for _ in s.spec.commands[t:])
                        s.spec = dataclasses.replace(s.spec, u=u, positions=pos, commands=cmds,
                                                     target=int(rng.integers(0, 6)), p1=not s.spec.p1)
                    for n, p in policies.items():
                        np.testing.assert_array_equal(p(e), p(twin), err_msg=n)
                    e.step(driver(e))

    def test_bigram_fitted_on_training_runs_only(self):
        for s in common.CFG['scenarios']:
            f = common.fold(s)
            train = {r['id'] for r in common.runs(s, 'train')}
            self.assertFalse(train & set(f['test_runs'])); self.assertFalse(train & set(f['val_runs']))


class HandCalculated(unittest.TestCase):
    def test_tiny_episode_reward_by_hand(self):
        b = common.bundles('5', 10)[0]
        specs = []
        for sp in b[0]:
            u = np.ones_like(sp.u); u[E.U_ENGAGE] = 0.0; u[E.U_MOVE] = 0.0
            specs.append(dataclasses.replace(sp, u=u))
        focal = specs[0]
        ctrl = [i for i in range(focal.horizon) if E.ZONE_AGENT.get(int(focal.positions[i])) is not None][:2]
        self.assertEqual(len(ctrl), 2)
        u = focal.u.copy(); u[E.U_BURN, ctrl[1]] = 0.0           # the second controlled command is exposed
        specs[0] = dataclasses.replace(focal, u=u)
        e = net(handoffs=False); e.reset((tuple(specs), b[1]))
        sc = e.scorer; seen = {sp.run_id: set() for sp in specs}; burned = {sp.run_id: False for sp in specs}
        while not e.done:
            e.step(np.full(4, 4, np.int64))
            t = e.trace[-1]
            expected = -0.4                                        # four agents x lure_file price 0.1
            for ev in t['streams']:
                sp = next(x for x in specs if x.run_id == ev['run']); lab = sp.commands[ev['index']]
                rho = sc.response_score(lab, 4) if ev['agent'] is not None else 0.
                eng = ev['agent'] is not None and not burned[ev['run']] and 0.0 < rho
                self.assertEqual(eng, ev['engaged'])
                if eng:
                    expected += 1 + (1 if set(lab) - seen[ev['run']] else 0); seen[ev['run']] |= set(lab)
                    if sp.u[E.U_BURN, ev['index']] < 0.2 * (1 - rho):
                        expected -= 5; burned[ev['run']] = True
                lost = (not eng) and int(sp.positions[ev['index']]) == sp.target and bool(sp.goal_cmd[ev['index']]) and sp.p1
                expected -= 5 * lost
            self.assertAlmostEqual(t['reward'], expected, places=12)
            self.assertAlmostEqual(t['cost'], 0.4, places=12)
        rho1 = sc.response_score(focal.commands[ctrl[1]], 4)
        if 0 < rho1 < 1 and sc.response_score(focal.commands[ctrl[0]], 4) < 1:
            self.assertTrue(burned[focal.run_id], 'the exposure fixture must burn the focal stream')
        row = e.summary()
        parts = ledger.decompose(row, specs, [float(x) for x in e.costs], ledger.constants(), e.scorer, e.rules)
        self.assertAlmostEqual(parts['reward'], sum(x['reward'] for x in row['trace_steps']), places=9)

    def test_K_conflict_and_unready_high_response(self):
        e = net(handoffs=False); e.reset(common.bundles('1', 10)[0])
        e.step(np.full(4, 5, np.int64))
        t = e.trace[-1]
        self.assertEqual(t['executed'], [5, 5, 0, 0])              # K = 2, rotating order starts at agent 0 at tick 0
        self.assertEqual(e.denials, 2)
        self.assertEqual(t['ready'], [False] * 4)                  # a high response is not ready on its first tick
        self.assertAlmostEqual(t['cost'], 1.0)
        e.step(np.full(4, 5, np.int64))
        t = e.trace[-1]
        self.assertEqual(t['executed'], [0, 5, 5, 0])              # order rotates to agent 1 at tick 1
        self.assertEqual(t['ready'], [False, True, False, False])  # agent 1 ran 5 twice in a row


class GateLogic(unittest.TestCase):
    def test_dominance_by_point_and_by_mixture(self):
        self.assertIsNotNone(audit_v2.dominated(dict(E1=2.5, P1=.2, depth=3.5, cost=30.), {"a": dict(E1=2., P1=.3, depth=4., cost=5.), "b": dict(E1=4., P1=.0, depth=3., cost=13.)}))  # cheaper mixture
        locals_ = {'cheap': dict(E1=2., P1=.2, depth=3., cost=5.), 'rich': dict(E1=4., P1=.4, depth=5., cost=15.)}
        self.assertEqual(audit_v2.dominated(dict(E1=1.9, P1=.1, depth=2., cost=6.), locals_), 'cheap')
        self.assertTrue(audit_v2.dominated(dict(E1=2.9, P1=.29, depth=3.9, cost=10.), locals_).startswith('mixture'))
        self.assertIsNone(audit_v2.dominated(dict(E1=3.5, P1=.35, depth=4.5, cost=10.), locals_))


if __name__ == '__main__':
    unittest.main()
