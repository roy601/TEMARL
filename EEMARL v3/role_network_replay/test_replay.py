import copy,dataclasses,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import run_replay as Q

class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Q.C.setup()
        cls.rows=Q.R.load_rows(Q.PARENT/'audit_rows'/'S6'/'s10'/'protocol.json.gz')
        cls.bs=Q.C.bundles('S6',10,Q.C.CFG['select_repeats'])
        cls.index=next(i for i,r in enumerate(cls.rows) if Q.targets(r))

    def test_normal_and_branches_use_saved_states_and_draws(self):
        result=Q.episode(self.bs[self.index],self.rows[self.index])
        self.assertGreater(len(result['cases']),0)
        for case in result['cases']:
            self.assertEqual(case['draws_sha256'],result['draws_sha256'])
            self.assertEqual(case['normal'],result['normal'])
            self.assertNotEqual(case['response'],case['original'])
            self.assertIn('trace_sha256',case['changed'])
        Q.C.assert_same(result,Q.episode(self.bs[self.index],self.rows[self.index]),'repeated replay')

    def test_corrupt_parent_is_rejected_before_interventions(self):
        saved=copy.deepcopy(self.rows[self.index]);saved['cost']+=1
        with self.assertRaises(RuntimeError):Q.episode(self.bs[self.index],saved)

    def test_only_first_failure_per_stream_and_type(self):
        for row in self.rows:
            keys=[(t['kind'],t['run']) for t in Q.targets(row)]
            self.assertEqual(len(keys),len(set(keys)))
            for t in Q.targets(row):
                self.assertLessEqual(t['tick'],t.get('failure_tick',t['tick']))

    def test_draw_fingerprint_changes_on_draw_corruption(self):
        b=self.bs[0];s=b[0][0];u=s.u.copy();u[0,0]=1-u[0,0]
        altered=((dataclasses.replace(s,u=u),b[0][1]),b[1])
        self.assertNotEqual(Q.fingerprint(b),Q.fingerprint(altered))

    def test_reason_categories(self):
        e=Q.Network(Q.R.RuleBank());e.reset(self.bs[0]);e.ss[0].stage=2;e.ss[0].owner=3
        target=dict(run=e.ss[0].spec.run_id,dest=3,role=2)
        frame=dict(network=[],proposed=[0,0,0,5],executed=[0,0,0,5],ready=[False,False,False,True])
        self.assertEqual(Q.reason(e,frame,target),'receiver_already_occupied')
        frame['ready'][3]=False
        self.assertEqual(Q.reason(e,frame,target),'receiver_not_prepared')
        frame['executed'][3]=0
        self.assertEqual(Q.reason(e,frame,target),'receiver_budget_denied')
        frame['proposed'][3]=0
        self.assertEqual(Q.reason(e,frame,target),'receiver_wrong_service')
        frame['executed'][3]=5;frame['ready'][3]=True;e.ss[0].stage=0
        self.assertEqual(Q.reason(e,frame,target),'competing_arrival')
        frame['network']=[dict(run=target['run'],blocked=True,wait=0)]
        self.assertEqual(Q.reason(e,frame,target),'route_disconnected')
        frame['network'][0].update(blocked=False,wait=Q.C.CFG['request_ttl'])
        self.assertEqual(Q.reason(e,frame,target),'link_queue_expired')

    def test_run_verify_report_pipeline_and_corruption(self):
        with tempfile.TemporaryDirectory() as td,patch.object(Q,'OUT',Path(td)),patch.object(Q.C,'pairs',lambda:[('S6',10)]):
            Q.run();Q.run(True);Q.report()
            proof=Q.C.read(Path(td)/'VERIFY.json')
            self.assertTrue(proof['passed']);self.assertGreater(proof['branches'],0)
            self.assertTrue((Path(td)/'SUMMARY.md').exists())
            cell=Path(td)/'cells/S6/s10.json.gz';cell.write_bytes(cell.read_bytes()+b'corrupt')
            with self.assertRaises(RuntimeError):Q.report()

    def test_unverified_or_missing_results_cannot_report(self):
        with tempfile.TemporaryDirectory() as td,patch.object(Q,'OUT',Path(td)):
            with self.assertRaises((RuntimeError,FileNotFoundError)):Q.report()

if __name__=='__main__':unittest.main()
