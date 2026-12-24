"""Unit tests for mission v1.1 (python run_audit.py selftest)."""
from dataclasses import replace
import json
from types import SimpleNamespace
import unittest

import mission as M
from mission import Action, Config, Mission, episode, policy, target_of, MODES, OBS_KEYS

DISC = next(t for t, tac in sorted(M.TACTIC.items()) if tac == 'Discovery')
LATM = next(t for t, tac in sorted(M.TACTIC.items()) if tac == 'Lateral Movement')


def run(rid, machines, labels=None):
    labels = labels or [(DISC,)] * len(machines)
    return dict(id=rid, commands=[dict(labels=tuple(l), machine=m) for l, m in zip(labels, machines)])


def always(env, value=0.0):
    env.uniform = lambda i, ch: value
    return env


NOEXPOSE = Config(beta=0.0)


class Data(unittest.TestCase):
    def test_payoff_file(self):
        d = json.loads(M.PAYOFF_PATH.read_text(encoding='utf-8'))
        self.assertEqual(len(d['labels']), 66)
        self.assertEqual(d['actions'], list(M.RESPONSES))
        self.assertEqual(M.PAYOFF[LATM][3], 0.9)          # lateral movement: credential lure is primary

    def test_corpus(self):
        import run_audit as R
        runs, folds = R.corpus()
        self.assertEqual(len(runs), 114)
        usable = [r for r in runs.values() if len(r['commands']) >= 8]
        self.assertEqual(sum(target_of([c['machine'] for c in r['commands']])[0] is not None for r in usable), 65)
        for r in runs.values():
            for c in r['commands']:
                self.assertTrue(all(t in M.PAYOFF for t in c['labels']))

    def test_target_of(self):
        self.assertEqual(target_of(['start', 'start', 'meet', 'start', 'bastion', 'start']), (4, 'bastion'))
        self.assertEqual(target_of(['start'] * 9), (None, None))
        self.assertEqual(target_of(['start', 'meet', 'start', 'meet']), (1, 'meet'))


class Rules(unittest.TestCase):
    def test_null_policy_breaches_at_first_unengaged_target_command(self):
        r = run('a', ['start'] * 5 + ['meet'] * 5)
        _, ev = episode([r], 3, Config(), 'null_policy')
        first = next(e for e in ev if e['zone'] == 'meet' and not e['engaged'])
        self.assertTrue(first['breach'])
        self.assertEqual(ev[-1], first)
        self.assertTrue(all(not e['breach'] for e in ev if e['zone'] == 'start'))

    def test_engaged_target_command_does_not_breach(self):
        env = always(Mission([run('a', ['start'] * 5 + ['meet'] * 5)], 0, NOEXPOSE))
        while not env.done:
            env.step([Action(1)] * 4)
        self.assertFalse(env.streams[0]['breached'])
        self.assertEqual(env.summary()['protected'], 1)

    def test_capacity_k1(self):
        env = Mission([run('a', ['start'] * 9)], 0, Config(k=1))
        _, _, _, info = env.step([Action(2)] * 4)
        self.assertEqual(sum(a in M.HIGH for a in info['executed']), 1)
        self.assertEqual(env.counts['high_denials'], 3)
        self.assertAlmostEqual(info['cost'], 0.5)

    def test_message_delay_cost_and_disable(self):
        env = Mission([run('a', ['start'] * 9)], 0, Config())
        self.assertEqual(env.observe()[2]['inbox'], ())
        _, _, _, info = env.step([Action(0, (2,)), Action(), Action(), Action()])
        self.assertAlmostEqual(info['cost'], 0.01)
        self.assertEqual(env.observe()[2]['inbox'], (0,))
        self.assertTrue(env.observe()[0]['sent_last'])
        env.step([Action()] * 4)
        self.assertEqual(env.observe()[2]['inbox'], ())
        off = Mission([run('a', ['start'] * 9)], 0, Config(messages=False))
        _, _, _, info = off.step([Action(0, (2,)), Action(), Action(), Action()])
        self.assertEqual(info['cost'], 0.0)
        self.assertEqual(off.observe()[2]['inbox'], ())

    def test_invalid_actions(self):
        env = Mission([run('a', ['start'] * 9)], 0)
        with self.assertRaises(ValueError):
            env.step([Action(0, (0,)), Action(), Action(), Action()])
        with self.assertRaises(ValueError):
            env.step([Action(6), Action(), Action(), Action()])
        with self.assertRaises(ValueError):
            Config(containment_hits=4, decoy_commands=3)

    def test_handoff_needs_prepared_partner(self):
        lm = [(LATM,)] * 12
        dead = always(Mission([run('a', ['start'] * 6 + ['meet'] * 6, lm)], 0, NOEXPOSE))
        _, _, _, info = dead.step([Action(3), Action(), Action(), Action()])
        self.assertIsNone(info['rows'][0]['redirect'])
        self.assertEqual(dead.counts['dead_ends'], 1)
        ok = always(Mission([run('a', ['start'] * 6 + ['meet'] * 6, lm)], 0, NOEXPOSE))
        _, _, _, info = ok.step([Action(3), Action(), Action(2), Action()])
        self.assertEqual(info['rows'][0]['redirect'], 'meet')
        _, _, _, info = ok.step([Action()] * 4)
        self.assertTrue(info['rows'][0]['in_decoy'])
        self.assertEqual(info['rows'][0]['zone'], 'meet')
        self.assertTrue(info['rows'][0]['engaged'])          # uniform 0 engages whenever rho > 0 (null: 0.05)
        self.assertEqual(ok.streams[0]['decoy_time'], 1)

    def test_k1_blocks_partner_when_slot_taken(self):
        env = always(Mission([run('a', ['start'] * 9, [(LATM,)] * 9)], 0, replace(NOEXPOSE, k=1)))
        # zone 1 asks for high first in rotating order at tick 1 ((1 + j) % 4 starts at zone 1)
        env.step([Action()] * 4)
        _, _, _, info = env.step([Action(3), Action(2), Action(2), Action()])
        self.assertEqual(info['executed'][2], 0)
        self.assertEqual(info['rows'][0]['redirect'], 'bastion')

    def test_containment_hardening_and_no_breach_in_decoy(self):
        r = run('a', ['start'] * 4 + ['meet'] * 20, [(LATM,)] + [(DISC,)] * 23)
        env = always(Mission([r], 0, NOEXPOSE))
        env.step([Action(3), Action(), Action(2), Action()])          # lure into meet's decoy
        while not env.done:
            env.step([Action(), Action(), Action(2), Action()])
        s = env.streams[0]
        self.assertTrue(s['contained_ever'] and s['hardened'] and not s['breached'])
        self.assertEqual(s['decoy_time'], 23)
        self.assertEqual(env.summary()['protected'], 1)
        self.assertEqual(env.counts['decoy_commands'], 23)

    def test_end_at_containment(self):
        r = run('a', ['start'] * 4 + ['meet'] * 20, [(LATM,)] + [(DISC,)] * 23)
        env = always(Mission([r], 0, replace(NOEXPOSE, post_containment=False)))
        env.step([Action(3), Action(), Action(2), Action()])
        while not env.done:
            env.step([Action(), Action(), Action(2), Action()])
        self.assertEqual(env.tick, 3)
        self.assertTrue(env.streams[0]['contained_ever'])

    def test_escape_returns_to_production_burned(self):
        r = run('a', ['start'] * 4 + ['meet'] * 20, [(LATM,)] + [(DISC,)] * 23)
        env = Mission([r], 0, Config(beta=1.0, response_commands=0))
        env.uniform = lambda i, ch: 0.0 if ch == 'engage' or env.streams[i]['decoy'] is not None else 0.99
        env.step([Action(3), Action(), Action(2), Action()])
        _, _, _, info = env.step([Action(), Action(), Action(2), Action()])
        self.assertTrue(info['rows'][0]['exposed'] and info['rows'][0].get('escape'))
        s = env.streams[0]
        self.assertTrue(s['burned'] and s['decoy'] is None and s['last_zone'] is None)
        while not env.done:
            env.step([Action(1)] * 4)
        self.assertTrue(s['breached'])                    # burned: never engaged again, breaches on the target

    def test_full_emulation_switch(self):
        r = run('a', ['start'] * 9, [(LATM,)] + [(DISC,)] * 8)
        on, off = (Mission([r], 0, replace(NOEXPOSE, decoy_full_emulation=f)) for f in (True, False))
        for env in (on, off):
            env.uniform = (lambda e: (lambda i, ch: 0.0 if e.tick == 0 else 0.5))(env)
            env.step([Action(3), Action(), Action(2), Action()])
            _, _, _, info = env.step([Action(), Action(), Action(2), Action()])
            env.row = info['rows'][0]
        self.assertTrue(on.row['engaged'])                # best decoy for Discovery 0.9 > 0.5
        self.assertFalse(off.row['engaged'])              # environment decoy for Discovery 0.1 < 0.5


class Information(unittest.TestCase):
    def bundle(self):
        import run_audit as R
        runs, jobs = R.plan(2, 1)
        return [runs[i] for i in jobs[0]['runs']], jobs[0]['seed']

    def test_observation_keys_and_start(self):
        runs, seed = self.bundle()
        env = Mission(runs, seed)
        for o in env.observe():
            self.assertEqual(set(o), OBS_KEYS)
            self.assertEqual(o['sessions'], ())

    def test_future_commands_do_not_change_past_observations(self):
        runs, seed = self.bundle()
        T = 6
        changed = [dict(r, commands=r['commands'][:T] + [dict(c, labels=(LATM,)) for c in r['commands'][T:]]) for r in runs]
        for mode in MODES:
            if mode == 'oracle_reference':
                continue
            a, b = Mission(runs, seed), Mission(changed, seed)
            for _ in range(T + 1):
                oa, ob = a.observe(), b.observe()
                self.assertEqual(oa, ob, mode)
                if a.done:
                    break
                a.step(policy(a, oa, mode))
                b.step(policy(b, ob, mode))

    def test_rules_do_not_read_hidden_state(self):
        runs, seed = self.bundle()
        for mode in MODES:
            if mode == 'oracle_reference':
                continue
            env = Mission(runs, seed)
            for _ in range(30):
                if env.done:
                    break
                obs = env.observe()
                proxy = SimpleNamespace(cfg=env.cfg, tick=env.tick)   # no runs, streams or targets
                acts = policy(proxy, obs, mode)
                self.assertEqual(acts, policy(env, obs, mode))
                env.step(acts)

    def test_determinism_and_common_draws(self):
        runs, seed = self.bundle()
        self.assertEqual(episode(runs, seed, Config(), 'coordinated_messages'),
                         episode(runs, seed, Config(), 'coordinated_messages'))
        a, b = Mission(runs, seed), Mission(runs, seed)
        b.step([Action(1)] * 4)
        b.streams[0]['index'] = 0
        self.assertEqual(a.uniform(0, 'engage'), b.uniform(0, 'engage'))

    def test_cost_accounting(self):
        runs, seed = self.bundle()
        env, total = Mission(runs, seed), 0.0
        while not env.done:
            _, _, _, info = env.step(policy(env, env.observe(), 'coordinated_messages'))
            total += info['cost']
        self.assertAlmostEqual(total, env.cost)


if __name__ == '__main__':
    unittest.main()
