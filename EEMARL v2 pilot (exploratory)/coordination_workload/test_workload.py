import copy,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import run_workload as P
class WorkloadTests(unittest.TestCase):
 def test_known_geometry_and_symmetric_offsets(self):
  a=SimpleNamespace(horizon=6,positions=np.full(6,1));b=SimpleNamespace(horizon=6,positions=np.full(6,2))
  self.assertEqual(P.geometry(a,b,(0,0))['different_defended_ticks'],6)
  self.assertEqual(P.stress(a,b)[0],(0,0))
  b.positions[:]=1;self.assertIsNone(P.stress(a,b))
  self.assertEqual(P.geometry(a,b,(0,2)),P.geometry(b,a,(2,0)))
 def test_selector_ignores_goal_uniforms_and_commands(self):
  a=SimpleNamespace(horizon=6,positions=np.full(6,1),goal_cmd=[False]*6,u=0,commands=[1]*6)
  b=SimpleNamespace(horizon=6,positions=np.full(6,2),goal_cmd=[False]*6,u=0,commands=[1]*6)
  before=P.stress(a,b);a.goal_cmd=[True]*6;a.u=100;a.commands=[99]*6
  self.assertEqual(before,P.stress(a,b))
 def test_slot_only_control_changes_only_winner_and_keeps_raw_demands(self):
  view=dict(tick=0,k=1,partner_capacity=1)
  W={0:dict(high=True,hi=2,cheap=1,margin=.1,goal=False),1:dict(high=True,hi=5,cheap=4,margin=.9,goal=False)}
  np.testing.assert_array_equal(P.actions(view,W,'independent'),[2,5,0,0])
  np.testing.assert_array_equal(P.actions(view,W,'slot_priority'),[0,5,0,0])
  np.testing.assert_array_equal(P.actions(view,W,'slot_cheap'),[1,5,0,0])
  self.assertEqual(sum(w['high'] for w in W.values()),2)
 def test_public_information_pure_and_independent_locality(self):
  view={'tick':0,'k':1,'partner_capacity':1,'agents':[{'seen':[],'wired':[]} for _ in range(4)]}
  view['agents'][0]['seen']=[('a',(78,))]
  before=copy.deepcopy(view)
  a=P.actions(view,P.public_wants(view,lambda lab,a:float(a==2)),'independent')
  view['agents'][1]['seen']=[('hidden_peer',(44,))]
  b=P.actions(view,P.public_wants(view,lambda lab,a:float(a==5)),'independent')
  # With identical local payoff mapping, peer contents cannot change agent 0's request.
  c=P.actions(view,P.public_wants(view,lambda lab,a:float(a==2)),'independent')
  self.assertEqual(a[0],c[0]);self.assertEqual(before['agents'][0],view['agents'][0])
 def test_real_episode_replay_and_corruption(self):
  case={'key':dict(fold='S6',split='validation',run_a='1_autostart_localaccount',run_b='3_ssh_apt',profile='stress',offsets=[0,0],draw=0),'id':'fixture'}
  rec=P.compute(case);self.assertEqual(rec,P.compute(case))
  self.assertTrue(all(r['counters'].get('raw_high_wants',0)==0 for r in rec['rows'] if r['method']=='ordinary'))
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'case.json';rec.update(source=P.source(),rows_sha=P.C.paths.fingerprint(rec['rows']));P.C.paths.write_json(path,rec)
   self.assertTrue(P.valid(case,path));rec['rows'][0]['P1']=.987;P.C.paths.write_json(path,rec);self.assertFalse(P.valid(case,path))
 def test_no_false_verify_for_missing_case(self):
  with tempfile.TemporaryDirectory() as td:
   with self.assertRaises(RuntimeError):P.checked(Path(td),{'source':P.source(),'cases':[{'id':'missing','key':{}}]})
 def test_real_splits_and_small_end_to_end(self):
  # Same production planner but cap its output only in this test, never in the CLI.
  plan=P.make_plan();self.assertGreater(len(plan['cases']),0)
  for fid in P.protocol()['folds']:
   a=set(plan['audits'][fid+'/train']['runs']);b=set(plan['audits'][fid+'/validation']['runs']);self.assertFalse(a&b)
  c=plan['cases'][0];bundle=P.bundle_for(c)
  self.assertNotEqual(bundle.specs[0].run_id,bundle.specs[1].run_id)
  snapshot=[(s.commands,s.positions.copy(),s.goal_cmd.copy(),s.u.copy()) for s in bundle.specs]
  for m in P.METHODS:P.episode(bundle,m,P.PRIMARY)
  for sp,old in zip(bundle.specs,snapshot):
   self.assertEqual(sp.commands,old[0]);np.testing.assert_array_equal(sp.positions,old[1]);np.testing.assert_array_equal(sp.goal_cmd,old[2]);np.testing.assert_array_equal(sp.u,old[3])
if __name__=='__main__':unittest.main()
