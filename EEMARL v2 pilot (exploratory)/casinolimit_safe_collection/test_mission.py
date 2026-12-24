from dataclasses import replace
import copy
import tempfile
from pathlib import Path
import unittest

from mission import Action, Config, Mission, episode


def runs(n=20):
    return [dict(id='fixture',commands=[dict(labels=['T'+str(i%4)]) for i in range(n)])]


class MissionTests(unittest.TestCase):
    def test_four_zones_and_no_global_or_future_observation(self):
        e=Mission(runs())
        a=copy.deepcopy(e.observe())
        e.runs[0]['commands'][-1]['labels']=['HIDDEN']
        e.streams[0]['exposed']=True
        self.assertEqual(a,e.observe())
        self.assertEqual(len(a),4)
        self.assertEqual(a[1]['sessions'],())
        self.assertNotIn('target',a[0])

    def test_hard_k_and_rotating_priority(self):
        e=Mission(runs())
        _,_,_,info=e.step([Action(2)]*4)
        self.assertEqual(info['executed'],[2,0,0,0])
        _,_,_,info=e.step([Action(2)]*4)
        self.assertEqual(info['executed'],[0,2,0,0])

    def test_real_handoff_and_containment(self):
        e=Mission(runs(),config=Config(safe_collection=False,engage=(0,0,1,1,1,1),exposure=0))
        _,_,_,r=e.step([Action(4),Action(2),Action(),Action()])
        self.assertEqual(r['rows'][0]['redirect'],'LAN')
        self.assertEqual(e.observe()[1]['sessions'][0]['stream'],0)
        e.step([Action(),Action(2),Action(),Action()])
        e.step([Action(),Action(2),Action(),Action()])
        self.assertTrue(e.done)
        self.assertEqual(e.summary()['synthetic_P1'],1)
        self.assertEqual(e.events[1]['zone'],'LAN')
        self.assertEqual([x['command_index'] for x in e.events],[0,1,2])
        self.assertTrue(e.events[1]['in_decoy'])

    def test_receiver_must_actually_get_grant(self):
        e=Mission(runs(),config=Config(engage=(0,0,1,1,1,1),exposure=0))
        e.step([Action(4),Action(2),Action(2),Action()])
        self.assertEqual(e.streams[0]['decoy'],1)
        e=Mission(runs(),config=Config(engage=(0,0,1,1,1,1),exposure=0))
        e.tick=2
        e.step([Action(4),Action(2),Action(2),Action()])
        self.assertIsNone(e.streams[0]['decoy'])

    def test_handoff_capacity_one(self):
        rs=runs()+[dict(id='other',commands=copy.deepcopy(runs()[0]['commands']))]
        e=Mission(rs,config=Config(engage=(0,0,1,1,1,1),exposure=0))
        e.step([Action(4),Action(2),Action(),Action()])
        self.assertEqual(sum(s['decoy'] is not None for s in e.streams),1)
        self.assertEqual(e.counts['capacity_blocks'],1)

    def test_delayed_messages_and_disable(self):
        e=Mission(runs())
        self.assertFalse(e.observe()[1]['inbox'])
        e.step([Action(send=(0,)),Action(),Action(),Action()])
        self.assertEqual(e.observe()[1]['inbox'],((0,0),))
        self.assertAlmostEqual(e.cost,.01)
        e=Mission(runs(),config=Config(messages=False))
        e.step([Action(send=(0,)),Action(),Action(),Action()])
        self.assertFalse(e.observe()[1]['inbox'])
        self.assertEqual(e.cost,0)

    def test_invalid_actions_are_atomic(self):
        e=Mission(runs())
        before=copy.deepcopy(e.__dict__)
        for a in ([Action(-1)]*4,[Action(),Action(send=(0,)),Action(),Action()], [Action(True)]*4):
            with self.assertRaises(ValueError):e.step(a)
            self.assertEqual(before,e.__dict__)

    def test_compromise_requires_four_prerequisites_and_target(self):
        e=Mission(runs(),config=Config(engage=(0,)*6,exposure=0))
        while not e.done:e.step([Action()]*4)
        self.assertEqual(e.summary()['compromise'],1)
        self.assertEqual(e.events[-1]['zone'],'Admin')
        self.assertEqual(sum(x['goal_reached'] for x in e.events),1)
        with self.assertRaises(RuntimeError):e.step([Action()]*4)

    def test_trace_end_exposure_are_not_protection(self):
        e=Mission(runs(),config=Config(engage=(1,)*6,exposure=0))
        while not e.done:e.step([Action()]*4)
        self.assertEqual(e.summary()['synthetic_P1'],0)
        self.assertEqual(e.summary()['unresolved'],1)
        e=Mission(runs(),config=Config(engage=(1,)*6,exposure=1))
        while not e.done:e.step([Action()]*4)
        self.assertEqual(e.summary()['synthetic_P1'],0)
        self.assertEqual(e.summary()['exposed'],1)

    def test_same_state_same_draw_and_input_not_mutated(self):
        r=runs(); old=copy.deepcopy(r)
        a=Mission(r,seed=15); b=Mission(r,seed=15)
        self.assertEqual(a.uniform(0,'engage'),b.uniform(0,'engage'))
        b.tick=7
        self.assertEqual(a.uniform(0,'engage'),b.uniform(0,'engage'))
        for mode in ('independent_local','independent_patrol','coordinated_messages'):
            self.assertEqual(episode(r,15,Config(),mode),episode(r,15,Config(),mode))
        self.assertEqual(old,r)

    def test_no_handoff_and_no_messages_controls(self):
        for cfg in (Config(messages=False),Config(handoffs=False)):
            s,_=episode(runs(),0,cfg,'coordinated_messages')
            self.assertAlmostEqual(s['synthetic_P1']+s['compromise']+s['unresolved'],1)
            if not cfg.handoffs:self.assertEqual(s['handoffs'],0)
        a,_=episode(runs(),0,Config(),'independent_local')
        b,_=episode(runs(),0,Config(messages=False),'coordinated_messages')
        self.assertEqual(a,b)

    def test_full_run_verifier_detects_corruption(self):
        import run_audit as R
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            R.execute(root,1,1)
            R.verify(root)
            summary=root/'SUMMARY.md'
            summary.write_bytes(summary.read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
            R.verify(root)  # Windows Git checkout line endings must remain verifiable
            import gzip,json
            with gzip.open(root/'rows.json.gz','rt') as f:rows=json.load(f)
            rows[0]['metrics']['E1']+=1
            with gzip.open(root/'rows.json.gz','wt') as f:json.dump(rows,f)
            with self.assertRaises(ValueError):R.verify(root)

    def test_bad_configs(self):
        for args in (dict(k=True),dict(exposure=float('nan')),dict(high_cost=-1),dict(containment_hits=4)):
            with self.assertRaises(ValueError):Config(**args)

    def test_command_order_same_zone_and_permutation(self):
        r=runs()+[dict(id='other',commands=copy.deepcopy(runs()[0]['commands']))]
        for mode in ('independent_local','independent_patrol','coordinated_messages'):
            a,rows=episode(r,41,Config(),mode)
            b,_=episode(list(reversed(r)),41,Config(),mode)
            self.assertEqual(a,b)
            for rid in ('fixture','other'):
                indices=[x['command_index'] for x in rows if x['run']==rid]
                self.assertEqual(indices,list(range(len(indices))))
            for tick in {x['tick'] for x in rows}:
                group=[x for x in rows if x['tick']==tick]
                for zone in {x['zone'] for x in group}:
                    self.assertEqual(len({x['executed'] for x in group if x['zone']==zone}),1)

    def test_disabled_handoff_cannot_redirect(self):
        e=Mission(runs(),config=Config(handoffs=False,engage=(0,0,1,1,1,1),exposure=0))
        _,_,_,r=e.step([Action(4),Action(2),Action(),Action()])
        self.assertIsNone(e.streams[0]['decoy'])
        self.assertIsNone(r['rows'][0]['redirect'])

    def test_lf_hash_portable_across_windows_checkouts(self):
        from run_audit import digest
        with tempfile.TemporaryDirectory() as temp:
            a,b=Path(temp)/'a',Path(temp)/'b'
            a.write_bytes(b'abc\ndef\n')
            b.write_bytes(b'abc\r\ndef\r\n')
            self.assertEqual(digest(a),digest(b))

    def test_isolated_collection_never_returns_to_production(self):
        e=Mission(runs(),config=Config(engage=(0,1,1,1,1,1),exposure=0))
        e.step([Action(4),Action(2),Action(),Action()])
        for _ in range(2):e.step([Action(),Action(2),Action(),Action()])
        self.assertEqual(e.streams[0]['status'],'collecting')
        stage=e.streams[0]['stage']
        while not e.done:e.step([Action()]*4)  # even total response failure cannot undo isolation
        self.assertEqual(e.streams[0]['stage'],stage)
        self.assertEqual(e.streams[0]['decoy'],1)
        self.assertFalse(any(r['goal_reached'] for r in e.events))
        self.assertEqual(e.summary()['synthetic_P1'],1)
        self.assertEqual(e.summary()['post_commands'],17)
        self.assertTrue(all(r['zone']=='LAN' for r in e.events if r['post_containment']))

    def test_collection_only_engages_remaining_distinct_recorded_commands(self):
        e=Mission(runs(),config=Config(engage=(0,1,1,1,1,1),exposure=0))
        e.step([Action(4),Action(2),Action(),Action()])
        while not e.done:e.step([Action(),Action(1),Action(),Action()])
        s=e.summary()
        self.assertEqual(s['E1'],20)
        self.assertEqual(s['pre_E1'],3)
        self.assertEqual(s['post_E1'],17)
        self.assertEqual(s['depth'],4)  # repeated technique sets counted once
        self.assertEqual([r['command_index'] for r in e.events],list(range(20)))
        self.assertEqual(s['E1'],s['pre_E1']+s['post_E1'])

    def test_collection_exposure_stops_interaction_but_retains_protection(self):
        e=Mission(runs(),config=Config(engage=(0,1,1,1,1,1),exposure=0))
        e.step([Action(4),Action(2),Action(),Action()])
        for _ in range(2):e.step([Action(),Action(2),Action(),Action()])
        e.cfg=replace(e.cfg,exposure=1)
        e.step([Action(),Action(1),Action(),Action()])
        self.assertTrue(e.done)
        self.assertEqual(e.summary()['synthetic_P1'],1)
        self.assertEqual(e.summary()['post_commands'],1)
        self.assertEqual(e.summary()['exposed'],1)

    def test_containment_on_last_command_has_no_extra_commands(self):
        e=Mission(runs(8),config=Config(engage=(0,1,1,1,1,1),exposure=0))
        e.streams[0].update(index=7,decoy=1,hits=1,ttl=2)
        e.step([Action(),Action(1),Action(),Action()])
        self.assertTrue(e.done)
        self.assertEqual(e.summary()['synthetic_P1'],1)
        self.assertEqual(e.summary()['post_commands'],0)

    def test_shared_k_and_actual_cost_apply_to_collection(self):
        e=Mission(runs(),config=Config(engage=(0,1,1,1,1,1),exposure=0))
        e.step([Action(4),Action(2),Action(),Action()])
        for _ in range(2):e.step([Action(),Action(2),Action(),Action()])
        before=e.cost
        _,_,_,info=e.step([Action(2)]*4)
        self.assertEqual(sum(a in (2,5) for a in info['executed']),1)
        self.assertAlmostEqual(e.cost-before,.5)

    def test_every_response_keeps_contained_session_isolated(self):
        for response in range(6):
            e=Mission(runs(),config=Config(engage=(0,1,1,1,1,1),exposure=0,k=4))
            e.step([Action(4),Action(2),Action(),Action()])
            for _ in range(2):e.step([Action(),Action(2),Action(),Action()])
            while not e.done:
                e.step([Action(response)]*4)
                self.assertEqual(e.streams[0]['decoy'],1)
                self.assertEqual(e.streams[0]['stage'],0)
            self.assertEqual(e.summary()['synthetic_P1'],1)

    def test_terminate_variant_reproduces_original_environment(self):
        import importlib.util,sys
        p=Path(__file__).resolve().parent.parent/'casinolimit_mission/mission.py'
        spec=importlib.util.spec_from_file_location('original_mission_for_test',p)
        old=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=old
        spec.loader.exec_module(old)
        from run_audit import plan
        source,jobs=plan(1,2)
        for job in jobs:
            rs=[source[r] for r in job['runs']]
            for mode in ('independent_local','independent_patrol','coordinated_messages'):
                a,ar=episode(rs,job['seed'],Config(safe_collection=False),mode)
                b,br=old.episode(rs,job['seed'],old.Config(),mode)
                self.assertEqual({k:a[k] for k in b},b)
                self.assertEqual([{k:x[k] for k in y} for x,y in zip(ar,br)],br)
                self.assertEqual(len(ar),len(br))


if __name__=='__main__':unittest.main()
