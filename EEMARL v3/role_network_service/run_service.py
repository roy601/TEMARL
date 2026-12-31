"""Prospective service-profile selection; no training or exposure tuning."""
from pathlib import Path
import sys,argparse,dataclasses
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'role_network_ack'))
import run_ack as A
from service_world import Network,WorldRules
C,R=A.C,A.R
OUT=HERE/'results';PARENT=A.OUT
POLICIES=('current','service_aware','service_aware_own','fixed_4')
SETTINGS={f'beta{b}_failed{f}':dict(beta=b,failed_scale=f) for b in (.1,.2,.4) for f in (.5,1.)}
PRIMARY='beta0.2_failed1.0'
SPEC=dict(version=1,policies=POLICIES,settings=SETTINGS,primary=PRIMARY,k=C.CFG['k'],profile='past-only selection at admission, fixed for hosted session; unchanged hosting cost and K',scope='validation S2/S3/S6 seeds 10-19, no training')

def identity():return C.paths.fingerprint(dict(parent=A.identity(),spec=SPEC,files={p.name:C.paths.sha_lf(p) for p in HERE.glob('*.py')}))

def choose(scorer,labels):
    return max(range(1,6),key=lambda j:(scorer.response_score(tuple(labels),j),j==5,-j)) if len(labels) else 5

def policy(e,kind):
    if kind=='fixed_4':return R.actions(e.local(),'fixed_4',e.scorer)
    a=A.policy(e,'protocol')
    if kind=='current':return a
    x=e.local()
    for agent,row in enumerate(x):
        if row[C.E.O_LOAD]>0:
            a[agent]=e.receiver_profile(agent)
        elif row[C.E.O_WIRED]>.75 and agent in (1,3):
            if kind=='service_aware_own':labels=tuple(np.flatnonzero(row[C.E.O_TECH:C.E.O_TECH+C.E.NT]))
            else:
                offer=e.collector_offer(agent)
                labels=offer[1].get('context',()) if offer else ()
            a[agent]=choose(e.scorer,labels)
    return a

def environment(kind,setting):
    params=SETTINGS[setting]
    rules=dataclasses.replace(WorldRules.default(),service_aware=kind in ('service_aware','service_aware_own'),
        beta_scale=params['beta']/C.cells.config()[0].beta,failed_scale=params['failed_scale'])
    return Network(R.RuleBank(),rules=rules)

def play(kind,setting,bundles):
    rows=[];e=environment(kind,setting)
    for bundle in bundles:
        e.reset(bundle)
        while not e.done:e.step(policy(e,kind))
        rows.append(dict(e.summary(),runs=[s.run_id for s in bundle[0]],offsets=list(bundle[1])))
    return rows

def inputs():
    A.parent_check();run=C.read(PARENT/'RUN.json');proof=C.read(PARENT/'VERIFY.json')
    if not proof['passed'] or proof['identity']!=A.identity() or run['identity']!=A.identity() or run['hashes']!=proof['hashes']:raise RuntimeError('Parent ACK audit changed or unverified')
    return run

def run(verify=False):
    parent=inputs();OUT.mkdir(exist_ok=True);ident=identity();meta=dict(identity=ident,spec=SPEC,parent=C.sha(PARENT/'RUN.json'),verify=C.sha(PARENT/'VERIFY.json'),stack=C.stack('cpu'))
    if (OUT/'MANIFEST.json').exists():C.assert_same(C.read(OUT/'MANIFEST.json'),meta,'manifest')
    elif verify:raise RuntimeError('Run first')
    else:C.write(OUT/'MANIFEST.json',meta)
    hashes={};summaries={};episodes=0
    for fold,seed in C.pairs():
        bundles=C.bundles(fold,seed,C.CFG['select_repeats'])
        for setting in SETTINGS:
            for kind in POLICIES:
                key=f'{fold}/s{seed}/{setting}/{kind}';p=OUT/'rows'/(key+'.json.gz')
                if p.exists() and not verify:rows=R.load_rows(p)
                else:
                    rows=play(kind,setting,bundles)
                    if verify:C.assert_same(rows,R.load_rows(p),'full service audit replay '+key)
                    else:
                        tmp=p.with_suffix('.tmp');R.save_rows(tmp,rows);tmp.replace(p)
                if setting==PRIMARY and kind in ('current','fixed_4'):
                    name='protocol' if kind=='current' else kind;pk=f'{fold}/s{seed}/{name}';prior=PARENT/'rows'/(pk+'.json.gz')
                    if C.sha(prior)!=parent['hashes'][pk]:raise RuntimeError('Parent row hash mismatch')
                    C.assert_same(rows,R.load_rows(prior),'exact primary parent '+key)
                hashes[key]=C.sha(p);m=R.aggregate(rows)
                m['profiles']={str(j):sum(ev['rn']['response']==j for row in rows for t in row['trace_steps'] for ev in t['streams'] if ev['stage']==2) for j in range(1,6)}
                summaries[key]=m;episodes+=len(rows)
        print(fold,seed,'VERIFIED' if verify else 'COMPLETE',flush=True)
    rec=dict(identity=ident,hashes=hashes,summaries=summaries,episodes=episodes)
    if verify:
        C.assert_same(rec,C.read(OUT/'RUN.json'),'service audit summaries');C.write(OUT/'VERIFY.json',dict(identity=ident,passed=True,full_replay=True,hashes=hashes,episodes=episodes))
    else:C.write(OUT/'RUN.json',rec)

def report():
    inputs();r=C.read(OUT/'RUN.json');v=C.read(OUT/'VERIFY.json');meta=C.read(OUT/'MANIFEST.json')
    if not v['passed'] or v['identity']!=identity() or v['hashes']!=r['hashes'] or meta['parent']!=C.sha(PARENT/'RUN.json') or meta['verify']!=C.sha(PARENT/'VERIFY.json'):raise RuntimeError('Verify first; stale source or parent')
    for key,digest in v['hashes'].items():
        if C.sha(OUT/'rows'/(key+'.json.gz'))!=digest:raise RuntimeError('Changed result rows')
    lines=['# Service-aware collector admission and exposure sensitivity','','No training. Same K, price table, hosting floor, preparation duration, route limits and matched draws.',
           'Primary beta=0.2, failed_scale=1.0. Other settings are sensitivities, not a search for a winning model.',
           '', '| Fold | Setting | Method | E1 | P1 | Depth | Cost/bundle | Cost/engaged | Exposure | Handoffs |', '|---|---|---|---:|---:|---:|---:|---:|---:|---:|'];summary=[]
    for fold in C.CFG['folds']:
        for setting in SETTINGS:
            for kind in POLICIES:
                ms=[r['summaries'][f'{fold}/s{s}/{setting}/{kind}'] for s in C.CFG['seeds']]
                means={k:float(np.mean([m[k] for m in ms])) for k in ('E1','P1','depth','cost','cost_per_engaged','exposure','handoffs')}
                lines.append(f'| {fold} | {setting} | {kind} | '+' | '.join(f'{v:.4f}' for v in means.values())+' |')
                summary.append(dict(fold=fold,setting=setting,kind=kind,means=means))
    lines+=['','Profiles are selected from previously observed labels before admission; no current command, goal, target or random draw enters the policy.',
            'service_aware uses the sender past-context packet; service_aware_own uses receiver history only. Both can use all supported collector profiles.',
            'The primary current and fixed_4 trajectories must match the saved ACK audit exactly.',
            'Admission service stays fixed through reservation and collection. Low-price profiles still reserve K and pay the original high-host price while preparing, reserved and hosted.',
            'This adds a declared configurable-service hosting capability; it is not a claim about a better MARL algorithm.',
            'Fold values average seed-level paired outcomes on reused validation attacks. No automatic PASS, significance, best-setting selection or unseen-attack claim.']
    C.write(OUT/'summary.json',dict(identity=identity(),spec=SPEC,groups=summary,per_cell=r['summaries']))
    (OUT/'SUMMARY.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['selftest','run','verify','report']);a=p.parse_args();C.setup()
    if a.stage=='selftest':
        import unittest
        result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_service'))
        if not result.wasSuccessful() or result.testsRun<10:raise SystemExit(1)
    elif a.stage=='run':run()
    elif a.stage=='verify':run(True)
    else:report()
