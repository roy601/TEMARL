"""Mechanism, learner and pipeline tests for camlds_coordination_v3 (run before any audit or pilot).

    python -m unittest test_v3 -v         (CPU; V3_QUICK=1 shortens the two saved-hash regressions)
Each mechanism is tested independently of whether it improves any result.
"""
import copy, dataclasses, json, os, sys, tempfile, unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import world_v3 as W                                  # noqa: E402
import services as SV                                 # noqa: E402
import rules_v3                                       # noqa: E402
import instrument                                     # noqa: E402
import audit_v3                                       # noqa: E402
import learners_v3 as L                               # noqa: E402
import common                                         # noqa: E402  camlds_diagnostic (read-only)
import run_ack                                        # noqa: E402
import rules_v2                                       # noqa: E402
import world_v2 as V2                                 # noqa: E402
from rn_common import NT                              # noqa: E402

common.C.setup()
E = common.E
QUICK = bool(os.environ.get('V3_QUICK'))
SPEC = audit_v3.SPEC
DIRECT, CHAIN = SPEC['worlds']['C2_direct']['v3'], SPEC['worlds']['C1_chain']['v3']
COMPAT_DIRECT = dict(lease_cleanup=True, auto_trap=False, direct_redirect=True)
U6 = SV.BASE_ACTIONS                                   # user profile action


def world(v3=None, handoffs=True, messages=True, **rules):
    return W.Network(common.RuleBank(), rules=dataclasses.replace(V2.WorldRules.default(), **rules),
                     handoffs=handoffs, messages=messages, v3=W.V3Rules(**(v3 or {})))


def joint(**kw):
    a = np.zeros(4, np.int64)
    for k, v in kw.items():
        a[int(k[1:])] = v
    return a


def advance_until_native(e, s, action=None, limit=80):
    for _ in range(limit):
        if not s.done and e._native_agent(s) is not None:
            return e._native_agent(s)
        e.step(np.zeros(4, np.int64) if action is None else action)
    raise AssertionError('session never entered a controlled zone')


def run_rule(e, bundle, policy):
    e.reset(bundle)
    while not e.done:
        e.step(policy(e))
    return e.summary()


# ---------------------------------------------------------------------------------------------------------------
class Compatibility(unittest.TestCase):
    def test_all_flags_off_reproduce_saved_parent_audit(self):
        scenarios = ('1', '3', '6') if QUICK else tuple(common.CFG['scenarios'])
        n = 0
        for s in scenarios:
            for seed in common.CFG['seeds']:
                saved = common.load_rows(common.OUT / 'audit' / ('S' + s) / f's{seed}.json.gz')
                for rule in ('fixed_1', 'fixed_4', 'local_greedy', 'protocol', 'no_handoffs'):
                    e = world(handoffs=rule != 'no_handoffs')
                    hashes = [run_rule(e, b, lambda x: run_ack.policy(x, rule))['trace_sha256'] for b in common.bundles(s, seed)]
                    self.assertEqual(hashes, [r['trace_sha256'] for r in saved[rule]], (s, seed, rule)); n += 1
        self.assertEqual(n, len(scenarios) * 3 * 5)

    def test_v2_flags_reproduce_v2_audit_digests(self):
        digests = json.loads((HERE.parent / 'camlds_coordination_v2' / 'results' / 'stage3' / 'digest.json').read_text())['digests']
        v2cfg = json.loads((HERE.parent / 'camlds_coordination_v2' / 'config.json').read_text())
        conds = ['W3_direct_redirect|coord:lure_file|h=1|m=1'] if QUICK else [
            'W1_lease_fix|coord:lure_file|h=1|m=1', 'W3_direct_redirect|coord:greedy|h=1|m=1',
            'W2_lease_fix_no_auto_trap|local_greedy|h=1|m=1', 'W3_direct_redirect|coord:lure_file|h=0|m=1']
        import hashlib
        for cond in conds:
            w, name, h, m = cond.split('|')
            flags = v2cfg['worlds'][w]['v2']
            for build in (rules_v2.build, rules_v3.build):
                digest = hashlib.sha256()
                for s in common.CFG['scenarios']:
                    seqs = [r['commands'] for r in common.runs(s, 'train')]
                    for seed in common.CFG['seeds']:
                        e = world(dict(flags), handoffs=h == 'h=1', messages=m == 'm=1')
                        pol = build(name, e.scorer, seqs, direct=flags.get('direct_redirect', False))
                        digest.update(''.join(run_rule(e, b, pol)['trace_sha256'] for b in common.bundles(s, seed)).encode())
                self.assertEqual(digest.hexdigest(), digests[cond], (cond, build.__module__))

    def test_profiles_off_learners_match_parent_initialization(self):
        import learning as parent                     # camlds_diagnostic/learning.py
        for old, new in (('MAPPO_CF', 'MAPPO_CF'), ('MAPPO_CF', 'MAPPO'), ('independent_IPPO', 'IPPO')):
            p = parent.Learners(old, 11, 'cpu', None, history=False)
            q = L.Learners(new, 11, 'cpu', None, False, profiles=False)
            for kind in ('actors', 'critics'):
                a, b = getattr(p, kind).state_dict(), getattr(q, kind).state_dict()
                self.assertEqual(list(a), list(b))
                for k in a:
                    torch.testing.assert_close(a[k], b[k], rtol=0, atol=0)


# ---------------------------------------------------------------------------------------------------------------
class ServiceHandler(unittest.TestCase):
    def test_request_classes_from_request_text(self):
        cases = {'nmap__O__sT___top_ports_100_video_attackbed_com': 'network', 'cat__etc_shadow': 'credential',
                 'cat__media_share_healthcheck_cron_sh_': 'file', 'id': 'system', 'sudo_wget__O_rustdesk_deb': 'network',
                 'sudo__i': 'system', 'command__v_lsusb': 'system', 'click': 'desktop', 'key': 'desktop',
                 'StarryEcho42BlazeTrix': 'desktop', 'rambo_': 'unknown', '192_42_1_174': 'network',
                 'ssh__i__home_webdev__ssh_id_rsa__o__StrictHostKeyChecking_no__root_localhost': 'credential',
                 'hydra__C_user_pass_combo_txt__s_10022': 'credential', 'process_dump': 'credential',
                 '__linpeas_sh__s__q__N_2___dev_null': 'system', '': 'unknown', 'upload__var_www_html_logrotten': 'file'}
        for cmd, klass in cases.items():
            self.assertEqual(SV.request_class(cmd), klass, cmd)
        table = SV.request_table()
        self.assertEqual(len(table), 34); self.assertEqual(sum(map(len, table.values())), 904)
        self.assertTrue(all(c in SV.CLASSES for v in table.values() for c in v))
        self.assertEqual(SV.identity(), SV.identity())

    def test_profile_boundaries(self):
        for cat, profiles in SV.CATALOGUES.items():
            for p, modules in profiles.items():
                self.assertLessEqual(len(modules), 4)                    # bounded: never all five modules
                for c in SV.CLASSES:
                    expected = SV.MODULE_RESPONSE[c] if c in modules else SV.MODULE_RESPONSE[modules[0]]
                    self.assertEqual(SV.handle(cat, p, c), expected, (cat, p, c))
                    self.assertEqual(SV.supports(cat, p, c), c in modules)
        self.assertIsNone(SV.profile_of(5)); self.assertEqual(SV.profile_of(6), 'user'); self.assertEqual(SV.profile_of(8), 'admin')
        with self.assertRaises(ValueError):
            SV.catalogue('everything')

    def ready_profile_command(self, e, s, profile_action):
        """Step until the command of s is about to arrive at a controlled agent running a ready profile."""
        for _ in range(120):
            ag = e._native_agent(s) if not s.done else None
            if ag is not None and e.last[ag] == profile_action and e.run[ag] >= 1:
                return ag
            a = np.zeros(4, np.int64)
            if ag is not None:
                a[ag] = profile_action
            e.step(a)
        raise AssertionError('no fixture found')

    def test_handler_reads_request_text_not_labels_and_never_takes_a_max(self):
        e0 = world(DIRECT, handoffs=False); sc = e0.scorer; eff = e0.cfg.efficacy
        found = None
        for b in common.bundles('1', 10)[:30]:
            for j in range(2):
                for action in (U6, U6 + 1, U6 + 2):
                    e = world(DIRECT, handoffs=False); e.reset(b); s = e.ss[j]
                    try:
                        self.ready_profile_command(e, s, action)
                    except AssertionError:
                        continue
                    t = s.t; lab = s.spec.commands[t]; klass = e.request_class(s, t)
                    module = SV.handle('primary', SV.profile_of(action), klass)
                    scores = [sc.response_score(lab, k) for k in range(1, 6)]
                    if max(scores) > sc.response_score(lab, module) + 1e-9 and not s.burned:
                        found = (b, j, action, t, module, scores); break
                if found: break
            if found: break
        self.assertIsNotNone(found, 'need a command whose supported module is not its best response')
        b, j, action, t, module, scores = found
        hi = eff * max(scores); lo = eff * sc.response_score(b[0][j].commands[t], module)
        cases = [((lo + hi) / 2, False)] + ([(lo / 2, True)] if lo > 0 else [])
        for u_engage, expect in cases:
            specs = list(b[0]); u = specs[j].u.copy(); u[E.U_ENGAGE, t] = u_engage; u[E.U_BURN, t] = 1.0
            specs[j] = dataclasses.replace(specs[j], u=u)
            e = world(DIRECT, handoffs=False); e.reset((tuple(specs), b[1])); s = e.ss[j]
            self.ready_profile_command(e, s, action); a = np.zeros(4, np.int64); a[e._native_agent(s)] = action
            e.step(a)
            ev = next(x for x in e.trace[-1]['streams'] if x['run'] == s.spec.run_id)
            self.assertEqual(ev['rn']['module'], module)
            self.assertEqual(ev['engaged'], expect, 'the collector must use the supported module, never the best response')
        # labels do not change the routed module; the request text does
        specs = list(b[0]); cmds = list(specs[j].commands); cmds[t] = tuple(sorted({0, 1, 2}))
        specs[j] = dataclasses.replace(specs[j], commands=tuple(cmds))
        e = world(DIRECT, handoffs=False); e.reset((tuple(specs), b[1])); s = e.ss[j]
        self.ready_profile_command(e, s, action); a = np.zeros(4, np.int64); a[e._native_agent(s)] = action
        e.step(a)
        self.assertEqual(next(x for x in e.trace[-1]['streams'] if x['run'] == s.spec.run_id)['rn']['module'], module)
        other = next(c for c in SV.CLASSES if SV.handle('primary', SV.profile_of(action), c) != module)
        e = world(DIRECT, handoffs=False); e.reset(b); s = e.ss[j]
        e.requests_of = dict(e.requests_of); rc = list(e.requests_of[s.spec.run_id]); rc[t] = other
        e.requests_of[s.spec.run_id] = tuple(rc)
        self.ready_profile_command(e, s, action); a = np.zeros(4, np.int64); a[e._native_agent(s)] = action
        e.step(a)
        self.assertEqual(next(x for x in e.trace[-1]['streams'] if x['run'] == s.spec.run_id)['rn']['module'],
                         SV.handle('primary', SV.profile_of(action), other))


# ---------------------------------------------------------------------------------------------------------------
class ProfileMechanics(unittest.TestCase):
    def test_preparation_switching_price_and_K(self):
        e = world(DIRECT, handoffs=False); e.reset(common.bundles('1', 10)[0])
        e.step(joint(a0=U6)); t = e.trace[-1]
        self.assertEqual(t['executed'], [U6, 0, 0, 0]); self.assertEqual(t['ready'], [False] * 4); self.assertAlmostEqual(t['cost'], .5)
        e.step(joint(a0=U6)); self.assertTrue(e.trace[-1]['ready'][0])
        e.step(joint(a0=U6 + 1)); t = e.trace[-1]
        self.assertFalse(t['ready'][0], 'switching profile restarts preparation'); self.assertAlmostEqual(t['cost'], .5)
        e.step(np.array([U6, U6 + 1, U6 + 2, 5])); t = e.trace[-1]      # tick 3: order 3,0,1,2
        self.assertEqual(sum(W.Network.high(x) for x in t['executed']), 2, 'K = 2 high-host slots')
        self.assertEqual(t['executed'], [U6, 0, 0, 5]); self.assertEqual(e.denials, 2)
        self.assertAlmostEqual(t['cost'], 1.0)
        with self.assertRaises(ValueError):
            world(handoffs=False).validate(np.array([U6, 0, 0, 0]))   # profiles unavailable in compatibility mode

    def test_unready_profile_answers_as_low_network(self):
        e = world(DIRECT, handoffs=False)
        for b in common.bundles('1', 10):
            e.reset(b); s = e.ss[0]; ag = advance_until_native(e, s)
            e.step(joint(**{f'a{ag}': U6}))
            ev = next(x for x in e.trace[-1]['streams'] if x['run'] == s.spec.run_id)
            if ev['agent'] == ag:
                self.assertFalse(ev['rn']['ready']); self.assertEqual(ev['rn']['module'], 1); return
        self.fail('no fixture')

    def resident(self, v3=DIRECT, owner=1, action=U6):
        e = world(v3); e.reset(common.bundles('1', 10)[0]); s = e.ss[0]
        u = s.spec.u.copy(); u[E.U_BURN] = 1.; u[E.U_DEAD] = 1.
        s.spec = dataclasses.replace(s.spec, u=u)                       # no exposure: the fixture isolates pricing
        for _ in range(2):
            e.step(joint(**{f'a{owner}': action}))
        s.stage, s.owner, s.trap_left = 2, owner, W.CFG['trap_ticks']
        return e, s

    def test_hosting_price_with_profiles_and_persistence_across_switch(self):
        e, s = self.resident()
        e.step(joint(a1=U6)); self.assertAlmostEqual(e.trace[-1]['cost'], .5)             # profile: no extra floor
        e.step(joint(a1=4)); self.assertAlmostEqual(e.trace[-1]['cost'], .5)              # 0.1 + 0.4 hosting floor
        if not (s.burned or s.done):
            self.assertEqual(s.stage, 2, 'an admitted session persists while the collector changes service')
        e, s = self.resident()
        e.step(joint(a1=U6 + 2)); t = e.trace[-1]
        ev = next(x for x in t['streams'] if x['run'] == s.spec.run_id)
        self.assertEqual(ev['agent'], 1); self.assertEqual(ev['stage'], 2)
        self.assertFalse(ev['rn']['ready']); self.assertEqual(ev['rn']['module'], 1)      # switching: low_network
        self.assertAlmostEqual(t['cost'], .5)

    def test_reservation_keeps_the_acknowledged_profile(self):
        e = world(DIRECT); e.reset(common.bundles('1', 10)[0]); s = e.ss[0]
        key = s.spec.run_id
        e.leases[key] = dict(source=0, dest=1, role=2, until=e.tick + 6); e.lease_service[key] = U6 + 2
        e.step(joint(a1=U6)); t = e.trace[-1]
        self.assertEqual(t['proposed'][1], U6)
        self.assertEqual(t['executed'][1], U6 + 2, 'a reserved receiver cannot switch profile')

    def test_roles_served(self):
        e = world(DIRECT)
        self.assertTrue(e.serves(U6, 2)); self.assertTrue(e.serves(5, 2)); self.assertFalse(e.serves(U6, 1))
        self.assertTrue(e.serves(2, 1)); self.assertFalse(world().serves(U6, 2))


# ---------------------------------------------------------------------------------------------------------------
class RequestLifecycle(unittest.TestCase):
    def stale_request(self, fresh, receiver_ready=True):
        flags = dict(COMPAT_DIRECT, ack_fresh=fresh, profiles='primary')
        e = world(flags)
        for b in common.bundles('1', 10):
            e.reset(b); s = e.ss[0]
            try:
                ag = advance_until_native(e, s)
            except AssertionError:
                continue
            sources = [x for x in (0, 1, 2) if x != ag]
            src = sources[0]; dst = e.destination(s.spec.run_id, src, 2)
            if dst == ag or dst is None:
                continue
            if receiver_ready:
                for _ in range(2):
                    e.step(joint(**{f'a{dst}': U6}))
                if s.done or s.burned or e._native_agent(s) == src:
                    continue
            e.requests[s.spec.run_id] = dict(source=src, dest=dst, role=2, until=e.tick + 3)
            return e, s, src, dst
        self.fail('no fixture')

    def test_moved_away_request_is_cancelled_and_never_acknowledged(self):
        for fresh in (False, True):
            e, s, src, dst = self.stale_request(fresh)
            key = s.spec.run_id
            e.step(joint(**{f'a{dst}': U6}))
            ev = next(x for x in e.trace[-1]['streams'] if x['run'] == key)
            self.assertNotEqual(ev['agent'], src)
            if fresh:
                self.assertEqual([c['reason'] for c in e.trace[-1]['cancellations'] if c['run'] == key], ['moved_away'])
                self.assertNotIn(key, e.leases, 'a cancelled request must never be acknowledged')
            else:
                self.assertIn(key, e.leases, 'without the correction the stale request is acknowledged (stale at birth)')

    def test_cancellation_reads_no_future(self):
        out = []
        for perturb in (False, True):
            e, s, src, dst = self.stale_request(True)
            if perturb:
                t = s.t; pos = s.spec.positions.copy(); pos[t + 1:] = (pos[t + 1:] % 4) + 1
                s.spec = dataclasses.replace(s.spec, positions=pos,
                                             commands=s.spec.commands[:t + 1] + tuple((0,) for _ in s.spec.commands[t + 1:]))
            e.step(joint(**{f'a{dst}': U6}))
            out.append((sorted(e.requests), sorted(e.leases), [c['reason'] for c in e.trace[-1]['cancellations']]))
        self.assertEqual(out[0], out[1])

    def test_burned_and_done_sessions_cancel(self):
        e, s, src, dst = self.stale_request(True)
        s.burned = True
        self.assertIn(s.spec.run_id, e.requests)
        e.step(np.zeros(4, np.int64))
        self.assertNotIn(s.spec.run_id, e.requests)
        self.assertNotIn(s.spec.run_id, e.leases)

    def test_invariants_over_rule_episodes(self):
        """ACK/cancellation/transfer/exposure/protection invariants on real episodes of every coordinated rule."""
        stale_v2 = 0; seen = Counter()
        worlds = [('C1_chain', CHAIN), ('C2_direct', DIRECT)]
        names = SPEC['coordinated_rules'] + ['protocol']
        for wname, flags in worlds + [('v2_W3', dict(COMPAT_DIRECT, profiles='primary'))]:
            for scen in (('1',) if QUICK else ('1', '3', '6')):
                seqs = [r['commands'] for r in common.runs(scen, 'train')]
                for name in names:
                    if name == 'protocol' and flags.get('direct_redirect'):
                        continue
                    e = world(flags)
                    pol = rules_v3.build(name, e.scorer, seqs, direct=bool(flags.get('direct_redirect')))
                    for b in common.bundles(scen, 10)[:(6 if QUICK else 24)]:
                        row, F = instrument.episode(e, b, pol)
                        steps = row['trace_steps']
                        runs = [s['run'] for s in row['streams']]
                        for i, t in enumerate(steps):
                            self.assertLessEqual(sum(W.Network.high(x) for x in t['executed']), 2)
                            # cost reconciliation: executed services + hosting floor of residents before the step
                            before = steps[i - 1]['state_after'] if i else []
                            residents = {st['owner'] for st in before if st['stage'] == 2 and not st['burned'] and not st['done']}
                            expected = sum(float(e.acost[x]) for x in t['executed']) + sum(
                                max(0., float(e.costs[5] - e.acost[t['executed'][o]])) for o in residents)
                            self.assertAlmostEqual(t['cost'], expected, places=9)
                            for j, st in enumerate(t['state_after']):
                                if st['done']:
                                    self.assertNotIn(runs[j], t.get('leases_after', {}), 'completed session keeps a lease')
                            served = {ev['run']: ev for ev in t['streams']}
                            seen['acks'] += len(t.get('acknowledgements', [])) * (wname != 'v2_W3')
                            seen['cancellations'] += len(t.get('cancellations', []))
                            for a in t.get('acknowledgements', []):
                                ev = served.get(a['run'])
                                ok = ev is not None and ((ev['stage'] == 0 and ev['agent'] == a['source']) or
                                                         (ev['stage'] == 1 and ev['agent'] == a['source']))
                                follow = steps[i]['follow_after'][[s['run'] for s in row['streams']].index(a['run'])]
                                if not ok and follow is None:
                                    if wname == 'v2_W3':
                                        stale_v2 += 1
                                    else:
                                        self.fail(f'stale-at-birth ACK in {wname} {name}: {a}')
                            for c in t.get('cancellations', []):
                                j = [s['run'] for s in row['streams']].index(c['run'])
                                self.assertIsNone(t['follow_after'][j], 'no cancellation while following')
                                if c['reason'] == 'moved_away':
                                    self.assertNotEqual(served[c['run']]['agent'], c['source'])
                                if c['reason'] == 'session_burned':
                                    self.assertTrue(t['state_after'][j]['burned'])
                            dests = Counter()
                            for ev in t['streams']:
                                if ev['transferred']:
                                    dests[ev['agent']] += 1; seen['transfers'] += 1
                                    self.assertGreater(i, 0)
                                    self.assertIsNotNone(steps[i - 1]['follow_after'][runs.index(ev['run'])],
                                                         'admission only at the end of an in-flight transfer')
                                    self.assertTrue(e.serves(t['executed'][ev['agent']], 2 if ev['stage'] == 2 else 1))
                                    self.assertTrue(t['ready'][ev['agent']], 'arrival needs a ready receiver')
                                if ev['lost']:
                                    self.assertFalse(ev['virtual'] or ev['engaged'], 'only production goal commands are lost')
                            self.assertTrue(all(v <= 1 for v in dests.values()), 'competing arrivals: one per collector')
                        protected = [s for s in row['streams'] if s['eligible']]
                        self.assertEqual(row['protected'], sum(s['protected'] for s in protected))
                        burned_after = {}
                        for t in steps:
                            for ev in t['streams']:
                                if burned_after.get(ev['run']):
                                    self.assertFalse(ev['engaged'], 'a burned session is never engaged again')
                            for j, st in enumerate(t['state_after']):
                                burned_after[row['streams'][j]['run']] = st['burned']
        self.assertGreater(stale_v2, 0, 'the sample must show the stale-at-birth ACK that ack_fresh removes')
        self.assertGreater(seen['acks'], 0); self.assertGreater(seen['cancellations'], 0); self.assertGreater(seen['transfers'], 0)

    def test_request_expires_after_its_ttl(self):
        e = world(DIRECT); e.reset(common.bundles('1', 10)[0]); s = e.ss[0]; key = s.spec.run_id
        e.requests[key] = dict(source=2, dest=3, role=2, until=e.tick)
        e.step(np.zeros(4, np.int64))                  # receiver never serves: no ACK
        self.assertNotIn(key, e.leases)
        e.step(np.zeros(4, np.int64))
        self.assertNotIn(key, e.requests, 'an unacknowledged request disappears after its TTL')

    def test_exposed_lure_starts_no_transfer_and_releases_its_lease(self):
        for b in common.bundles('1', 10):
            e = world(DIRECT); e.reset(b); s = e.ss[0]
            try:
                ag = advance_until_native(e, s)
            except AssertionError:
                continue
            dst = e.destination(s.spec.run_id, ag, 2)
            if dst is None or s.done:
                continue
            t = s.t; u = s.spec.u.copy(); u[E.U_ENGAGE, t] = 0.; u[E.U_BURN, t] = 0.
            s.spec = dataclasses.replace(s.spec, u=u)
            e.leases[s.spec.run_id] = dict(source=ag, dest=dst, role=2, until=e.tick + 6)
            e.step(joint(**{f'a{ag}': 4}))
            ev = next(x for x in e.trace[-1]['streams'] if x['run'] == s.spec.run_id)
            if not ev['engaged']:
                continue                                    # lure_file incompatible with this command: try another
            self.assertTrue(ev['exposed']); self.assertTrue(s.burned); self.assertIsNone(s.follow)
            self.assertFalse(ev['rn']['bait_taken'], 'an exposed source never starts a transfer')
            self.assertNotIn(s.spec.run_id, e.leases, 'the burned session releases its lease (lease cleanup)')
            return
        self.fail('no fixture')

    def test_competing_arrival_into_an_occupied_collector_is_a_dead_end(self):
        e = world(DIRECT); b = common.bundles('1', 10)[0]; e.reset(b)
        a_, b_ = e.ss
        for _ in range(2):
            e.step(joint(a1=U6))
        a_.stage, a_.owner = 2, 1
        path = W.TOPO.transfer_route(W.TOPO.host(b_.spec.run_id, 1), W.TOPO.decoy(1, 2), ())
        b_.follow = dict(source=0, dest=1, role=2, path=list(path), position=len(path) - 2, wait=0)
        e.leases[b_.spec.run_id] = dict(source=0, dest=1, role=2, until=e.tick + 6)
        e.step(joint(a1=U6))
        ev = next(x for x in e.trace[-1]['streams'] if x['run'] == b_.spec.run_id)
        self.assertFalse(ev['transferred']); self.assertTrue(ev['rn']['dead_end'])

    def test_goal_command_during_transit_is_lost_at_the_source(self):
        e = world(DIRECT); b = common.bundles('1', 10)[0]
        specs = list(b[0]); sp = specs[0]
        e.reset(b); s = e.ss[0]
        t = s.t
        pos = sp.positions.copy(); pos[t] = sp.target if sp.target >= 0 else 1
        goal = sp.goal_cmd.copy(); goal[t] = True; u = sp.u.copy(); u[E.U_ENGAGE, t] = 1.0
        s.spec = dataclasses.replace(sp, positions=pos, goal_cmd=goal, u=u, target=int(pos[t]), p1=True)
        s.progress = e.cfg.goal_steps - 1
        path = W.TOPO.transfer_route(W.TOPO.decoy(0, 1), W.TOPO.decoy(3, 2), ())
        self.assertGreater(len(path), 3)
        s.follow = dict(source=0, dest=3, role=2, path=list(path), position=0, wait=0)
        e.leases[s.spec.run_id] = dict(source=0, dest=3, role=2, until=e.tick + 6)
        e.step(np.zeros(4, np.int64))
        ev = next(x for x in e.trace[-1]['streams'] if x['run'] == s.spec.run_id)
        self.assertEqual(ev['stage'], 0); self.assertTrue(ev['lost']); self.assertTrue(s.objective)


# ---------------------------------------------------------------------------------------------------------------
class InformationBoundary(unittest.TestCase):
    def test_actor_rows_and_rules_ignore_hidden_current_and_future_state(self):
        rng = np.random.default_rng(7)
        names = SPEC['local_controls'] + SPEC['coordinated_rules']
        seqs = [r['commands'] for r in common.runs('3', 'train')]
        for flags in (CHAIN, DIRECT):
            direct = bool(flags.get('direct_redirect'))
            for b in common.bundles('3', 12)[:(2 if QUICK else 4)]:
                e = world(flags); e.reset(b)
                pols = {n: rules_v3.build(n, e.scorer, seqs, direct=direct) for n in names}
                pols.update({} if direct else {'protocol': rules_v3.build('protocol', e.scorer, seqs)})
                driver = pols['coord:lure_file+profile:adaptive']
                while not e.done:
                    twin = e.clone(); twin.requests_of = dict(twin.requests_of)
                    for s in twin.ss:
                        t = s.t; u = s.spec.u.copy(); u[:] = rng.random(u.shape)
                        pos = s.spec.positions.copy(); pos[t:] = rng.integers(0, 6, len(pos) - t)
                        cmds = s.spec.commands[:t] + tuple((int(rng.integers(0, NT)),) for _ in s.spec.commands[t:])
                        s.spec = dataclasses.replace(s.spec, u=u, positions=pos, commands=cmds,
                                                     target=int(rng.integers(0, 6)), p1=not s.spec.p1)
                        rc = list(twin.requests_of[s.spec.run_id])
                        rc[t:] = [SV.CLASSES[int(rng.integers(0, len(SV.CLASSES)))] for _ in rc[t:]]
                        twin.requests_of[s.spec.run_id] = tuple(rc)
                    np.testing.assert_array_equal(e.local(), twin.local(), err_msg='actor input leaks hidden state')
                    for n, p in pols.items():
                        np.testing.assert_array_equal(p(e), p(twin), err_msg=n)
                    e.step(driver(e))

    def test_bigram_statistics_use_training_runs_only(self):
        for s in common.CFG['scenarios']:
            f = common.fold(s); train = {r['id'] for r in common.runs(s, 'train')}
            self.assertFalse(train & set(f['test_runs'])); self.assertFalse(train & set(f['val_runs']))

    def test_v2_rule_names_reproduce_v2_actions(self):
        seqs = [r['commands'] for r in common.runs('1', 'train')]
        for name in ('coord:lure_file', 'coord:greedy', 'coord:lure_file+persona_collector', 'coord:lure_file+always_ready'):
            for direct in (False, True):
                e = world(dict(COMPAT_DIRECT, direct_redirect=direct)); e.reset(common.bundles('1', 11)[3])
                p2 = rules_v2.build(name, e.scorer, seqs, direct=direct); p3 = rules_v3.build(name, e.scorer, seqs, direct=direct)
                while not e.done:
                    np.testing.assert_array_equal(p2(e), p3(e), err_msg=name); e.step(p2(e))


# ---------------------------------------------------------------------------------------------------------------
def tiny_envs(flags, n=2, scenario='4', seed=10):
    src = common.Source(scenario, seed)
    envs = [world(flags) for _ in range(n)]
    for e in envs:
        e.reset(src.next())
    return envs, src


class LearnerTests(unittest.TestCase):
    def test_cf_branches_only_for_mappo_cf(self):
        for name, expected in (('MAPPO', 0), ('MAPPO_CF', 3 * 2 * 4), ('IPPO', 0)):
            net = L.Learners(name, 10, 'cpu', None, False, profiles=True)
            envs, src = tiny_envs(DIRECT)
            b, stats = L.collect(net, envs, src, 3)
            self.assertEqual(stats.get('cf_branches', 0), expected, name)
            self.assertEqual(b['x'].shape[-1], W.dims(True)[1])
            if name != 'MAPPO_CF':
                self.assertFalse(b['cf'].any())

    def test_mappo_variants_share_architecture_and_initial_weights(self):
        m, c, i = (L.Learners(n, 12, 'cpu', None, False, profiles=True) for n in ('MAPPO', 'MAPPO_CF', 'IPPO'))
        for kind in ('actors', 'critics'):
            a, b = getattr(m, kind).state_dict(), getattr(c, kind).state_dict()
            for k in a:
                torch.testing.assert_close(a[k], b[k], rtol=0, atol=0)
        sm, sc = m.structure(), c.structure()
        self.assertEqual({k: v for k, v in sm.items() if k not in ('name', 'counterfactual')},
                         {k: v for k, v in sc.items() if k not in ('name', 'counterfactual')})
        for actor in i.actors:                                # every IPPO agent starts from the same actor weights
            for k, v in actor.state_dict().items():
                torch.testing.assert_close(v, m.actors[0].state_dict()[k], rtol=0, atol=0)
        self.assertEqual(i.structure()['actors'], 4); self.assertEqual(i.structure()['critic_input'], W.dims(True)[1])
        self.assertEqual(sm['critic_input'], W.dims(True)[2])

    def test_ippo_update_changes_only_its_own_agent(self):
        net = L.Learners('IPPO', 10, 'cpu', None, False, profiles=True)
        envs, src = tiny_envs(DIRECT)
        b, _ = L.collect(net, envs, src, 4)
        adv, ret = L.advantages(net, b)
        before = [copy.deepcopy(x.state_dict()) for x in list(net.actors) + list(net.critics)]
        opt_before = [copy.deepcopy(o.state_dict()) for o in net.oa + net.oc]
        norms = copy.deepcopy(net.norms); rngs = [r.bit_generator.state for r in net.rngs]
        i = 2
        L.update_agent(net, i, b['x'][:, :, i].reshape(-1, net.D), b['c'][:, :, i].reshape(-1, b['c'].shape[-1]),
                       b['act'][:, :, i].ravel(), b['logp'][:, :, i].ravel(), b['v'][:, :, i].ravel(),
                       adv[:, :, i].ravel(), ret[:, :, i].ravel())
        mods = list(net.actors) + list(net.critics)
        for j, (m, s0) in enumerate(zip(mods, before)):
            same = all(torch.equal(v, s0[k]) for k, v in m.state_dict().items())
            self.assertEqual(same, j % 4 != i, f'module {j}')
        for j, (o, s0) in enumerate(zip(net.oa + net.oc, opt_before)):
            if j % 4 != i:
                self.assertEqual(o.state_dict()['state'], s0['state'])
        for j in range(4):
            if j != i:
                self.assertEqual(net.rngs[j].bit_generator.state, rngs[j])
                self.assertEqual(net.norms[j].stats(), norms[j].stats())

    def test_ippo_actions_and_values_read_only_the_local_row(self):
        net = L.Learners('IPPO', 10, 'cpu', None, False, profiles=True)
        envs, _ = tiny_envs(DIRECT, n=1)
        e = envs[0]
        self.assertEqual(e.critic_inputs(False).shape, (4, net.D))
        np.testing.assert_array_equal(e.critic_inputs(False), e.local())
        x = e.local()[None]; y = x.copy(); y[0, [0, 1, 3]] = np.random.default_rng(1).random(y[0, [0, 1, 3]].shape)
        torch.testing.assert_close(net.logits(x)[0, 2], net.logits(y)[0, 2], rtol=0, atol=0)
        torch.testing.assert_close(torch.tensor(net.values(x)[0, 2]), torch.tensor(net.values(y)[0, 2]), rtol=0, atol=0)

    def test_cf_clone_preserves_state_and_draws(self):
        envs, _ = tiny_envs(DIRECT, n=1); e = envs[0]
        for _ in range(3):
            e.step(np.array([4, U6, 4, 4]))
        snap = copy.deepcopy(e.trace); draws = [s.spec.u.copy() for s in e.ss]
        state = [(s.t, s.stage, s.owner, s.burned, s.done) for s in e.ss]
        twin = e.clone()
        shadow = e.clone(); shadow.step(np.array([0, U6, 4, 4])); shadow.step(np.array([1, 0, 0, 5]))
        self.assertEqual(e.trace, snap); self.assertEqual([(s.t, s.stage, s.owner, s.burned, s.done) for s in e.ss], state)
        for s, u in zip(e.ss, draws):
            np.testing.assert_array_equal(s.spec.u, u)
        r1 = e.step(np.array([4, U6, 4, 4])); r2 = twin.step(np.array([4, U6, 4, 4]))
        self.assertEqual(r1[0], r2[0]); self.assertEqual(e.trace[-1], twin.trace[-1])

    def test_reservation_overwritten_alternatives_are_identified(self):
        net = L.Learners('MAPPO_CF', 10, 'cpu', None, False, profiles=True)
        envs, src = tiny_envs(DIRECT, n=1); e = envs[0]
        key = e.ss[0].spec.run_id
        e.leases[key] = dict(source=0, dest=1, role=2, until=e.tick + 6); e.lease_service[key] = U6
        b, stats = L.collect(net, [e], src, 1)
        self.assertGreaterEqual(stats['cf_alternative_overwritten'], 1, 'the reserved receiver keeps its service in the branch')
        self.assertTrue(b['cf_noop'][0, 0, 1], 'overwritten on both branches: exactly zero credit, flagged')
        self.assertAlmostEqual(float(b['cf'][0, 0, 1]), 0.0, places=5)

    def opts(self):
        return dict(updates=2, n_envs=1, rollout=4, evaluate_every=1, world='C2_direct',
                    world_spec=SPEC['worlds']['C2_direct'], conditions=['primary'])

    def test_save_load_interrupted_resume_and_corruption(self):
        import train_v3
        from rn_learning import checked_load
        with tempfile.TemporaryDirectory(prefix='v3_resume_') as tmp:
            a, b = Path(tmp) / 'a', Path(tmp) / 'b'
            opts = self.opts()
            for name in L.LEARNERS:
                key = ('4', 10, 'no_history', name)
                train_v3.train_cell(key, 'cpu', a, opts, (None, None))
                self.assertEqual(train_v3.train_cell(key, 'cpu', b, opts, (None, None), stop_after=1), 'intentional interruption')
                train_v3.train_cell(key, 'cpu', b, opts, (None, None))
                ra = train_v3.verify_cell(key, 'cpu', a, opts, (None, None))
                rb = train_v3.verify_cell(key, 'cpu', b, opts, (None, None))
                for field in ('curve', 'summaries', 'diagnostics', 'training_run_counts', 'cf_stats'):
                    common.C.assert_same(ra[field], rb[field], 'resume ' + field)
                wa = checked_load(train_v3.cell_dir(key, a) / 'final.pt')['net']
                wb = checked_load(train_v3.cell_dir(key, b) / 'final.pt')['net']
                for kind in ('actors', 'critics'):
                    for k, v in wa[kind].items():
                        torch.testing.assert_close(v, wb[kind][k], rtol=0, atol=0)
                self.assertEqual(ra['counterfactual_steps'], 2 * 4 * 4 if name == 'MAPPO_CF' else 0)
                self.assertEqual(ra['structure']['shared_actor'], name != 'IPPO')
            d = train_v3.cell_dir(('4', 10, 'no_history', 'IPPO'), a)
            p = d / 'selected_primary.json.gz'; original = p.read_bytes(); p.write_bytes(original + b'x')
            with self.assertRaises(RuntimeError):
                train_v3.verify_cell(('4', 10, 'no_history', 'IPPO'), 'cpu', a, opts, (None, None), rerun=False)
            p.write_bytes(original)
            resume = train_v3.cell_dir(('4', 10, 'no_history', 'IPPO'), b) / 'resume.pt'
            resume.write_bytes(resume.read_bytes() + b'corrupt')
            with self.assertRaises(RuntimeError):
                checked_load(resume)


# ---------------------------------------------------------------------------------------------------------------
class GateAndPipeline(unittest.TestCase):
    def test_gate_logic_on_a_synthetic_table(self):
        base = dict(E1=3., P1=.3, depth=3.5, cost=9., handoffs=0., ret=0.)
        table = {}
        for n in SPEC['local_controls']:
            table[f'C2_direct|{n}|h=1|m=1'] = dict(base, **{'return': -6.})
        good = dict(E1=4., P1=.4, depth=4., cost=9., handoffs=1.)
        table['C2_direct|coord:lure_file|h=1|m=1'] = dict(good, **{'return': -4.})
        table['C2_direct|coord:lure_file|h=0|m=1'] = dict(base, **{'return': -7.})
        with patch.dict(audit_v3.SPEC, worlds={'C2_direct': SPEC['worlds']['C2_direct']}, coordinated_rules=['coord:lure_file']):
            g, verdicts = audit_v3.gate(table)
        self.assertTrue(g['passed']); self.assertEqual(g['pilot_world'], 'C2_direct')
        table['C2_direct|coord:lure_file|h=1|m=1']['return'] = -6.5               # G4 fails: below the best local return
        with patch.dict(audit_v3.SPEC, worlds={'C2_direct': SPEC['worlds']['C2_direct']}, coordinated_rules=['coord:lure_file']):
            g, verdicts = audit_v3.gate(table)
        self.assertFalse(g['passed']); self.assertTrue(verdicts[0]['useful_tradeoff'])

    def test_audit_job_is_deterministic_and_reconciled(self):
        w, s, seed, out = audit_v3.job(('C2_direct', '4', 10))
        _, _, _, again = audit_v3.job(('C2_direct', '4', 10))
        self.assertEqual(out, again)
        self.assertEqual(len(out), len(audit_v3.conditions('C2_direct')))
        for cond, v in out.items():
            F = v['funnel']
            self.assertEqual(F.get('requests_created', 0), F.get('request_instances', 0), cond)
            self.assertEqual(sum(n for k, n in F.items() if k.startswith('request_first_failure:')),
                             F.get('request_instances', 0), cond)
            self.assertEqual(len(v['hashes']), len(common.bundles('4', 10)))
        self.assertGreater(out['coord:lure_file+profile:user|h=1|m=1']['funnel'].get('profile_commands', 0), 0)

    def test_runner_never_trains_without_a_verified_pass(self):
        import run_v3
        with tempfile.TemporaryDirectory(prefix='v3_runner_') as tmp:
            root = Path(tmp); (root / 'audit').mkdir()
            run_v3.write(root / 'audit' / 'GATE.json', dict(gate=dict(passed=False, pilot_world=None)))
            run_v3.write(root / 'audit' / 'STOP.json', dict(stop=True))
            with self.assertRaises(SystemExit):                                     # not replayed -> no decision
                run_v3.pilot(root, 'cpu', 1)
            run_v3.write(root / 'audit' / 'AUDIT_VERIFY.json', dict(passed=True, code_identity=run_v3.identity()))
            self.assertFalse(run_v3.pilot(root, 'cpu', 1))                          # verified FAIL -> no training
            self.assertFalse((root / 'pilot').exists())
            run_v3.write(root / 'audit' / 'AUDIT_VERIFY.json', dict(passed=True, code_identity='other code'))
            with self.assertRaises(SystemExit):
                run_v3.pilot(root, 'cpu', 1)


if __name__ == '__main__':
    unittest.main()
