import unittest
import numpy as np
import helpers as H
from eemarl.metrics import compute as C, trace as T
from eemarl.marl.evaluate import evaluate
from eemarl.envs.gate import B
from eemarl.envs.rules import PRIMARY

class ResponseMetrics(unittest.TestCase):
    def trace(self):
        specs=H.specs(H.P.runs(H.fold0(),'val'),11,2)
        rows,tr=evaluate(None,specs,None,H.cfg(),policy=B.FixedJointPolicy([2,5,2,5]),trace=True,
            header={'k_capacity':2,'rules':PRIMARY.to_dict()})
        return specs,rows,tr
    def test_trace_reconstructs_engagement_and_reward(self):
        specs,rows,tr=self.trace(); cs=C.episode_counts(tr)
        self.assertEqual(sum(c['engaged'] for c in cs),sum(r['dwell'] for r in rows))
        self.assertGreater(T.replay_check(tr,specs,H.cfg(),PRIMARY),0)
    def test_budget_and_cost_denominators(self):
        _,_,tr=self.trace(); cs=C.episode_counts(tr); m=C.run_metrics(cs)
        self.assertTrue(all(v<=1 for v in m['high_response_budget_use'].values()))
        self.assertTrue(all(v<=1.00001 for v in m['normalised_response_cost'].values()))
        self.assertTrue(all(c['denied']==2*c['length'] for c in cs))
    def test_no_placement_metrics_or_derived_fields(self):
        _,_,tr=self.trace()
        for k in ('coverage','n_realloc','category','anticipatory_engagement_share'):
            self.assertNotIn(k,tr); self.assertNotIn(k,C.METRICS)
    def test_target_observation_is_explicit(self):
        _,_,tr=self.trace()
        for c in C.episode_counts(tr):
            self.assertEqual(c['target_time'] is None, not c['target_observed'])
    def test_every_metric_recomputes(self):
        _,_,tr=self.trace(); m=C.run_metrics(C.episode_counts(tr))
        self.assertEqual(set(m),set(C.METRICS))


class IntegrityAndGrouping(unittest.TestCase):
    def test_repeated_validation_fold_does_not_increase_units(self):
        from eemarl.envs import gate
        f=gate.gate_fold(H.fold0(),H.cfg(),joints=[(0,0,0,0),(1,1,1,1)],repeats=1)
        a=gate.criteria([f]); b=gate.criteria([f,f])
        self.assertEqual(a['unique_validation_runs'],b['unique_validation_runs'])
        self.assertEqual(b['validation_slots'],2*a['validation_slots'])
        self.assertEqual(a['EG2_actions_change_outcomes'],b['EG2_actions_change_outcomes'])
    def test_report_failure_does_not_mark_open(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from eemarl.comparisons import report
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            with patch.object(report.AN,'completion_counts',return_value={}), patch.object(report,'build_results',side_effect=RuntimeError('simulated report error')):
                with self.assertRaises(RuntimeError): report.open_test(out)
            self.assertFalse((out/'OPENED/OPENED.json').exists())
