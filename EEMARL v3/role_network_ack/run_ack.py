"""Audit of endpoint readiness and bounded service leases. No training."""
from pathlib import Path
import sys,json,dataclasses,hashlib,argparse
from collections import Counter
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'role_network_full'))
import rn_common as C
import rn_rules as R
from ack_world import Network,WorldRules
OUT=HERE/'results';PARENT=C.HERE/'results_v11'
RULES=('protocol','protocol_no_ack','protocol_ack_only','protocol_muted','no_handoffs','fixed_1','fixed_2','fixed_3','fixed_4','fixed_5','local_greedy','no_requests')
SPEC=dict(version='ack-reservation-1',ack_ttl=6,k=C.CFG['k'],gate=C.CFG['gate'],scope='validation S2/S3/S6 seeds 10-19; no training')

def identity():return C.paths.fingerprint(dict(parent=C.code_id(),spec=SPEC,files={p.name:C.paths.sha_lf(p) for p in HERE.glob('*.py')}))

def policy(e,kind):
    base='protocol' if kind.startswith('protocol') else kind
    a=R.actions(e.local(),base,e.scorer)
    if e.rules.acknowledgement and base=='protocol':
        x=e.local()
        for i in range(C.A):
            if a[i] in (3,4) and not any(packet['source']==i for packet in e.endpoint(i)):
                a[i]=2 if x[i,C.E.O_MYCOMP]>0 else 1
    return a

def environment(kind):
    ack=kind not in ('protocol_no_ack','no_handoffs','no_requests','protocol_muted')
    rules=dataclasses.replace(WorldRules.default(),acknowledgement=ack,service_reservation=ack and kind!='protocol_ack_only')
    return Network(R.RuleBank(),rules=rules,handoffs=kind!='no_handoffs',messages=kind not in ('no_requests','protocol_muted'))

def play(kind,bundles):
    e=environment(kind);rows=[]
    for b in bundles:
        e.reset(b)
        while not e.done:e.step(policy(e,kind))
        rows.append(dict(e.summary(),runs=[s.run_id for s in b[0]],offsets=list(b[1])))
    return rows

def parent_check():
    audit=C.read(PARENT/'AUDIT.json');proof=C.read(PARENT/'AUDIT_VERIFY.json')
    if not proof['passed'] or audit['code']!=proof['code'] or proof['code']!=C.code_id():raise RuntimeError('Parent audit absent or changed')
    return audit

def run(verify=False):
    audit=parent_check();OUT.mkdir(exist_ok=True);ident=identity()
    manifest=dict(identity=ident,spec=SPEC,stack=C.stack('cpu'),parent_audit=C.sha(PARENT/'AUDIT.json'))
    if (OUT/'MANIFEST.json').exists():C.assert_same(manifest,C.read(OUT/'MANIFEST.json'),'manifest')
    elif verify:raise RuntimeError('Run first')
    else:C.write(OUT/'MANIFEST.json',manifest)
    hashes={};summaries={};episodes=0
    for fold,seed in C.pairs():
        bs=C.bundles(fold,seed,C.CFG['select_repeats'])
        for kind in RULES:
            key=f'{fold}/s{seed}/{kind}';p=OUT/'rows'/fold/f's{seed}'/(kind+'.json.gz')
            if p.exists() and not verify:rows=R.load_rows(p)
            else:
                rows=play(kind,bs)
                if verify:C.assert_same(rows,R.load_rows(p),'full audit replay '+key)
                else:
                    tmp=p.with_suffix('.tmp');R.save_rows(tmp,rows);tmp.replace(p)
            if kind=='protocol_no_ack':
                original=PARENT/'audit_rows'/fold/f's{seed}'/'protocol.json.gz'
                if C.sha(original)!=audit['hashes'][f'{fold}/s{seed}/protocol']:raise RuntimeError('Parent rows altered')
                C.assert_same(rows,R.load_rows(original),'no-ACK parent equivalence '+key)
            hashes[key]=C.sha(p);summaries[key]=R.aggregate(rows)
            summaries[key]['ack_grants']=sum(len(t.get('acknowledgements',[])) for row in rows for t in row['trace_steps'])/len(rows)
            episodes+=len(rows)
        print(fold,seed,'VERIFIED' if verify else 'COMPLETE',flush=True)
    rec=dict(identity=ident,hashes=hashes,summaries=summaries,episodes=episodes)
    if verify:
        C.assert_same(rec,C.read(OUT/'RUN.json'),'audit summaries')
        C.write(OUT/'VERIFY.json',dict(identity=ident,passed=True,full_replay=True,episodes=episodes,hashes=hashes))
    else:C.write(OUT/'RUN.json',rec)

def report():
    parent_check();r=C.read(OUT/'RUN.json');v=C.read(OUT/'VERIFY.json')
    if not v['passed'] or v['identity']!=identity() or r['identity']!=identity() or v['hashes']!=r['hashes']:raise RuntimeError('Verify first')
    for key,d in r['hashes'].items():
        if C.sha(OUT/'rows'/(key+'.json.gz'))!=d:raise RuntimeError('Rows changed')
    lines=['# Readiness acknowledgement and service reservation audit','','Validation-only, no training. Same draws, K, costs, exposure and route model as v1.1.',
           'ACKs are based on completed receiver actions; reserved services consume K and the unchanged per-tick service costs.',
           '', '| Fold | Rule | E1 | P1 | Depth | Cost | Cost/engaged | Handoffs | Exposure | Dead ends | ACKs |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|'];means={};gates={}
    for fold in C.CFG['folds']:
        means[fold]={}
        for kind in RULES:
            m={k:float(np.mean([r['summaries'][f'{fold}/s{s}/{kind}'][k] for s in C.CFG['seeds']])) for k in R.METRICS+('dead_ends','ack_grants')}
            means[fold][kind]=m
            lines.append(f'| {fold} | {kind} | '+' | '.join(f'{m[k]:.4f}' for k in ('E1','P1','depth','cost','cost_per_engaged','handoffs','exposure','dead_ends','ack_grants'))+' |')
        checks={ref:R.metric_checks(means[fold]['protocol'],means[fold][ref]) for ref in R.GATE_REFERENCES}
        checks['mechanism']={'handoff_collection':means[fold]['protocol']['collection_commands']>0 and means[fold]['no_handoffs']['collection_commands']==0}
        gates[fold]=dict(checks=checks,passed=all(x for d in checks.values() for x in d.values()))
        failed=[f'{ref}:{k}' for ref,d in checks.items() for k,ok in d.items() if not ok]
        lines.append(f"\n**{fold} feasibility gate: {'PASS' if gates[fold]['passed'] else 'FAIL'}** (failed: {', '.join(failed)})\n")
    lines+=['','Gate margins and references are unchanged. protocol_no_ack is verified exactly against the saved v1.1 protocol.',
            'protocol_ack_only isolates acknowledgement without a receiver service lock; protocol adds both.',
            'No MAPPO/IPPO, unseen-attack, significance or guaranteed coordination claim. Training is never started by this runner.']
    C.write(OUT/'summary.json',dict(identity=identity(),means=means,gates=gates))
    (OUT/'AUDIT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['selftest','run','verify','report']);a=p.parse_args();C.setup()
    if a.stage=='selftest':
        import unittest
        result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_ack'))
        if not result.wasSuccessful() or result.testsRun<12:raise SystemExit(1)
    elif a.stage=='run':run()
    elif a.stage=='verify':run(True)
    else:report()
