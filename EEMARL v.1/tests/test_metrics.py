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
            with patch.object(report.AN,'completion_counts',return_value={}), patch.object(report,'encoder_missing',return_value=[]), patch.object(report,'build_results',side_effect=RuntimeError('simulated report error')):
                with self.assertRaises(RuntimeError): report.open_test(out)
            self.assertFalse((out/'OPENED/OPENED.json').exists())


class Varying:
    """Deterministic joint actions that produce lures, chains, budget denials and response changes."""
    def __call__(self, env):
        return np.array([(3,5,2,4),(3,5,2,4),(2,5,2,5),(3,5,2,4),(0,1,4,2)][env.t%5])


class TraceIntegrity(unittest.TestCase):
    """Fix 2026-12-06: a trace edited in any field that a metric reads must fail replay_check."""
    @classmethod
    def setUpClass(cls):
        cls.specs=H.specs(H.P.runs(H.fold0(),'train')[:6],11,2)   # integrity test only; no metric is reported
        cls.rows,cls.tr=evaluate(None,cls.specs,None,H.cfg(),policy=Varying(),trace=True,
            labels=[{'repeat':i} for i in range(len(cls.specs))],header={'k_capacity':2,'rules':PRIMARY.to_dict()})
    def bad(self):
        return {k:(v.copy() if isinstance(v,np.ndarray) else v) for k,v in self.tr.items()}
    def assert_detected(self,bad):
        with self.assertRaises(AssertionError): T.replay_check(bad,self.specs,H.cfg(),PRIMARY)
    def test_fixture_has_the_events_it_tests(self):
        for k in ('lure','chain','denied','engaged'): self.assertGreater(int(np.asarray(self.tr[k]).sum()),0,k)
    def test_replay_reproduces_every_step(self):
        self.assertEqual(T.replay_check(self.tr,self.specs,H.cfg(),PRIMARY),len(self.tr['t']))
    def test_missing_entire_episode_is_detected(self):
        b=self.bad()
        cut=int(np.flatnonzero(b['ep']==len(self.specs)-1)[0])
        for key in list(T.STEP_SCALARS)+list(T.STEP_VECTORS)+['eligible']:
            b[key]=b[key][:cut]
        b['lab']=b['lab'][:b['lab_ptr'][cut]]
        b['lab_ptr']=b['lab_ptr'][:cut+1]
        # Also remove episode metadata: this formerly looked self-consistent.
        for key in T.EPISODE_FIELDS: b[key]=b[key][:-1]
        self.assert_detected(b)
    def test_extra_or_malformed_trace_fields_are_rejected(self):
        for key in ('act','ep_length','lab_ptr'):
            b=self.bad(); b[key]=b[key][:-1]; self.assert_detected(b)
    def test_tampered_executed_action_is_detected(self):
        b=self.bad(); i=len(b['t'])//2; b['act'][i,0]=(int(b['act'][i,0])+1)%6; self.assert_detected(b)
    def test_tampered_proposed_action_is_detected(self):
        b=self.bad(); i=len(b['t'])//2; b['proposed'][i,2]=(int(b['proposed'][i,2])+1)%6; self.assert_detected(b)
    def test_tampered_event_fields_are_detected(self):
        for key in ('engaged','chain','denied','objective','lure','dead_end','r_cost'):
            b=self.bad(); i=int(np.flatnonzero(np.asarray(b['denied'])>0)[0]) if key=='denied' else len(b['t'])//3
            b[key][i]=(b[key][i]+1) if key in ('denied','r_cost') else (not b[key][i])
            self.assert_detected(b)
    def test_tampered_episode_field_is_detected(self):
        b=self.bad(); b['ep_exposed'][0]=not b['ep_exposed'][0]; self.assert_detected(b)
    def test_tampered_derived_field_is_detected(self):
        b=self.bad(); b['eligible'][0]=not b['eligible'][0]; self.assert_detected(b)
    def test_saved_trace_round_trip(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'t.npz'; T.save(self.tr,p); back=T.load(p)
        self.assertEqual(back['header'],self.tr['header'])
        self.assertEqual(C.run_metrics(C.episode_counts(back)),C.run_metrics(C.episode_counts(self.tr)))
        self.assertEqual(T.replay_check(back,self.specs,H.cfg(),PRIMARY),len(self.tr['t']))


class TestOpening(unittest.TestCase):
    """Fix 2026-12-06: a crashed opening leaves a logged attempt and no published report; a later successful
    opening publishes report and marker together."""
    def setUp(self):
        from unittest.mock import patch
        from eemarl.comparisons import report
        self._p = [patch.object(report, 'encoder_missing', return_value=[]),
                   patch.object(report, 'encoder_test_results', return_value={})]
        for q in self._p: q.start()

    def tearDown(self):
        for q in self._p: q.stop()

    def test_incomplete_encoders_refuse_opening(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from eemarl.comparisons import report
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(report.AN,'completion_counts',return_value={}),                  patch.object(report,'encoder_missing',return_value=['allpos/F/s0']):
                with self.assertRaises(SystemExit): report.open_test(Path(tmp))
            self.assertFalse((Path(tmp)/'OPENING_INPUTS.json').exists())

    def test_crash_after_results_publishes_nothing_and_is_logged(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from eemarl.comparisons import report
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            with patch.object(report.AN,'completion_counts',return_value={}), \
                 patch.object(report,'build_results',return_value={'x':1}), \
                 patch.object(report,'render_results',side_effect=RuntimeError('render failed')):
                with self.assertRaises(RuntimeError): report.open_test(out)
            self.assertFalse((out/'OPENED').exists())
            self.assertEqual(len((out/'OPENING_ATTEMPTS.jsonl').read_text().splitlines()),1)
            with patch.object(report.AN,'completion_counts',return_value={}), \
                 patch.object(report,'build_results',return_value={'x':1}), \
                 patch.object(report,'render_results',return_value='report'):
                report.open_test(out)
            self.assertTrue((out/'OPENED'/'OPENED.json').exists())
            self.assertEqual((out/'OPENED'/'TEST_REPORT.md').read_text(),'report')
            self.assertFalse((out/'OPENED.tmp').exists())
            self.assertEqual(len((out/'OPENING_ATTEMPTS.jsonl').read_text().splitlines()),2)
            with self.assertRaises(SystemExit): report.open_test(out)          # never a second opening

    def test_retry_only_from_identical_sealed_inputs(self):
        """External review 2026-12-06: the first attempt pins the input hashes; a retry with different inputs is
        refused and publishes nothing; a retry with identical inputs rebuilds the report."""
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from eemarl.comparisons import report
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            same={'cells':[{'arm':'a','result_sha256':'1'}],'references':{},'files':{}}
            changed={'cells':[{'arm':'a','result_sha256':'2'}],'references':{},'files':{}}
            base=dict(completion_counts=patch.object(report.AN,'completion_counts',return_value={}),
                      build_results=patch.object(report,'build_results',return_value={'x':1}))
            with base['completion_counts'], base['build_results'], \
                 patch.object(report,'opening_inputs',return_value=same), \
                 patch.object(report,'render_results',side_effect=RuntimeError('crash')):
                with self.assertRaises(RuntimeError): report.open_test(out)
            pinned=H.paths.read_json(out/'OPENING_INPUTS.json')
            self.assertEqual(pinned['inputs'],same)
            with patch.object(report.AN,'completion_counts',return_value={}), \
                 patch.object(report,'build_results',return_value={'x':1}), \
                 patch.object(report,'opening_inputs',return_value=changed), \
                 patch.object(report,'render_results',return_value='report'):
                with self.assertRaises(SystemExit): report.open_test(out)
            self.assertFalse((out/'OPENED').exists())
            self.assertEqual(H.paths.read_json(out/'OPENING_INPUTS.json'),pinned)        # never replaced
            with patch.object(report.AN,'completion_counts',return_value={}), \
                 patch.object(report,'build_results',return_value={'x':1}), \
                 patch.object(report,'opening_inputs',return_value=same), \
                 patch.object(report,'render_results',return_value='report'):
                report.open_test(out)
            self.assertEqual(H.paths.read_json(out/'OPENED'/'OPENED.json')['inputs_sha256'],pinned['sha256'])

    def test_inputs_changing_during_the_build_publish_nothing(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from eemarl.comparisons import report
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            seq=iter([{'v':1},{'v':1},{'v':2}])          # pinned, recorded, then changed before publishing
            with patch.object(report.AN,'completion_counts',return_value={}), \
                 patch.object(report,'build_results',return_value={'x':1}), \
                 patch.object(report,'opening_inputs',side_effect=lambda o: next(seq)), \
                 patch.object(report,'render_results',return_value='report'):
                with self.assertRaises(RuntimeError): report.open_test(out)
            self.assertFalse((out/'OPENED').exists())
