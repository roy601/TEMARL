import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import run_diagnosis as Q

class DiagnosisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Q.C.setup();cls.bs=Q.C.bundles('S6',10,Q.C.CFG['select_repeats'])
        cls.saved={m:Q.R.load_rows(Q.PARENT/'rows'/'S6'/'s10'/(m+'.json.gz')) for m in Q.METHODS}

    def test_exact_parent_and_accounting(self):
        for method in Q.METHODS:
            result=Q.replay(self.bs[0],self.saved[method][0],method)
            self.assertAlmostEqual(sum(result['cost'].get(g,0) for g in Q.COST_GROUPS),result['outcome']['cost'])
            counts=result['counts']
            self.assertEqual(sum(counts.get('exposure_'+p,0) for p in ('production','trap','collection')),round(2*result['outcome']['exposure']))
            self.assertEqual(sum(counts.get('collector_miss_'+p,0) for p in ('response_limited','even_best_score','other')),counts.get('collector_misses',0))
            self.assertEqual(sum(v for k,v in counts.items() if k.startswith('loss_')),result['outcome']['eligible']-result['outcome']['protected'])

    def test_modified_trace_is_rejected(self):
        saved=copy.deepcopy(self.saved['protocol'][0]);saved['cost']+=.01
        with self.assertRaises(RuntimeError):Q.replay(self.bs[0],saved,'protocol')

    def test_changed_draws_rejected(self):
        import dataclasses
        b=self.bs[0];s=b[0][0];u=s.u.copy();u[Q.C.E.U_ENGAGE,:]=1
        changed=((dataclasses.replace(s,u=u),b[0][1]),b[1])
        with self.assertRaises(RuntimeError):
            Q.assert_matched(dict(draws_sha256=Q.draw_hash(b)),dict(draws_sha256=Q.draw_hash(changed)))

    def test_repeat_is_exact(self):
        a=Q.replay(self.bs[0],self.saved['protocol'][0],'protocol')
        Q.C.assert_same(a,Q.replay(self.bs[0],self.saved['protocol'][0],'protocol'),'repeat')

    def test_full_cell_run_verify_report_and_corruption(self):
        with tempfile.TemporaryDirectory() as td,patch.object(Q,'OUT',Path(td)),patch.object(Q.C,'pairs',lambda:[('S6',10)]):
            Q.run();Q.run(True);Q.report()
            self.assertTrue(Q.C.read(Path(td)/'VERIFY.json')['passed'])
            self.assertTrue((Path(td)/'SUMMARY.md').exists())
            p=Path(td)/'cells/S6/s10.json.gz';p.write_bytes(p.read_bytes()+b'changed')
            with self.assertRaises(RuntimeError):Q.report()

    def test_report_needs_verification(self):
        with tempfile.TemporaryDirectory() as td,patch.object(Q,'OUT',Path(td)):
            with self.assertRaises((RuntimeError,FileNotFoundError)):Q.report()

if __name__=='__main__':unittest.main()
