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
    def test_cached_draws_and_payoffs_equal_direct_formulas(self):
        import hashlib
        for seed in (0,917,99123):
            for index in range(12):
                for channel in ('engage','burn','dead','random_score'):
                    raw=json.dumps([seed,'sample',index,channel])
                    expected=int.from_bytes(hashlib.sha256(raw.encode()).digest()[:8],'big')/2**64
                    self.assertEqual(M.keyed_draw(seed,'sample',index,channel),expected)
                    self.assertEqual(M.keyed_draw(seed,'sample',index,channel),expected)
        for t in M.PAYOFF:
            for action in range(6):self.assertEqual(M.rho([t],action),M.PAYOFF[t][action])
            self.assertEqual(M.rho_full([t]),max(M.PAYOFF[t][1:]))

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
        self.assertEqual(M.durations([0, 10, 30, 70]), [0, 10, 20, 40])
        self.assertEqual(M.durations([0, None, 30]), [0, 0, 0])
        self.assertEqual(M.durations([0, 10, None, 40, 60]), [0, 10, 0, 0, 20])
        with self.assertRaises(ValueError):M.durations([0, -1])
        with self.assertRaises(ValueError):M.durations([0, float('nan')])

    def test_config_validation(self):
        for bad in (dict(k=4), dict(k=1.0), dict(beta=1.5), dict(harden_minutes=-1), dict(pool_cost=float('nan'))):
            with self.assertRaises(ValueError):
                M.Config(**bad)


class Mechanics(unittest.TestCase):
    def test_escape_cannot_credit_the_next_hour(self):
        times=[0,1,3601,3602,3603,3604,3605,3606]
        env=M.Mission([run('a',['start']*2+['bastion']*6,times=times)],0,M.Config(beta=1))
        env.streams[0].update(index=1,pooled=True)
        env.pool=[0]
        draws(env,burn=0.0)
        _,_,info=env.step([0]*4)
        self.assertTrue(info['rows'][0]['exposed'])
        self.assertEqual(env.streams[0]['dwell'],1)
        self.assertFalse(env.streams[0]['hardened'])

    def test_earned_past_time_can_harden_before_current_exposure(self):
        env=M.Mission([run('a',['start']*2+['bastion']*6,times=[0,1800,1801,1802,1803,1804,1805,1806])],0,M.Config(beta=1))
        env.streams[0].update(index=1,pooled=True)
        env.pool=[0]
        draws(env,burn=0.0)
        env.step([0]*4)
        self.assertEqual(env.streams[0]['dwell'],1800)
        self.assertTrue(env.streams[0]['hardened'])

    def test_diversion_does_not_credit_pre_entry_or_post_trace_time(self):
        env=draws(M.Mission([run('a',['start']*8,times=[0,9000,9060,9120,9180,9240,9300,9360])],0,M.Config(harden_minutes=1000)))
        env.step([1,0,0,0]);env.step([3,0,0,0])
        self.assertEqual(env.streams[0]['dwell'],0)
        while not env.done:env.step([0]*4)
        self.assertEqual(env.streams[0]['dwell'],360)

    def test_release_precedes_current_command_and_frees_slot_cost(self):
        env=draws(M.Mission([run('a',['start']*8,times=[0,1,1801,1802,1803,1804,1805,1806])],0,M.Config(release_on_harden=True)))
        env.step([1,0,0,0]);env.step([3,0,0,0])
        _,_,info=env.step([0]*4)
        self.assertTrue(info['rows'][0]['released'])
        self.assertFalse(info['rows'][0]['pooled'])
        self.assertEqual(info['rows'][0]['zone'],'start')
        self.assertEqual(info['cost'],0)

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
        env.step([0, 0, 0, 0])                                   # command 2: only previous 60 seconds elapsed
        self.assertFalse(env.streams[0]['hardened'])
        env.step([0, 0, 0, 0])                                   # command 3: 2880 more seconds elapsed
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
    def test_fold_local_selection_ignores_other_folds(self):
        import frontier as F
        import fixed_test as T
        from unittest.mock import patch
        rows=[]
        for c in [x for x in F.configs() if x['setting']=='primary']:
            cost=100. if c['structure']=='best_fixed' else 0. if c['structure']=='null_policy' else 50.
            p=0. if c['structure'] in ('best_fixed','null_policy') else .5
            metrics=dict(cost_per_bundle=cost,P1=p,episodes=1,E1=1.,depth=1.)
            rows.append(dict(config=c,key=F.key(c),metrics=metrics,attackers={},bundles={},fold_metrics={f:dict(metrics) for f in FOLDS}))
        with patch.object(F,'SETTINGS',{'primary':M.Config()}):
            a=T.choose(rows)
            altered=copy.deepcopy(rows)
            for r in altered:r['fold_metrics']['CL2']['P1']=.99
            b=T.choose(altered)
        self.assertTrue(all(a[k]['CL1']==b[k]['CL1'] for k in a))
        for f in FOLDS:self.assertFalse(set(fold_runs(f,'val'))&set(fold_runs(f,'test')))

    def test_attacker_cluster_bootstrap_keeps_repeats_together(self):
        import frontier as F
        a={'attackers':{'a':[9,9,9],'b':[0,9,9],'ineligible':[0,0,9]}}
        b={'attackers':{'a':[0,9,9],'b':[0,9,9],'ineligible':[0,0,9]}}
        mean,low,high=F.boot_mix([(1.,a)],[(1.,b)],reps=200)
        self.assertEqual(mean,.5)
        self.assertEqual((low,high),(0.,1.))

    def test_full_verifier_replays_every_fixture_and_rejects_metric_corruption(self):
        import frontier as F
        from unittest.mock import patch
        import tempfile
        selected=F.configs()[:2]
        with tempfile.TemporaryDirectory() as tmp, patch.object(F,'OUT',Path(tmp)),patch.object(F,'configs',return_value=selected):
            F.run('val',workers=2)
            self.assertEqual(F.verify('val',workers=2),0)
            p=Path(tmp)/'rows.jsonl'
            rs=[json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]
            rs[0]['metrics']['E1']+=1
            p.write_text('\n'.join(F.canon(x) for x in rs)+'\n',encoding='utf-8')
            with self.assertRaises(ValueError):F.verify('val',workers=2)

    def test_all_attackers_have_balanced_coverage(self):
        from common import coverage
        for split in ('val','test'):
            cov=coverage(split)
            self.assertEqual(cov['total_attackers'],96)
            self.assertEqual(cov['total_episodes'],288)
            for f in FOLDS:
                self.assertEqual(set(cov[f]['appearances'].values()),{9})
                self.assertTrue(all(len(set(j['runs']))==3 for j in bundles(f,split)))
                self.assertEqual(bundles(f,split),bundles(f,split))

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
