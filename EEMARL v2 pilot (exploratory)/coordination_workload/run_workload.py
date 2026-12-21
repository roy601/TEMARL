"""No-training audit and paired coordination references; original simulator is untouched."""
from __future__ import annotations
import argparse,hashlib,itertools,json,sys
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
INVOCATION=Path.cwd()
sys.path.insert(0,str(HERE.parent/'concurrent_training'))
import common as C
import cell as CL
import bundles as B
import pool as PL
import numpy as np
PROTOCOL=HERE/'PROTOCOL.json';RESULTS=HERE/'results'
FILES=(Path(__file__),PROTOCOL);LOADED={p.name:C.paths.sha_lf(p) for p in FILES}
METHODS=('ordinary','independent','slot_priority','slot_cheap','slot_cheap_partner','privileged_independent','privileged_coordinated')
PRIMARY='primary_K1_dead0'
CFG,_=C.cells.config()


def protocol():return C.paths.read_json(PROTOCOL)
def source():
    if {p.name:C.paths.sha_lf(p) for p in FILES}!=LOADED:raise RuntimeError('Code/protocol changed; restart')
    return {'audit':LOADED,'simulator_and_data_code':C.code_identity(),'configuration':CFG.to_dict()}
def stable(x):return int(hashlib.sha256(str(x).encode()).hexdigest()[:12],16)
def geometry(a,b,off):
    counts=Counter()
    for t in range(max(off[0]+a.horizon,off[1]+b.horizon)):
        zs=[int(s.positions[t-o]) for s,o in zip((a,b),off) if o<=t<o+s.horizon]
        if not zs:continue
        counts['ticks']+=1;counts['commands']+=len(zs)
        if len(zs)==2:
            counts['overlap_ticks']+=1
            if all(z in C.E.ZONE_AGENT for z in zs):
                counts['different_defended_ticks' if zs[0]!=zs[1] else 'same_defended_ticks']+=1
            else:counts['overlap_undefended_ticks']+=1
    return dict(counts)
def stress(a,b):
    p=protocol();items=[]
    for i,off in enumerate(B.schedules(p['max_offset'])):
        g=geometry(a,b,off);n=g.get('different_defended_ticks',0)
        items.append((n/g['ticks'],n,-i,off,g))
    share,n,_,off,g=max(items)
    return (off,g) if n>=p['stress_min_different_defended_ticks'] and share>=p['stress_min_share'] else None


def make_plan():
    cfg=CFG;p=protocol();audits={};cases=[];inputs={}
    for fid in p['folds']:
        fold=CL.pilot_fold(fid)
        train=C.cells.P.runs(fold,'train');val=C.cells.P.runs(fold,'val')
        if set(r['id'] for r in train)&set(r['id'] for r in val):raise RuntimeError('Split leakage')
        inputs[fid]=C.paths.fingerprint({'train':train,'validation':val})
        for split,runs in (('train',train),('validation',val)):
            runs=sorted(runs,key=lambda r:r['id'])
            specs={r['id']:B.keyed_spec(r,72000000,0,0,cfg) for r in runs}
            pairs=list(itertools.combinations(runs,2));baseline=Counter();eligible=[]
            if split=='train':
                class EmptyBank:
                    def table(self,sp):return None
                generator=B.TrainBundles(runs,0,cfg,EmptyBank(),borrow_share=0,max_offset=p['max_offset'])
                for _ in range(p['training_audit_bundles']):
                    bundle,_,_=generator.next();baseline.update(geometry(*bundle.specs,bundle.offsets))
            else:
                for a,b in pairs:
                    for off in B.schedules(p['max_offset']):baseline.update(geometry(specs[a['id']],specs[b['id']],off))
            for a,b in pairs:
                selected=stress(specs[a['id']],specs[b['id']])
                if selected:eligible.append((a,b,selected))
            chosen=sorted(eligible,key=lambda x:stable((fid,split,x[0]['id'],x[1]['id'])))
            if split=='train':chosen=chosen[:p['training_reference_pairs']]
            audits[f'{fid}/{split}']={'runs':[r['id'] for r in runs],'unique_pairs':len(pairs),'eligible_pairs':len(eligible),'reference_pairs':len(chosen),'native_geometry':dict(baseline)}
            for a,b,(off,g) in chosen:
                baseline_off=B.schedules(p['max_offset'])[stable((fid,split,a['id'],b['id'],'base'))%len(B.schedules(p['max_offset']))]
                for profile,offset in (('base',baseline_off),('stress',off)):
                    for draw in range(p['draw_repeats']):
                        key=dict(fold=fid,split=split,run_a=a['id'],run_b=b['id'],profile=profile,offsets=list(offset),draw=draw)
                        cases.append(dict(key=key,id=C.paths.fingerprint(key)))
    return {'source':source(),'protocol':p,'inputs':inputs,'software':C.paths.software(),'audits':audits,'cases':cases}


def public_wants(view,score):
    wants={}
    for ag,x in enumerate(view['agents']):
        labels=[lab for _,lab in x['seen']+x['wired'] if lab is not None]
        if labels:
            scores=[sum(score(lab,a) for lab in labels) for a in range(6)]
            hi=max((2,5),key=lambda a:(scores[a],-a));cheap=max((1,3,4),key=lambda a:(scores[a],-a))
            wants[ag]=dict(hi=hi,cheap=cheap,high=scores[hi]>scores[cheap]+1e-9,margin=scores[hi]-scores[cheap],goal=False)
    return wants

def actions(view,wants,method):
    if method not in METHODS:raise ValueError(method)
    a=np.zeros(4,np.int64)
    if method=='ordinary':return a
    coordinated=method not in ('independent','privileged_independent')
    rot=lambda i:(i-view['tick'])%4
    requests=[i for i,w in wants.items() if w['high']]
    winners=set(sorted(requests,key=lambda i:(-int(wants[i]['goal']),-wants[i]['margin'],rot(i)))[:view['k']]) if coordinated else set(requests)
    for i,w in wants.items():a[i]=w['hi'] if i in winners else (w['cheap'] if not w['high'] or method=='slot_cheap' or method=='slot_cheap_partner' else 0)
    if method=='slot_cheap_partner':
        slots=view['k']-sum(int(x) in C.S.HIGH for x in a);capacity={i:view['partner_capacity'] for i,x in enumerate(a) if int(x) in C.S.HIGH}
        for i in sorted((i for i in wants if int(a[i]) in C.S.LURES),key=rot):
            avail=[q for q in sorted(capacity,key=rot) if q!=i and capacity[q]>0]
            if avail:capacity[avail[0]]-=1
            elif slots>0:
                idle=[q for q in sorted(range(4),key=rot) if q not in wants and int(a[q]) not in C.S.HIGH]
                if idle:q=idle[0];a[q]=wants[i]['hi'];capacity[q]=view['partner_capacity']-1;slots-=1
    return a

def privileged_wants(env):
    # Diagnostic only: both privileged references get identical CURRENT command and goal information.
    out={}
    for s in env.active():
        z=s.pending if s.pending>=0 else int(s.spec.positions[s.t]);ag=C.E.ZONE_AGENT.get(z)
        if ag is not None:out.setdefault(ag,[]).append((s.spec.commands[s.t],bool(s.spec.goal_cmd[s.t]) and z==s.spec.target))
    wants={}
    for i,items in out.items():
        relevant=[lab for lab,goal in items if goal] or [lab for lab,_ in items]
        fake={'agents':[{'seen':[],'wired':[]} for _ in range(4)]};fake['agents'][i]['seen']=[('diagnostic',lab) for lab in relevant]
        wants.update(public_wants(fake,env.score));wants[i]['goal']=any(goal for _,goal in items)
    return wants


def episode(bundle,method,setting):
    cfg=CFG;env=C.S.ConcurrentEnv(cfg,C.S.SETTINGS[setting]).reset(bundle.specs,bundle.offsets)
    counters=Counter()
    while not env.done:
        T=env.T;active={s.key:s.t for s in env.active()};view=env.view()
        wants={} if method=='ordinary' else (privileged_wants(env) if method.startswith('privileged_') else public_wants(view,env.score))
        proposed=actions(view,wants,method)
        reward,done,info=env.step(proposed)
        assert len(info['streams'])==len(active)
        assert all(r['t']==active[r['s']] for r in info['streams'])
        assert env.T>=T+1 and sum(x in C.S.HIGH for x in info['executed'])<=env.crules.k
        zs=[r['nz'] for r in info['streams'] if r['ag'] is not None]
        counters['overlap_ticks']+=len(active)>=2
        counters['different_defended_ticks']+=len(set(zs))>=2
        counters['denial_ticks']+=info['denied']>0
        counters['raw_high_wants']+=sum(w['high'] for w in wants.values())
        counters['raw_demand_conflict_ticks']+=sum(w['high'] for w in wants.values())>env.crules.k
        for rec in info['streams']:
            s=next(s for s in env.streams if s.key==rec['s']);threat=bool(s.spec.goal_cmd[rec['t']]) and rec['nz']==s.spec.target
            counters['goal_threats']+=threat
            counters['goal_threat_high_denied']+=threat and rec['ag'] is not None and int(proposed[rec['ag']]) in C.S.HIGH and rec['d'] not in C.S.HIGH
    streams=env.stream_stats();eligible=[s for s in streams if s['p1']]
    row=dict(method=method,setting=setting,ticks=env.st['ticks'],commands=sum(s['length'] for s in streams),cost=env.st['cost'],streams=streams,counters=dict(counters))
    row['E1']=sum(s['dwell'] for s in streams)/len(streams);row['P1']=sum(s['protected'] for s in eligible)/len(eligible) if eligible else None
    row['depth']=sum(s['depth'] for s in streams)/len(streams);row['exposure']=sum(s['exposed'] for s in streams)/len(streams)
    row['joint']=float(all(s['protected'] for s in eligible)) if eligible else None
    assert all(s['completed']==1 and (not s['protected'] or s['length']==s['horizon']) for s in streams)
    return row


def bundle_for(case):
    key=case['key'];fold=CL.pilot_fold(key['fold']);split='val' if key['split']=='validation' else 'train'
    runs={r['id']:r for r in C.cells.P.runs(fold,split)};cfg=CFG
    specs=tuple(B.keyed_spec(runs[key[n]],72000000,0,key['draw'],cfg) for n in ('run_a','run_b'))
    return B.Bundle(specs,tuple(key['offsets']),key)

def compute(case):
    bundle=bundle_for(case)
    rows=[episode(bundle,m,s) for s in C.S.SETTINGS for m in METHODS]
    return dict(id=case['id'],key=case['key'],rows=rows)

def valid(case,path,expected_source=None):
    try:
        rec=C.paths.read_json(path)
        if rec['id']!=case['id'] or rec['key']!=case['key'] or rec['source']!=(source() if expected_source is None else expected_source):return False
        if C.paths.fingerprint(rec['rows'])!=rec['rows_sha']:return False
        if [(r['setting'],r['method']) for r in rec['rows']]!=[(s,m) for s in C.S.SETTINGS for m in METHODS]:return False
        for r in rec['rows']:
            st=r['streams'];eligible=[s for s in st if s['p1']]
            if not all(s['completed']==1 for s in st):return False
            if r['P1']!=(sum(s['protected'] for s in eligible)/len(eligible) if eligible else None):return False
            if r['E1']!=sum(s['dwell'] for s in st)/len(st):return False
        return True
    except (OSError,ValueError,KeyError,TypeError):return False


def summary(plan,records):
    out={'source':source(),'protocol':protocol(),'audits':plan['audits'],'software':plan['software'],'methods':{},'paired':{}}
    lines=['# Coordination workload audit and reference comparison','',
      'No RL training. Natural command/zone paths preserved; stress scheduling uses geometry only. Privileged methods are diagnostics, not upper bounds. Results remain exploratory; repeated chains are dependent.','',
      '| Fold/split | Unique runs | All pairs | Eligible stress pairs | Reference pairs | Native overlap % | Native different defended-zone ticks % |',
      '|---|---|---|---|---|---|---|']
    for name,a in plan['audits'].items():
        g=a['native_geometry'];lines.append(f'| {name} | {len(a["runs"])} | {a["unique_pairs"]} | {a["eligible_pairs"]} | {a["reference_pairs"]} | {100*g.get("overlap_ticks",0)/g["ticks"]:.2f} | {100*g.get("different_defended_ticks",0)/g["ticks"]:.2f} |')
    lines+=['','## References (all four settings are in summary.json)','','| Fold/split | Profile | Method | E1 | P1 | Cost | Actual different-zone tick % | Raw demand-conflict tick % |','|---|---|---|---|---|---|---|---|---|']
    for name in plan['audits']:
      fid,split=name.split('/')
      for profile in ('base','stress'):
       for setting in C.S.SETTINGS:
        for method in METHODS:
         rs=[r for x in records if x['key']['fold']==fid and x['key']['split']==split and x['key']['profile']==profile for r in x['rows'] if r['setting']==setting and r['method']==method]
         if not rs:continue
         n=len(rs);ticks=sum(r['ticks'] for r in rs)
         val={k:float(np.mean([r[k] for r in rs if r[k] is not None])) if any(r[k] is not None for r in rs) else None for k in ('E1','P1','depth','exposure','cost','joint')}
         eligible=[st for r in rs for st in r['streams'] if st['p1']]
         val['P1']=sum(st['protected'] for st in eligible)/len(eligible) if eligible else None
         val.update(cases=n,different_zone_tick_share=sum(r['counters'].get('different_defended_ticks',0) for r in rs)/ticks,
             raw_conflict_tick_share=sum(r['counters'].get('raw_demand_conflict_ticks',0) for r in rs)/ticks)
         out['methods']['/'.join((name,profile,setting,method))]=val
         if setting==PRIMARY:lines.append(f'| {name} | {profile} | {method} | {val["E1"]:.3f} | {val["P1"] if val["P1"] is not None else "N/A"} | {val["cost"]:.3f} | {100*val["different_zone_tick_share"]:.2f} | {100*val["raw_conflict_tick_share"]:.2f} |')
    for name in plan['audits']:
      for profile in ('base','stress'):
       for setting in C.S.SETTINGS:
        group=[x for x in records if x['key']['fold']+'/'+x['key']['split']==name and x['key']['profile']==profile]
        for method in METHODS[2:]:
         ds=[]
         for x in group:
          lookup={(r['setting'],r['method']):r for r in x['rows']};control='privileged_independent' if method.startswith('privileged_') else 'independent'
          a,b=lookup[setting,method],lookup[setting,control]
          ds.append(dict(case=x['id'],E1=a['E1']-b['E1'],P1=a['P1']-b['P1'] if a['P1'] is not None and b['P1'] is not None else None,cost=a['cost']-b['cost']))
         out['paired']['/'.join((name,profile,setting,method))]=ds
    criteria=protocol()['criteria'];folds=protocol()['folds'];deltas=[]
    adequate=all(plan['audits'][f+'/validation']['reference_pairs']>=criteria['min_validation_pairs_each_fold'] for f in folds)
    for f in folds:
        ds=out['paired'].get(f+'/validation/stress/'+PRIMARY+'/slot_priority',[])
        if ds and all(d['P1'] is not None for d in ds):deltas.append(dict(fold=f,E1=float(np.mean([d['E1'] for d in ds])),P1=float(np.mean([d['P1'] for d in ds]))))
    signal=adequate and len(deltas)==len(folds) and np.mean([d['P1'] for d in deltas])>=criteria['mean_validation_P1_gain'] and np.mean([d['E1'] for d in deltas])>=-criteria['max_mean_E1_loss'] and sum(d['P1']>0 for d in deltas)>=criteria['min_positive_folds']
    verdict='EXPLORATORY COORDINATION SIGNAL' if signal else ('INSUFFICIENT STRESS PAIRS' if not adequate else 'NO SCREENING SIGNAL FOR THIS PUBLIC HEURISTIC')
    realized={f:out['methods'].get(f+'/validation/stress/'+PRIMARY+'/independent',{}).get('different_zone_tick_share',0)>=protocol()['stress_min_share'] for f in folds}
    out['screening']={'verdict':verdict,'adequate_pairs':adequate,'fold_deltas':deltas,'actual_stress_share_met_by_independent':realized}
    lines+=['','## Primary public slot-priority screening','',verdict,'',json.dumps(deltas),'','Actual stress-overlap threshold met by public independent reference: '+json.dumps(realized),'',
      'Low absolute public-heuristic P1 means weak prediction may hide coordination benefits. No signal is not proof against communication. Multiple-part slot_cheap_partner comparisons cannot isolate slot allocation. All interventions share identical recorded inputs and uniforms; policy-dependent termination and redirects change the reached trajectories. Structural geometry ignores early termination and is not measured execution pressure. Training reference pairs are capped. P1 tables pool eligible streams; paired differences and screening weight cases equally within each fold. Current-goal diagnostics use forbidden deployment information and must not be trained as teachers from validation traces.']
    return json.loads(json.dumps(out)),'\n'.join(lines)+'\n'


def checked(root,plan):
    records=[];errors=[]
    for case in plan['cases']:
        path=root/'cases'/f'{case["id"]}.json'
        if valid(case,path,plan['source']):records.append(C.paths.read_json(path))
        else:errors.append(case['id'])
    if errors:raise RuntimeError(f'{len(errors)} cases missing/invalid of {len(plan["cases"])}')
    return records

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('command',choices=('selftest','plan','run','verify'));ap.add_argument('--root',type=Path,default=RESULTS)
    args=ap.parse_args(argv);root=(INVOCATION/args.root).resolve()
    if args.command=='selftest':
        import unittest
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_workload'));return int(not r.wasSuccessful() or bool(r.skipped))
    plan=make_plan()
    if args.command=='plan':print(json.dumps({k:v for k,v in plan.items() if k!='cases'},indent=2));print('Reference cases:',len(plan['cases']));return 0
    with PL.single_writer(root/'run.lock'):
        path=root/'PLAN.json'
        if path.exists() and C.paths.read_json(path)!=plan:raise RuntimeError('Source/data/protocol/plan differs; do not mix results')
        if args.command=='run':
            if not path.exists():C.paths.write_json(path,plan)
            for i,case in enumerate(plan['cases']):
                target=root/'cases'/f'{case["id"]}.json'
                if not valid(case,target,plan['source']):
                    rec=compute(case);rec.update(source=plan['source'],rows_sha=C.paths.fingerprint(rec['rows']));C.paths.write_json(target,rec)
                if i%10==0 or i+1==len(plan['cases']):print(f'CASES {i+1}/{len(plan["cases"])} ({100*(i+1)/max(1,len(plan["cases"])):.1f}%)',flush=True)
        elif not path.exists():raise RuntimeError('No completed audit plan')
        if source()!=plan['source']:raise RuntimeError('Source changed during run')
        records=checked(root,plan);data,text=summary(plan,records)
        if args.command=='verify':
            if C.paths.read_json(root/'summary.json')!=data or (root/'SUMMARY.md').read_text(encoding='utf-8')!=text:raise RuntimeError('Summary stale/changed')
            # Deterministic full-trajectory replay of one complete case (all methods and settings).
            if plan['cases']:
                replay=compute(plan['cases'][0]);saved=records[0]
                if replay['rows']!=saved['rows']:raise RuntimeError('Deterministic reference replay differs')
            print('VERIFY PASS: full plan, every case, hashes, summaries and replay valid',flush=True)
        else:C.paths.write_json(root/'summary.json',data);(root/'SUMMARY.md').write_text(text,encoding='utf-8');print(text,flush=True)
    return 0
if __name__=='__main__':raise SystemExit(main())
