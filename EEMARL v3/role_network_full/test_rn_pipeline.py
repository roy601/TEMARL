"""Pipeline checks: statistics by hand, learners and credit, cloning, checkpoint choice, and one tiny end-to-end
cell (clone -> train -> exact replay -> interrupted + resumed copy identical) with a stand-in encoder."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import torch

from rn_common import A, H, CFG, HP, M, T, E, bundles, plan, pairs
import rn_common as C
import rn_stats as ST
import rn_bc as BC
import rn_train as TR
import rn_learning as LN
import rn_report as RP
from rn_world import Network, Bank, D
from test_rn_world import DummyEncoder, network


def row(u=0, e=5., p=.25, c=.5):
    return dict(update=u, E1=e, P1=p, depth=6., cost_per_engaged=c)


class Statistics(unittest.TestCase):
    def test_paired_by_hand(self):
        from scipy import stats
        d = {'S2': [1., 2., 3.], 'S3': [2., 2., 5.]}
        out = ST.paired(d)
        v = np.var([1, 2, 3], ddof=1) / 3 + np.var([2, 2, 5], ddof=1) / 3
        se = np.sqrt(v) / 2
        df = v ** 2 / ((np.var([1, 2, 3], ddof=1) / 3) ** 2 / 2 + (np.var([2, 2, 5], ddof=1) / 3) ** 2 / 2)
        self.assertAlmostEqual(out['mean'], (2 + 3) / 2)
        self.assertAlmostEqual(out['p_two_sided'], 2 * stats.t.sf(2.5 / se, df))
        self.assertAlmostEqual(out['high'] - out['mean'], stats.t.ppf(.975, df) * se)

    def test_holm(self):
        self.assertEqual(ST.holm([.01, .04, None, .03]), [.03, .06, None, .06])

    def test_prob_better_ties_half_and_direction(self):
        x = {'S2': {10: {'E1': 2., 'cost_per_engaged': 1.}, 11: {'E1': 1., 'cost_per_engaged': 1.}}}
        a = {'S2': {10: {'E1': 1., 'cost_per_engaged': 2.}, 11: {'E1': 1., 'cost_per_engaged': .5}}}
        self.assertEqual(ST.prob_better(x, a, 'E1')['p'], .75)
        self.assertEqual(ST.prob_better(x, a, 'cost_per_engaged')['p'], .5)

    def test_decide_needs_every_check(self):
        rng = np.random.default_rng(0)
        n = lambda: rng.normal(0, .05)
        mk = lambda shift: {f: {s: {'E1': 3 + shift + n(), 'P1': .2 + shift / 10 + n() / 10, 'depth': 2 + shift + n(),
                                     'cost_per_engaged': 2 - shift + n()} for s in range(10, 20)} for f in CFG['folds']}
        res, ok = ST.decide(mk(1.), mk(0.))
        self.assertTrue(ok, res)
        res, ok = ST.decide(mk(0.), mk(1.))
        self.assertFalse(ok)
        # a gain on E1 that costs P1 more than the guard fails E1 only through the guard
        x, a = mk(0.), mk(0.)
        for f in x:
            for s in x[f]:
                x[f][s]['E1'] += 1; x[f][s]['P1'] -= .05
        res, _ = ST.decide(x, a)
        self.assertFalse(res['E1']['checks']['guard']); self.assertTrue(res['E1']['checks']['meaningful'])
        # identical arms: no p-value, so no pass (the frozen v3 rule)
        res, ok = ST.decide(a, a)
        self.assertFalse(ok); self.assertIsNone(res['E1']['holm_p'])


class Learning(unittest.TestCase):
    def test_actor_initialization_parity_and_critic_inputs(self):
        model = DummyEncoder(); ref = LN.Learners('v1_MAPPO', 1, 'cpu', model).actors.state_dict()
        for arm in CFG['arms']:
            n = LN.Learners(arm, 1, 'cpu', model)
            self.assertTrue(all(torch.equal(v, n.actors.state_dict()[k]) for k, v in ref.items()))
            self.assertEqual(n.central, 'MAPPO' in arm); self.assertEqual(n.cf, arm.endswith('_CF'))
        n = len(CFG['folds']) * len(CFG['seeds'])
        self.assertEqual(len(plan()), len(CFG['arms']) * n); self.assertEqual(len(pairs()), n)
        self.assertEqual(len(set(plan())), len(plan())); self.assertEqual(plan()[0][0], CFG['primary_arm'])
        self.assertEqual(HP, {**T.HP, **CFG.get('hp_override', {})})
        if not C.PREVIEW:
            self.assertEqual(HP, T.HP)

    def test_cf_credit_by_hand(self):
        out = LN.cf_credit([5.], [[3.] * A], [0], [[0] * A], np.full((1, A), 4.), np.full((1, A), 2.), .5)
        np.testing.assert_allclose(out, 3.)
        rewards = np.array([[1.], [2.]]); done = np.array([[0.], [1.]]); v = np.zeros((2, 1, A))
        adv, ret = M.compute_gae(rewards, done, v, np.full((1, A), 999.), .5, 1.)
        np.testing.assert_allclose(adv, 2.); np.testing.assert_allclose(ret, 2.)

    def test_schedule_choice_and_gate_rules(self):
        self.assertEqual([LN.coefficient(i, 128) for i in (0, 16, 32, 127)], [1., .5, 0., 0.])
        self.assertEqual(BC.choose([row(), row(1, 8, .229), row(2, 9, c=.501), row(3)])['update'], 0)
        self.assertEqual(BC.choose([row(), row(2, 6, .23), row(1, 6, .23)])['update'], 1)
        with self.assertRaises(ValueError):
            BC.choose([row(1)])
        for k in ('E1', 'P1', 'depth', 'cost_per_engaged'):
            for sign in (-1, 1):
                for delta, expected in [(.02, True), (.0201, False)]:
                    x = row(); x[k] *= 1 + sign * delta
                    self.assertEqual(bool(BC.gate_checks(x, row())[k]), expected)

    def test_actor_scale_preserves_order(self):
        a = LN.Learners('v1_IPPO', 0, 'cpu', DummyEncoder()).actors[0]
        x = torch.randn(16, D); x[:, -1] = 1
        before = LN.logits(a, x).detach(); BC.soften(a); after = LN.logits(a, x).detach()
        torch.testing.assert_close(after, .125 * before, rtol=1e-5, atol=1e-7)
        self.assertTrue(torch.equal(before.argmax(1), after.argmax(1)))

    def test_bc_labels_reconstruct_and_reject_corruption(self):
        env, _ = network(); xs = []; ys = []
        while not env.done:
            x = env.local(); y = BC.teach(x, env.scorer)
            for i in range(A):
                changed = x.copy(); changed[np.arange(A) != i] = 0
                self.assertEqual(BC.teach(changed, env.scorer)[i], y[i])      # each honeypot reads only its row
            xs.append(x); ys.append(y); env.step(y)
        x, y = np.stack(xs), np.stack(ys)
        BC.validate_samples(x, y, env.scorer)
        y[0, 0] = (y[0, 0] + 1) % 6
        with self.assertRaises(RuntimeError):
            BC.validate_samples(x, y, env.scorer)

    def test_label_copies_change_only_technique_sets_and_follow_the_protocol(self):
        env, _ = network(); xs = []
        while not env.done:
            x = env.local(); xs.append(x); env.step(BC.teach(x, env.scorer))
        x = np.stack(xs); x[0, 0, E.O_MYCOMP] = 1.
        xa, ya = BC.label_copies(x, env.scorer, 3)
        holds = (x[:, :, E.O_MYCOMP] > 0).any(1)
        per = [CFG['bc']['label_copies']['trap' if h else 'other'] for h in holds]
        self.assertEqual(len(xa), sum(per))
        src = np.repeat(np.arange(len(x)), per)
        tech = slice(E.O_TECH, E.O_TECH + E.NT)
        rest = np.ones(xa.shape[-1], bool); rest[tech] = False
        np.testing.assert_array_equal(xa[..., rest], x[src][..., rest])                   # only technique sets change
        np.testing.assert_array_equal((xa[..., tech] > 0).sum(-1), (x[src][..., tech] > 0).sum(-1))   # same sizes
        self.assertTrue(set(np.unique(xa[..., tech])) <= {0., 1.})
        BC.validate_samples(xa, ya, env.scorer)                                            # protocol labels
        xb, yb = BC.label_copies(x, env.scorer, 3)
        np.testing.assert_array_equal(xa, xb); np.testing.assert_array_equal(ya, yb)       # deterministic per seed
        self.assertFalse(np.array_equal(BC.label_copies(x, env.scorer, 4)[0], xa))

    def test_ppo_update_freezes_actor_in_warmup_and_counts_cf_branches(self):
        old = dict(HP); HP.update(ppo_epochs=1, n_minibatch=1)
        try:
            for arm in CFG['arms']:
                e, b = network(); n = LN.Learners(arm, 0, 'cpu', e.bank.model)
                anchor = __import__('copy').deepcopy(n.actors[0]).eval().requires_grad_(False)
                class Fixed:
                    def next(inner): return b
                data, commands, branches = LN.collect(n, [e], Fixed(), 4)
                before = {k: v.clone() for k, v in n.actors[0].state_dict().items()}
                res = LN.update(n, data, anchor, 0, 128)
                self.assertFalse(res['actor_trained'])
                self.assertTrue(all(torch.equal(v, n.actors[0].state_dict()[k]) for k, v in before.items()))
                res = LN.update(n, data, anchor, CFG['bc']['warmup'], 128)
                self.assertTrue(res['actor_trained'])
                self.assertEqual(branches, 16 if arm.endswith('_CF') else 0)
        finally:
            HP.clear(); HP.update(old)


class Guards(unittest.TestCase):
    def test_encoder_records_are_refused_unless_protocol(self):
        good = dict(test_used=False, update_cap=C.cells.R.ENCODER_BUDGET[C.ARCH], fold='S3', seed=10, arch=C.ARCH,
                    source='trained by registry.adopt')
        C.check_encoder_record(good, 'S3', 10)
        for change in (dict(test_used=True), dict(update_cap=1), dict(fold='S2'), dict(seed=11), dict(arch='gru'),
                       dict(source='SMOKE run')):
            with self.assertRaises(RuntimeError):
                C.check_encoder_record(dict(good, **change), 'S3', 10)

    def test_test_split_stays_closed(self):
        import run_rn
        self.assertIsNone(C.FROZEN_CRITERIA_SHA)
        for opened in (False, True):
            with self.assertRaises(RuntimeError):
                C.test_runs('S3', opened)
            with self.assertRaises(RuntimeError):
                bundles('S3', 10, 1, split='test', opened=opened)
            with self.assertRaises(RuntimeError):
                run_rn.opentest('cpu', opened)
        with self.assertRaises(ValueError):
            C.runs('S3', 'test')

    def test_preview_config_cannot_touch_the_study_folders(self):
        import json, os, subprocess, sys
        with tempfile.TemporaryDirectory() as td:
            for bad in (dict(results_dir='results'), dict(results_dir='results_v11'), dict(encoder_dir='role_network_full'), dict(preview=False)):
                cfg = json.loads((C.HERE / 'preview.json').read_text()); cfg.update(bad)
                path = Path(td) / 'bad.json'; path.write_text(json.dumps(cfg))
                r = subprocess.run([sys.executable, '-c', 'import rn_common'], cwd=C.HERE, capture_output=True, text=True,
                                   env=dict(os.environ, RN_CONFIG=str(path)))
                self.assertNotEqual(r.returncode, 0); self.assertIn('preview config', r.stderr)

    def test_rules_and_learners_play_the_same_streams(self):
        import rn_rules as RR
        bank = Bank(DummyEncoder()); bs = bundles('S6', 11, 1)[:6]
        net = LN.Learners('v1_IPPO', 11, 'cpu', bank.model)
        a, b = RR.play(bank, bs, 'protocol'), LN.evaluate(net, bank, bs)
        self.assertEqual([(r['runs'], r['offsets']) for r in a], [(r['runs'], r['offsets']) for r in b])
        self.assertEqual(len(a), len(bs))


class ReportOnSyntheticCells(unittest.TestCase):
    def test_contrasts_tables_and_levels(self):
        rng = np.random.default_rng(1)
        def summ(level):
            return {m: float(v) for m, v in dict(E1=level + rng.normal(0, .1), P1=.1 + level / 50 + rng.normal(0, .005),
                    depth=1 + level / 2 + rng.normal(0, .05), cost_per_engaged=.6 - level / 20 + rng.normal(0, .01),
                    cost=3., exposure=.5, joint_protection=.2, handoffs=.5, collection_commands=1., dead_ends=.2,
                    failed_exposures=.1).items()}
        level = {CFG['primary_arm']: 4., 'protocol': 1., 'local_greedy': 2., 'v1_IPPO': 2.5, 'v1_IPPO_CF': 3.9,
                 'v1_MAPPO': 2.4}
        cells = {}
        for a, f, s in plan():
            ev = {n: summ(level.get(a, 3.)) for n, _ in TR.EVALS}
            cells[(a, f, s)] = dict(summary=ev['rows'], evaluations=ev, controls={
                'initial': {'summary': summ(1.)}, 'final': {'summary': summ(level.get(a, 3.))}})
        rules = {f'{f}/s{s}/{k}': {'summary': summ(level.get(k, 1.5))} for f, s in pairs()
                 for k in ('protocol', 'local_greedy', 'no_handoffs', 'protocol@stealthy_attacker')}
        per = RP.per_unit(cells, rules)
        self.assertIn(f"{CFG['primary_arm']}:stress_stealthy_attacker", per); self.assertIn('protocol@stealthy_attacker', per)
        out, lines = RP.contrast_section(per)
        self.assertEqual(len(out), len(RP.CONTRASTS))
        c1 = out[RP.CONTRASTS[0][0]]
        self.assertTrue(c1['passed_all'], c1)
        self.assertFalse(out[RP.CONTRASTS[3][0]]['passed_all'])      # 4.0 vs 3.9 with noise: not every check
        self.assertTrue(any('YES' in x for x in lines))
        t = RP.table_levels(per, [CFG['primary_arm'], 'protocol'])
        self.assertEqual(len(t), 4); self.assertIn('±', t[2])
        self.assertEqual(len(RP.table_by_fold(per, ['protocol'], 'E1')), 3)


class TinyEndToEnd(unittest.TestCase):
    """clone -> train -> verify(rerun) and interrupted/resumed equality, CPU, stand-in encoder, tiny budget."""
    def test_tiny_cells_and_report_functions(self):
        enc = DummyEncoder(); rec = dict(checkpoint_sha256='stand-in', checkpoint='stand-in')
        fake = lambda f, s: (enc, rec)
        old = (dict(CFG), dict(HP), dict(BC.SPEC))
        BC.SPEC.update(episodes=2, epochs=2, warmup=1, release_fraction=.75)
        CFG.update(ticks=16, n_envs=2, rollout=4, select_repeats=1, report_repeats=1)
        HP.update(n_envs=2, rollout_len=4, ppo_epochs=1, n_evals=2)
        BC.identity.cache_clear()
        try:
            with patch.object(BC, 'encoder', fake), patch.object(TR, 'encoder', fake), patch.object(RP, 'encoder', fake), \
                    tempfile.TemporaryDirectory() as td:
                root = Path(td); f, s = 'S3', 10
                BC.clone_pair(f, s, 'cpu', root / 'whole')
                import shutil
                shutil.copytree(root / 'whole' / 'bc', root / 'resumed' / 'bc')
                cells = {}
                for arm in ('v1_MAPPO_CF', 'v1_IPPO'):
                    TR.train_cell(arm, f, s, 'cpu', root=root / 'whole')
                    r = TR.verify_cell(arm, f, s, 'cpu', root=root / 'whole', rerun=True)
                    with self.assertRaises(TR.Interrupted):
                        TR.train_cell(arm, f, s, 'cpu', root=root / 'resumed', stop_after_update=1)
                    TR.train_cell(arm, f, s, 'cpu', root=root / 'resumed')
                    rr = TR.verify_cell(arm, f, s, 'cpu', root=root / 'resumed', rerun=True)
                    self.assertEqual((r['curve'], r['evaluations']), (rr['curve'], rr['evaluations']))
                    self.assertEqual(set(r['evaluations']), {n for n, _ in TR.EVALS})
                    self.assertEqual(r['counterfactual_steps'], 16 * A if arm.endswith('_CF') else 0)
                    cells[(arm, f, s)] = r
                    # a corrupted evaluation file is caught
                    p = C.dest(arm, f, s, root / 'whole') / 'muted.json.gz'
                    p.write_bytes(p.read_bytes() + b'x')
                    with self.assertRaises(RuntimeError):
                        TR.verify_cell(arm, f, s, 'cpu', root=root / 'whole')
                causes, examples = RP.failure_analysis(cells, 'v1_MAPPO_CF', root=root / 'resumed')
                n_eligible = sum(st['eligible'] for row in json.loads(__import__('gzip').decompress(
                    (C.dest('v1_MAPPO_CF', f, s, root / 'resumed') / 'rows.json.gz').read_bytes())) for st in row['streams'])
                self.assertEqual(sum(causes.values()), n_eligible)
                imp, timelines = RP.explain(cells, 'cpu', 'v1_MAPPO_CF', root=root / 'resumed')
                self.assertIn('incoming warning', imp); self.assertIn(f, timelines)
                self.assertTrue(all(0 <= v['greedy_action_changed'] <= 1 for v in imp.values()))
        finally:
            CFG.clear(); CFG.update(old[0]); HP.clear(); HP.update(old[1]); BC.SPEC.clear(); BC.SPEC.update(old[2])
            BC.identity.cache_clear()


if __name__ == '__main__':
    unittest.main()
