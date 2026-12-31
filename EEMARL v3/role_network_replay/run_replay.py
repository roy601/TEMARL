"""Frozen v1.1 audit diagnosis. No training, encoder loading or world modification."""
from pathlib import Path
import sys,json,gzip,hashlib,copy,argparse,tempfile
from collections import Counter,defaultdict
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'role_network_full'))
import rn_common as C
import rn_rules as R
from rn_world import Network,NEED
PARENT=C.HERE/'results_v11'
OUT=HERE/'results'
METRICS=('E1','P1','depth','cost','cost_per_engaged','exposure','handoffs')
SPEC={'version':1,'targets':'first dead-end and first unburned collection miss per stream per baseline episode',
      'handoff':'at originating bait tick, replace source lure by high_environment in trap, otherwise low_network',
      'collector':'one tick per target, each of the other five responses',
      'continuation':'original protocol on newly reached states; no further interventions',
      'scope':'retrospectively selected validation cases; diagnostic, not deployable policy or generalisation evidence'}

def identity():
    return C.paths.fingerprint(dict(spec=SPEC,parent=C.code_id(),files={p.name:C.paths.sha_lf(p) for p in HERE.glob('*.py')}))

def fingerprint(bundle):
    return hashlib.sha256(b''.join(s.u.tobytes() for s in bundle[0])).hexdigest()

def scored(e):
    s=e.summary()
    return {k:s[k] for k in METRICS+('eligible','protected','trace_sha256','world')}

def finish(e):
    while not e.done:e.step(R.actions(e.local(),'protocol',e.scorer))
    return scored(e)

def targets(row):
    pending={};seen=set();out=[]
    for t,frame in enumerate(row['trace_steps']):
        for ev in frame['streams']:
            run=ev['run'];rn=ev['rn']
            if rn['dead_end'] and run in pending and ('handoff',run) not in seen:
                launch=pending[run];seen.add(('handoff',run))
                out.append(dict(kind='handoff',run=run,tick=launch['tick'],agent=launch['agent'],
                                replacement=2 if launch['stage']==1 else 1, failure_tick=t,
                                dest=launch['dest'],role=launch['role']))
            if ev['stage']==2 and not ev['engaged'] and not rn['burned_before'] and ('collector',run) not in seen:
                seen.add(('collector',run));out.append(dict(kind='collector',run=run,tick=t,agent=ev['agent']))
            if rn['bait_taken']:
                ix=next(i for i,x in enumerate(frame['state_after']) if x['index']==ev['index']+1 and row['runs'][i]==run)
                f=frame['follow_after'][ix]
                if f is not None:pending[run]=dict(tick=t,agent=ev['agent'],stage=ev['stage'],dest=f['dest'],role=f['role'])
    return out

def reason(e,frame,target):
    net=next((n for n in frame.get('network',[]) if n['run']==target['run']),None)
    if net and net['blocked']:return 'route_disconnected'
    if net and net['wait']>=C.CFG['request_ttl']:return 'link_queue_expired'
    d=target['dest']
    if frame['executed'][d]!=NEED[target['role']]:
        return 'receiver_budget_denied' if frame['proposed'][d]==NEED[target['role']] else 'receiver_wrong_service'
    if not frame['ready'][d]:return 'receiver_not_prepared'
    busy=any(s.owner==d and not s.done and not s.burned and s.offset<=e.tick and
             (s.stage==2 or (s.stage==1 and s.trap_left>0)) for s in e.ss)
    return 'receiver_already_occupied' if busy else 'competing_arrival'

def episode(bundle,saved):
    e=Network(R.RuleBank());e.reset(bundle)
    while not e.done:e.step(R.actions(e.local(),'protocol',e.scorer))
    normal=dict(e.summary(),runs=[s.run_id for s in bundle[0]],offsets=list(bundle[1]))
    C.assert_same(normal,saved,'exact parent protocol replay')
    selected=targets(saved);by_tick=defaultdict(list);fail_tick=defaultdict(list)
    for target in selected:
        by_tick[target['tick']].append(target)
        if target['kind']=='handoff':fail_tick[target['failure_tick']].append(target)
    e=Network(R.RuleBank());e.reset(bundle);cases=[];causes=Counter();draws=fingerprint(bundle)
    while not e.done:
        tick=e.tick;a=R.actions(e.local(),'protocol',e.scorer)
        for target in fail_tick[tick]:causes[reason(e,saved['trace_steps'][tick],target)]+=1
        for target in by_tick[tick]:
            # Every no-op branch must exactly recover the entire normal trajectory, including prefix.
            noop=e.clone();noop.step(a.copy());control=finish(noop)
            C.assert_same(control,scored_from_row(saved),'no-op branch')
            responses=[target['replacement']] if target['kind']=='handoff' else [j for j in range(6) if j!=int(a[target['agent']])]
            for response in responses:
                shadow=e.clone();old_local=e.local().copy();before=copy.deepcopy(e.trace)
                for left,right in zip(e.ss,shadow.ss):
                    np.testing.assert_array_equal(left.spec.u,right.spec.u)
                alt=a.copy();alt[target['agent']]=response
                shadow.step(alt);changed=finish(shadow)
                C.assert_same(e.trace,before,'parent trace unchanged')
                np.testing.assert_array_equal(e.local(),old_local)
                if fingerprint(bundle)!=draws:raise RuntimeError('Intervention mutated fixed draws')
                cases.append(dict(target=target,response=response,original=int(a[target['agent']]),
                                  draws_sha256=draws,normal=control,changed=changed,
                                  delta={k:changed[k]-control[k] if changed[k] is not None and control[k] is not None else None for k in METRICS}))
        e.step(a)
    return dict(normal=scored(e),draws_sha256=draws,cases=cases,causes=dict(causes))

def scored_from_row(s):return {k:s[k] for k in METRICS+('eligible','protected','trace_sha256','world')}

def parent_check():
    audit=C.read(PARENT/'AUDIT.json');proof=C.read(PARENT/'AUDIT_VERIFY.json')
    if not proof['passed'] or proof['code']!=audit['code'] or audit['code']!=C.code_id():
        raise RuntimeError('Parent audit missing, unverified or different code; preserve results')
    return audit

def run(verify=False):
    audit=parent_check();OUT.mkdir(exist_ok=True);ident=identity()
    metadata=dict(identity=ident,spec=SPEC,parent_audit=C.sha(PARENT/'AUDIT.json'),parent_verify=C.sha(PARENT/'AUDIT_VERIFY.json'),stack=C.stack('cpu'))
    manifest=OUT/'MANIFEST.json'
    if manifest.exists():C.assert_same(C.read(manifest),metadata,'manifest')
    elif verify:raise RuntimeError('Run first')
    else:C.write(manifest,metadata)
    counts=Counter();hashes={}
    for fold,seed in C.pairs():
        key=f'{fold}/s{seed}';parent=PARENT/'audit_rows'/fold/f's{seed}'/'protocol.json.gz'
        if C.sha(parent)!=audit['hashes'][key+'/protocol']:raise RuntimeError('Parent rows hash mismatch: '+key)
        saved=R.load_rows(parent);bs=C.bundles(fold,seed,C.CFG['select_repeats'])
        if len(bs)!=len(saved):raise RuntimeError('Bundle count mismatch')
        path=OUT/'cells'/fold/f's{seed}.json.gz'
        if path.exists() and not verify:
            cell=R.load_rows(path)
            if cell['identity']!=ident or cell['parent_sha256']!=C.sha(parent):raise RuntimeError('Stale cell')
        else:
            cell=dict(identity=ident,parent_sha256=C.sha(parent),fold=fold,seed=seed,episodes=[episode(b,r) for b,r in zip(bs,saved)])
            if verify:C.assert_same(cell,R.load_rows(path),'full diagnosis replay '+key)
            else:
                temporary=path.with_suffix('.tmp')
                R.save_rows(temporary,cell);temporary.replace(path)
        hashes[key]=C.sha(path);counts['episodes']+=len(cell['episodes'])
        counts['branches']+=sum(len(e['cases']) for e in cell['episodes'])
        print(key,'VERIFIED' if verify else 'COMPLETE',flush=True)
    if verify:
        C.write(OUT/'VERIFY.json',dict(passed=True,full_replay=True,identity=ident,hashes=hashes,**counts))
    else:C.write(OUT/'RUN.json',dict(identity=ident,hashes=hashes,**counts))

def report():
    parent_check();proof=C.read(OUT/'VERIFY.json');record=C.read(OUT/'RUN.json')
    manifest=C.read(OUT/'MANIFEST.json')
    if manifest['identity']!=identity() or manifest['parent_audit']!=C.sha(PARENT/'AUDIT.json') or manifest['parent_verify']!=C.sha(PARENT/'AUDIT_VERIFY.json'):
        raise RuntimeError('Parent audit or replay manifest changed')
    if not proof['passed'] or proof['identity']!=identity() or proof['hashes']!=record['hashes']:raise RuntimeError('Verify first')
    groups=defaultdict(list);causes=Counter();cells=[]
    for key,digest in proof['hashes'].items():
        p=OUT/'cells'/(key+'.json.gz')
        if C.sha(p)!=digest:raise RuntimeError('Changed replay cell')
        cell=R.load_rows(p)
        for ep in cell['episodes']:
            causes.update(ep['causes'])
            for case in ep['cases']:groups[(cell['fold'],case['target']['kind'],case['response'])].append(case)
    lines=['# Targeted role-network replay','','Validation-only, retrospectively selected cases. No training or deployable policy claim.',
           'Each row averages paired full-episode outcomes over its targeted cases, not independent attacks.',
           'Responses are separate interventions; no hindsight best-response aggregate. Cost is actual total cost per bundle.',
           '', '| Fold | Intervention | Cases | Normal E1 | Changed E1 | Normal P1 | Changed P1 | Normal depth | Changed depth | Normal cost | Changed cost |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    output=[]
    for (fold,kind,response),cases in sorted(groups.items()):
        means={}
        for state in ('normal','changed'):
            means[state]={m:float(np.mean([c[state][m] for c in cases if c[state][m] is not None])) if any(c[state][m] is not None for c in cases) else None for m in METRICS}
            eligible=sum(c[state]['eligible'] for c in cases)
            means[state]['P1']=sum(c[state]['protected'] for c in cases)/eligible if eligible else None
            means[state]['cost_per_engaged']=sum(c[state]['cost'] for c in cases)/max(1,sum(2*c[state]['E1'] for c in cases))
        output.append(dict(fold=fold,kind=kind,response=response,cases=len(cases),means=means))
        values=[means[state][m] for m in ('E1','P1','depth','cost') for state in ('normal','changed')]
        lines.append(f'| {fold} | {kind} -> response {response} | {len(cases)} | '+' | '.join(('-' if v is None else f'{v:.4f}') for v in values)+' |')
    lines+=['','First failed handoff per stream: '+json.dumps(causes,sort_keys=True),
            '', 'Failure causes are mutually exclusive in priority order: disconnected, queue expiry, budget denial, wrong service, unprepared receiver, existing occupant, competing arrival.',
            'Targeting uses baseline failure information. This is a conditional diagnostic, not an autonomous decision rule.',
            'One action is changed for the whole agent/zone, so other streams there may also be affected.',
            'Full P1/E1/depth/cost come from the completed trajectory; later states may differ after intervention.',
            'No significance, automatic PASS or MAPPO/IPPO superiority claim. These are the saved protocol audit episodes, not trained actors.']
    C.write(OUT/'summary.json',dict(identity=identity(),spec=SPEC,causes=dict(causes),groups=output))
    (OUT/'SUMMARY.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['selftest','run','verify','report']);a=p.parse_args();C.setup()
    if a.stage=='selftest':
        import unittest
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_replay'))
        if not r.wasSuccessful() or r.testsRun<5:raise SystemExit(1)
    elif a.stage=='run':run()
    elif a.stage=='verify':run(True)
    else:report()
