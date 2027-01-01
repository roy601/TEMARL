import copy
from dataclasses import replace
import unittest
from unittest.mock import patch
import numpy as np
import torch
from common import C, CFG, A, H, E, ARCHS, inventory, fold, runs, plan, bundles, Source, aggregate, RuleBank, HP
from world import environment, D, BASE_D, LOCAL, CENTRAL, Parent, bank_of
from learning import Learners, collect, update, update_agent, seed_all
from evaluation import evaluate, COST_GROUPS


class DiagnosticTests(unittest.TestCase):
    def test_checkpoint_comparison_is_exact_and_device_independent(self):
        from train import exact_weights_equal
        x = torch.tensor([1., 2.])
        self.assertTrue(exact_weights_equal(x, x.clone()))
        self.assertFalse(exact_weights_equal(x, x + .001))
        if torch.cuda.is_available():
            self.assertTrue(exact_weights_equal(x.cuda(), x))
            self.assertFalse(exact_weights_equal(x.cuda(), x + .001))

    def test_smoke_only_manifest_upgrade_preserves_old_launch_and_refuses_cells(self):
        import tempfile
        from pathlib import Path
        import run_diagnostic as runner
        with tempfile.TemporaryDirectory() as temp, patch.object(runner, 'OUT', Path(temp)), patch.object(runner, 'manifest', lambda: {'identity': 'new'}):
            root = Path(temp)
            C.write(root / 'MANIFEST.json', {'identity': 'old'})
            C.write(root / 'smoke.json', {'passed': False})
            runner.prepare()
            self.assertEqual(C.read(root / 'MANIFEST.json'), {'identity': 'new'})
            archived = list((root / 'pretraining_history').glob('*/smoke.json'))
            self.assertEqual(len(archived), 1)
            self.assertFalse(C.read(archived[0])['passed'])
            (root / 'cells').mkdir()
            with patch.object(runner, 'manifest', lambda: {'identity': 'another'}):
                with self.assertRaises(RuntimeError):
                    runner.prepare()

    @classmethod
    def setUpClass(cls):
        C.setup()

    def env(self):
        e = environment(RuleBank()); e.reset(bundles('3', 10)[0]); return e

    def test_all_34_runs_seven_disjoint_splits_and_168_cells(self):
        _, groups = inventory()
        self.assertEqual(sum(map(len, groups.values())), 34)
        self.assertEqual(len(plan()), 168)
        self.assertEqual(len(set(plan())), 168)
        seen = set()
        for s in CFG['scenarios']:
            f = fold(s); tr, va, te = [set(f[k + '_runs']) for k in ('train', 'val', 'test')]
            self.assertFalse(tr & va or tr & te or va & te)
            self.assertEqual(te, set(groups[s])); seen |= te
            stripped = fold(s, True)
            self.assertEqual(stripped['test_runs'], [])
            self.assertFalse({x['run'] for x in stripped['_steps']} & te)
        self.assertEqual(seen, {x for g in groups.values() for x in g})

    def test_all_focal_runs_covered_and_two_streams_start_together(self):
        for s in CFG['scenarios']:
            bs = bundles(s, 10)
            self.assertEqual({b[0][0].run_id for b in bs}, set(fold(s)['test_runs']))
            self.assertTrue(all(offset == (0, 0) and len({x.run_id for x in specs}) == 2 for specs, offset in bs))
            self.assertTrue(all(b[0][1].run_id in fold(s)['val_runs'] for b in bs))

    def test_training_source_cannot_sample_report_or_validation(self):
        source = Source('4', 10)
        banned = set(fold('4')['val_runs'] + fold('4')['test_runs'])
        for _ in range(50):
            b = source.next(); self.assertFalse({x.run_id for x in b[0]} & banned)

    def test_encoders_cannot_see_report_windows(self):
        for s in CFG['scenarios']:
            d = C.cells.data.fold_data(fold(s, True))
            self.assertEqual(len(d['test_inputs'][0]), 0)
            self.assertGreater(len(d['train'][0]), 0)
            self.assertGreater(len(d['val'][0]), 0)

    def test_local_critic_exact_actor_input_and_central_contains_it(self):
        e = self.env(); x = e.local()
        np.testing.assert_array_equal(e.critic_inputs(False), x)
        np.testing.assert_array_equal(e.critic_inputs(True)[:, -D:], x)
        self.assertEqual(e.critic_inputs(True).shape, (A, CENTRAL))

    def test_other_zone_history_and_hidden_target_do_not_leak_locally(self):
        e = self.env(); before = e.local()[0].copy(); global_before = e.critic_inputs(True)[0].copy()
        e.labels[1, 0] = 1; e.logs[1] = {'other': [(0, 1)]}
        e.ss[0].burned = True; e.ss[0].objective = True
        e.ss[0].spec = copy.copy(e.ss[0].spec)
        e.ss[0].spec.target = (e.ss[0].spec.target + 1) % E.N_POS
        np.testing.assert_array_equal(e.local()[0], before)
        np.testing.assert_array_equal(e.critic_inputs(False)[0], before)
        self.assertFalse(np.array_equal(e.critic_inputs(True)[0], global_before))

    def test_future_command_goal_and_draw_do_not_change_local_inputs(self):
        e = self.env(); before = e.local().copy()
        for stream in e.ss:
            stream.spec = copy.deepcopy(stream.spec)
            stream.spec.commands = tuple((0,) for _ in stream.spec.commands)
            stream.spec.goal_cmd = np.logical_not(stream.spec.goal_cmd)
            stream.spec.u[:] = .123
        np.testing.assert_array_equal(e.local(), before)

    def test_ack_only_visible_at_endpoints(self):
        e = self.env(); before = e.local()
        e.leases['fixture'] = dict(source=0, dest=2, role=1, until=6)
        after = e.local()
        np.testing.assert_array_equal(after[[1, 3]], before[[1, 3]])
        self.assertEqual(after[0, BASE_D], 1)
        self.assertEqual(after[2, BASE_D + 2], 1)
        e.messages = False
        np.testing.assert_array_equal(e.local()[:, BASE_D:BASE_D + 6], np.zeros((A, 6)))

    def test_nohistory_ignores_embedding(self):
        net = Learners('independent_IPPO', 10, 'cpu', None, history=False)
        x = self.env().local()[None]
        with torch.no_grad():
            before = net.actors[0](net.tensor(x[:, 0]))
            x[:, :, LOCAL:LOCAL + H] = 100
            after = net.actors[0](net.tensor(x[:, 0]))
        torch.testing.assert_close(before, after, rtol=0, atol=0)

    def test_initial_actors_match_but_ippo_storage_does_not(self):
        ma = Learners('MAPPO_CF', 10, 'cpu', None, history=False)
        ip = Learners('independent_IPPO', 10, 'cpu', None, history=False)
        x = self.env().local()[None]
        np.testing.assert_array_equal(ma.actions(x, True)[0], ip.actions(x, True)[0])
        for i in range(A):
            for k, v in ma.actors[0].state_dict().items():
                torch.testing.assert_close(v, ip.actors[i].state_dict()[k], rtol=0, atol=0)
        self.assertEqual(len({next(a.parameters()).data_ptr() for a in ip.actors}), 4)
        self.assertEqual(len({next(a.parameters()).data_ptr() for a in ip.critics}), 4)
        self.assertEqual(len({id(n) for n in ip.norms}), 4)
        self.assertEqual(len({id(o) for o in ip.oa + ip.oc}), 8)

    def test_other_agent_observation_cannot_change_ippo_action_or_value(self):
        net = Learners('independent_IPPO', 10, 'cpu', None, history=False)
        x = self.env().local()[None]; action, lp = net.actions(x, True); val = net.values(x)
        x[:, 1:] += 99
        aa, ll = net.actions(x, True)
        np.testing.assert_array_equal(lp[:, 0], ll[:, 0])
        np.testing.assert_array_equal(val[:, 0], net.values(x)[:, 0])

    def test_single_agent_update_preserves_other_weights_norms_and_optimizers(self):
        net = Learners('independent_IPPO', 10, 'cpu', None, history=False)
        e = self.env(); x = np.repeat(e.local()[0][None], 8, 0)
        saved = copy.deepcopy(net.state()); other_opt = copy.deepcopy(net.oa[1].state_dict())
        update_agent(net, 0, x, x, np.zeros(8, int), np.full(8, -np.log(6)), np.zeros(8), np.arange(8), np.arange(8))
        for part in ('actors', 'critics'):
            for k, v in saved[part].items():
                if not k.startswith('0.'):
                    torch.testing.assert_close(v, net.state()[part][k], rtol=0, atol=0)
        self.assertEqual(net.norms[1].debias, 0)
        self.assertGreater(net.norms[0].debias, 0)
        self.assertEqual(other_opt, net.oa[1].state_dict())

    def test_independent_update_statistics_do_not_pool_agent_values(self):
        net = Learners('independent_IPPO', 10, 'cpu', None, history=False)
        source = Source('3', 10); e = environment(RuleBank()); e.reset(source.next())
        b, _, branches = collect(net, [e], source, 4)
        self.assertEqual(branches, 0)
        b['v'][:, :, 1:] += 500
        original = copy.deepcopy(net)
        b2 = copy.deepcopy(b); b2['v'][:, :, 1:] += 5000
        update(net, b); update(original, b2)
        for k, v in net.actors[0].state_dict().items():
            torch.testing.assert_close(v, original.actors[0].state_dict()[k], rtol=0, atol=0)
        self.assertEqual(net.norms[0].stats(), original.norms[0].stats())

    def test_cf_branches_use_clones_and_never_run_for_ippo(self):
        source = Source('3', 10); e = environment(RuleBank()); e.reset(source.next())
        net = Learners('independent_IPPO', 10, 'cpu', None, history=False)
        with patch.object(type(e), 'clone', side_effect=AssertionError('IPPO must never branch')):
            b, _, n = collect(net, [e], source, 2)
        self.assertEqual(n, 0); self.assertTrue((b['cf'] == 0).all())
        e = self.env(); sibling = e.clone(); draws = [s.spec.u.copy() for s in e.ss]
        sibling.step([1, 1, 1, 1])
        self.assertEqual(e.tick, 0); self.assertEqual(e.trace, [])
        for stream, old in zip(e.ss, draws):
            np.testing.assert_array_equal(stream.spec.u, old)
        ma = Learners('MAPPO_CF', 10, 'cpu', None, history=False)
        _, _, n = collect(ma, [e], source, 2)
        self.assertEqual(n, 2 * A)

    def test_terminal_gae_does_not_bootstrap_next_episode(self):
        v = np.ones((2, 1, 4), np.float32) * 2
        adv, ret = C.M.compute_gae(np.array([[3.], [4.]]), np.ones((2, 1)), v, np.ones((1, 4)) * 999, .99, .95)
        np.testing.assert_array_equal(ret[:, 0, 0], [3, 4])

    def test_parent_physics_exact_and_k_bound(self):
        b = bundles('3', 10)[0]
        old, new = Parent(RuleBank()), environment(RuleBank())
        old.reset(b); new.reset(b)
        rng = np.random.default_rng(199)
        while not old.done:
            a = rng.integers(0, 6, A)
            old.step(a); new.step(a)
            C.assert_same(old.trace[-1], new.trace[-1], 'unchanged physics')
            self.assertLessEqual(sum(x in (2, 5) for x in new.last), C.CFG['k'])
        C.assert_same(old.summary(), new.summary())

    def test_cost_reconciles_and_select_report_draws_separate(self):
        rows = evaluate(None, RuleBank(), bundles('4', 10), rule='protocol')
        for row in rows:
            self.assertAlmostEqual(sum(row['diagnostics']['cost'].get(k, 0) for k in COST_GROUPS), row['cost'])
        select_specs = {s.run_id: s for b in bundles('4', 10, 'select') for s in b[0]}
        report_specs = {s.run_id: s for b in bundles('4', 10) for s in b[0]}
        for key in select_specs.keys() & report_specs.keys():
            self.assertFalse(np.array_equal(select_specs[key].u, report_specs[key].u))

    def test_ineligible_target_p1_is_na_not_zero(self):
        rows = evaluate(None, RuleBank(), bundles('4', 10), rule='fixed_1')
        focal = aggregate(rows, set(fold('4')['test_runs']))
        self.assertEqual(focal['eligible'], 0)
        self.assertIsNone(focal['P1'])

    def test_focal_metrics_exclude_companion_but_cost_is_joint(self):
        rows = [dict(streams=[dict(run='focal', engaged=2, depth=3, burned=False, eligible=True, protected=False),
                              dict(run='companion', engaged=10, depth=8, burned=True, eligible=True, protected=True)],
                     cost=6., joint_protection=0., denials=1, handoffs=2)]
        result = aggregate(rows, {'focal'})
        self.assertEqual((result['E1'], result['depth'], result['P1'], result['exposure']), (2., 3., 0., 0.))
        self.assertEqual(result['cost'], 6.)
        self.assertEqual(result['cost_per_engaged'], .5)

    def test_all_scenarios_and_rule_controls_complete_with_cost_accounting(self):
        for s in CFG['scenarios']:
            for rule in CFG['rule_controls']:
                rows = evaluate(None, RuleBank(), bundles(s, 10, repeats=1), rule=rule)
                self.assertEqual(set(aggregate(rows, set(fold(s)['test_runs']))['runs']), set(fold(s)['test_runs']))
                self.assertTrue(all(row['offsets'] == [0, 0] for row in rows))


if __name__ == '__main__':
    unittest.main()
