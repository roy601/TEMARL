"""Tests for mission v1.2 (python -m unittest test_mission -v)."""
import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

import mission as M
from common import FOLDS, bundles, corpus, digest, fold_runs

HERE = Path(__file__).resolve().parent
V11 = HERE.parent / 'casinolimit_mission_v1_1'


def run(rid, machines, labels=('T1003',), times=None):
    times = times if times is not None else [60.0 * i for i in range(len(machines))]
    return dict(id=rid, commands=[dict(labels=tuple(labels), machine=m, time=t) for m, t in zip(machines, times)])


def draws(env, **fixed):
    """Replace the draws: channel -> value (engage 0.0 = always engaged, burn/dead 0.999 = never exposed)."""
    base = dict(engage=0.0, burn=0.999, dead=0.999)
    base.update(fixed)
    env.uniform = lambda i, ch: base[ch](i, env) if callable(base[ch]) else base[ch]
    return env


class Basics(unittest.TestCase):
    def test_payoff_pinned_to_v11(self):
        self.assertEqual(digest(M.PAYOFF_PATH), digest(V11 / 'payoff_cl.json'))

    def test_target_and_arrival(self):
        self.assertEqual(M.target_of(['start', 'start', 'bastion', 'start', 'meet', 'meet']), (4, 'meet'))
        self.assertEqual(M.target_of(['start'] * 9), (None, None))
        ms = ['start', 'start', 'bastion', 'bastion', 'meet']
        self.assertTrue(M.arrival_within(ms, 1, 2))
        self.assertFalse(M.arrival_within(ms, 3, 1))
        self.assertTrue(M.arrival_within(ms, 3, 2))

    def test_durations(self):
        self.assertEqual(M.durations([0, 10, 30, 70]), [10, 20, 40, 20])
        self.assertEqual(M.durations([0, None, 30]), [22.6, 22.6, 22.6])       # no complete gap: corpus median
        self.assertEqual(M.durations([0, 10, None, 40, 60]), [10, 15, 15, 20, 15])

    def test_config_validation(self):
        for bad in (dict(k=4), dict(k=1.0), dict(beta=1.5), dict(harden_minutes=-1), dict(pool_cost=float('nan'))):
            with self.assertRaises(ValueError):
                M.Config(**bad)


class Mechanics(unittest.TestCase):
    def test_engaged_lure_diverts_and_pool_answers(self):
        env = draws(M.Mission([run('a', ['start'] * 9)], 0, M.Config(harden_minutes=0)))
        env.step([1, 0, 0, 0])                                   # first command: decoy 1, sets last_zone
        _, _, info = env.step([3, 0, 0, 0])                      # credential lure, engaged, slot free
        self.assertTrue(info['rows'][0]['diverted'])
        self.assertEqual(env.pool, [0])
        self.assertEqual(env.observe()[0]['sessions'], ())       # pooled sessions are not seen by zones
        self.assertEqual(env.observe()[0]['pool_free'], 0)
        _, _, info = env.step([0, 0, 0, 0])
        self.assertEqual(info['rows'][0]['zone'], 'pool')
        self.assertEqual(info['cost'], 0.5)                      # one occupied slot, all zones null

    def test_dead_end_when_no_slot(self):
        env = draws(M.Mission([run('a', ['start'] * 9), run('b', ['start'] * 9)], 0, M.Config(k=1)), dead=0.0)
        env.step([1, 0, 0, 0])
        _, _, info = env.step([3, 0, 0, 0])
        div = [r['diverted'] for r in info['rows']]
        self.assertEqual(sorted(div), [False, True])
        self.assertEqual(env.counts['dead_ends'], 1)
        loser = next(r for r in info['rows'] if not r['diverted'])
        self.assertTrue(loser['exposed'])
        self.assertTrue(env.streams[[r['id'] for r in env.runs].index(loser['run'])]['burned'])

    def test_k0_never_diverts(self):
        env = draws(M.Mission([run('a', ['start'] * 9)], 0, M.Config(k=0)))
        env.step([1, 0, 0, 0])
        env.step([3, 0, 0, 0])
        self.assertEqual(env.pool, [])
        self.assertEqual(env.counts['dead_ends'], 1)

    def test_exposure_in_pool_frees_slot_and_burns(self):
        env = draws(M.Mission([run('a', ['start'] * 9)], 0, M.Config(harden_minutes=0)))
        env.step([1, 0, 0, 0])
        env.step([3, 0, 0, 0])
        env.uniform = lambda i, ch: 0.0                          # pool command: exposed
        _, _, info = env.step([0, 0, 0, 0])
        self.assertTrue(info['rows'][0]['escape'])
        s = env.streams[0]
        self.assertTrue(s['burned'])
        self.assertFalse(s['pooled'])
        self.assertIsNone(s['last_zone'])
        self.assertEqual(env.pool, [])
        draws(env)
        _, _, info = env.step([3, 0, 0, 0])                      # burned: decoys no longer engage
        self.assertFalse(info['rows'][0]['engaged'])

    def test_breach_on_unengaged_target_command(self):
        env = draws(M.Mission([run('a', ['start'] * 8 + ['bastion'] * 3)], 0, M.Config()), engage=0.999)
        while not env.done:
            env.step([0, 0, 0, 0])
        self.assertTrue(env.streams[0]['breached'])
        self.assertEqual(env.streams[0]['index'], 9)            # stopped at its first target command
        self.assertEqual(env.summary()['protected'], 0)

    def test_time_hardening_protects_after_escape(self):
        ms = ['start'] * 4 + ['bastion'] * 6
        times = [0, 60, 120, 180, 240, 1240, 2240, 2300, 2360, 2420]     # two long pauses while pooled
        env = draws(M.Mission([run('a', ms, times=times)], 0, M.Config(harden_minutes=30)))
        env.step([1, 0, 0, 0])
        env.step([3, 0, 0, 0])                                   # diverted after command 1
        for _ in range(5):
            env.step([0, 0, 0, 0])                               # pool commands 2..6: dwell 60+60+60+1000+1000 s
        self.assertTrue(env.streams[0]['hardened'])
        env.uniform = lambda i, ch: 0.0 if ch == 'burn' else 0.999       # exposed, then nothing engages
        while not env.done:
            env.step([0, 0, 0, 0])
        s = env.streams[0]
        self.assertTrue(s['burned'])
        self.assertFalse(s['breached'])
        self.assertEqual(env.summary()['protected'], 1)

    def test_not_hardened_before_threshold(self):
        ms = ['start'] * 4 + ['bastion'] * 6
        env = draws(M.Mission([run('a', ms)], 0, M.Config(harden_minutes=30)))  # 60 s gaps
        env.step([1, 0, 0, 0])
        env.step([3, 0, 0, 0])
        env.step([0, 0, 0, 0])
        env.uniform = lambda i, ch: 0.0 if ch == 'burn' else 0.999
        while not env.done:
            env.step([0, 0, 0, 0])
        self.assertTrue(env.streams[0]['breached'])

    def test_trace_end_in_pool_frees_slot(self):
        env = draws(M.Mission([run('a', ['start'] * 8)], 0, M.Config(harden_minutes=0)))
        env.step([1, 0, 0, 0])
        env.step([3, 0, 0, 0])
        while not env.done:
            env.step([0, 0, 0, 0])
        self.assertEqual(env.pool, [])
        self.assertFalse(env.streams[0]['pooled'])

    def test_release_on_harden(self):
        ms = ['start'] * 4 + ['bastion'] * 6
        times = [0, 60, 120, 3000, 3060, 3120, 3180, 3240, 3300, 3360]
        env = draws(M.Mission([run('a', ms, times=times)], 0, M.Config(harden_minutes=30, release_on_harden=True)))
        env.step([1, 0, 0, 0])
        env.step([3, 0, 0, 0])
        env.step([0, 0, 0, 0])                                   # command 2: dwell 2880 s -> hardened, released
        self.assertTrue(env.streams[0]['hardened'])
        self.assertEqual(env.pool, [])
        self.assertEqual(env.counts['releases'], 1)
        while not env.done:
            env.step([0, 0, 0, 0])
        self.assertFalse(env.streams[0]['breached'])

    def test_cost_accounting(self):
        env = draws(M.Mission([run('a', ['start'] * 9)], 0, M.Config(harden_minutes=0)))
        _, _, info = env.step([1, 5, 2, 0])
        self.assertAlmostEqual(info['cost'], 0.1 + 0.5 + 0.5)
        env.step([3, 0, 0, 0])
        _, _, info = env.step([4, 0, 0, 0])
        self.assertAlmostEqual(info['cost'], 0.1 + 0.5)
        self.assertAlmostEqual(env.cost, 1.1 + 0.1 + 0.6)

    def test_rotating_order(self):
        env = M.Mission([run('a', ['start'] * 9), run('b', ['start'] * 9)], 0, M.Config())
        first = []
        for _ in range(4):
            _, _, info = env.step([1, 1, 1, 1])
            first.append(info['rows'][0]['run'])
        self.assertEqual(first, ['a', 'b', 'a', 'b'])

    def test_determinism_and_seed(self):
        runs, _ = corpus()
        job = bundles('CL2', 'val')[5]
        used = [runs[r] for r in job['runs']]
        a = M.episode(used, job['seed'], M.Config(), 'independent', 0.0, M.random_scorer(1))
        b = M.episode(copy.deepcopy(used), job['seed'], M.Config(), 'independent', 0.0, M.random_scorer(1))
        c = M.episode(used, job['seed'] + 1, M.Config(), 'independent', 0.0, M.random_scorer(1))
        self.assertEqual(a, b)
        self.assertNotEqual(a[1], c[1])


class PastOnly(unittest.TestCase):
    def test_observation_keys_and_scorer_index(self):
        calls = []

        def scorer(rid, index):
            calls.append((rid, index))
            return 0.5
        env = M.Mission([run('a', ['start'] * 9)], 0, M.Config(), scorer)
        env.step([1, 0, 0, 0])
        env.step([1, 0, 0, 0])
        obs = env.observe()
        self.assertEqual(set(obs[0]), M.OBS_KEYS)
        self.assertEqual(set(obs[0]['sessions'][0]), {'stream', 'score', 'last'})
        self.assertEqual(calls[-1], ('a', 2))                    # index = commands already executed

    def test_observation_ignores_the_future(self):
        base = run('a', ['start'] * 5 + ['bastion'] * 5)
        changed = copy.deepcopy(base)
        for c in changed['commands'][3:]:
            c['labels'] = ('T1005',)
            c['machine'] = 'meet'
        outs = []
        for r in (base, changed):
            env = M.Mission([r], 0, M.Config(), M.tactic_scorer([r]))
            env.uniform = lambda i, ch: 0.999
            env.step([1, 0, 0, 0])
            env.step([1, 0, 0, 0])
            env.step([1, 0, 0, 0])
            outs.append(env.observe())
        self.assertEqual(outs[0], outs[1])

    def test_predictor_features_are_past_only(self):
        import anticipate as A
        runs, _ = corpus()
        cmds = runs[fold_runs('CL1', 'val')[0]]['commands']
        alt = copy.deepcopy(cmds)
        for c in alt[6:]:
            c['labels'] = ('T1005',)
            c['machine'] = 'intranet'
        for i in (1, 3, 6):
            for x, y in zip(A.sample(cmds, i), A.sample(alt, i)):
                self.assertTrue((x == y).all())

    def test_score_tables_cover_val_and_test_runs(self):
        runs, _ = corpus()
        for kind in ('bag', 'seq'):
            for fold in FOLDS:
                table = json.loads((HERE / 'scores' / f'{kind}_{fold}.json').read_text(encoding='utf-8'))
                ids = fold_runs(fold, 'val') + fold_runs(fold, 'test')
                self.assertEqual(sorted(table), sorted(ids))
                self.assertFalse(set(table) & set(fold_runs(fold, 'train')))
                for r in ids:
                    self.assertEqual(len(table[r]), len(runs[r]['commands']))
                    self.assertEqual(table[r][0], 0.0)


class Rules(unittest.TestCase):
    def obs(self, scores, free, tick=0):
        out = []
        for z, sc in enumerate(scores):
            ses = () if sc is None else (dict(stream=z, score=sc, last=('T1003',)),)
            out.append(dict(zone=z, sessions=ses, recent=(), history=(), last_executed=0, pool_free=free, tick=tick))
        return tuple(out)

    def test_independent(self):
        self.assertEqual(M.independent(self.obs([0.9, 0.1, None, 0.6], 1), 0.5), [3, 1, 0, 3])
        self.assertEqual(M.independent(self.obs([0.9, 0.1, None, 0.6], 0), 0.5), [1, 1, 0, 1])
        self.assertEqual(M.independent(self.obs([0.9, None, None, None], 1), 0.5, idle=1), [3, 1, 1, 1])

    def test_centralized_respects_free_slots(self):
        self.assertEqual(M.centralized(self.obs([0.9, 0.1, None, 0.6], 1), 0.5), [3, 1, 0, 1])
        self.assertEqual(M.centralized(self.obs([0.9, 0.1, None, 0.6], 2), 0.5), [3, 1, 0, 3])
        self.assertEqual(M.centralized(self.obs([0.9, 0.1, None, 0.6], 0), 0.5), [1, 1, 0, 1])

    def test_lure_choice_follows_last_labels(self):
        self.assertEqual(M._best_lure(('T1005',)), 4)
        self.assertEqual(M._best_lure(('T1003',)), 3)


class Data(unittest.TestCase):
    def test_validation_bundles_match_v11(self):
        code = ('import json, run_audit; _, jobs = run_audit.plan(12, 3); '
                'print(json.dumps([[j["fold"], j["bundle"], j["repeat"], j["runs"], j["seed"]] for j in jobs]))')
        out = subprocess.run([sys.executable, '-c', code], cwd=V11, capture_output=True, text=True, check=True).stdout
        theirs = json.loads(out)
        ours = [[j['fold'], j['bundle'], j['repeat'], j['runs'], j['seed']] for f in FOLDS for j in bundles(f, 'val')]
        self.assertEqual(ours, theirs)

    def test_test_bundles_use_only_test_attackers(self):
        for f in FOLDS:
            ids = set(fold_runs(f, 'test'))
            for j in bundles(f, 'test'):
                self.assertTrue(set(j['runs']) <= ids)

    def test_frontier_configs_unique(self):
        import frontier as F
        keys = [F.key(c) for c in F.configs()]
        self.assertEqual(len(keys), len(set(keys)))


if __name__ == '__main__':
    unittest.main()
