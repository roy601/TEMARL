"""Mandatory development feasibility gate; no claim about all independent policies."""
import gzip
import json
import numpy as np
from role_common import A,CFG,E,OUT,bundles,code_id,encoder,plan,sha,write,assert_same
from world import Bank,Network,TRAP,COLLECT
from learning import aggregate,save_rows

RULES=('ordinary','fixed_1','fixed_2','fixed_3','fixed_4','fixed_5',
       'local_greedy','protocol','no_handoffs','no_requests')


def actions(x,kind,scorer):
    if kind=='ordinary':return np.zeros(A,np.int64)
    if kind.startswith('fixed_'):return np.full(A,int(kind[-1]),np.int64)
    out=[]
    for i,row in enumerate(x):
        if kind=='local_greedy':
            lab=tuple(np.flatnonzero(row[E.O_TECH:E.O_TECH+E.NT]))
            out.append(max(range(1,6),key=lambda a:(scorer.response_score(lab,a),-a)) if lab else 1)
            continue
        # A distributed endpoint protocol: reads only its own row, no joint want/global state.
        req=row[E.O_WIRED]
        if row[E.O_LOAD]>0:op=5
        elif req>.75 and i in COLLECT:op=5
        elif req>0 and i in TRAP:op=2
        elif row[E.O_MYCOMP]>0:op=3
        elif row[E.O_SIGHTED]>0 and i in TRAP:op=2
        else:op=1
        out.append(op)
    return np.asarray(out,np.int64)


def play(bank,bs,kind):
    out=[]
    e=Network(bank,handoffs=kind!='no_handoffs',messages=kind!='no_requests')
    for b in bs:
        e.reset(b)
        while not e.done:e.step(actions(e.local(),kind,e.scorer))
        out.append(dict(e.summary(),runs=[s.run_id for s in b[0]],offsets=list(b[1])))
    return out


def run(rerun=False):
    rows={};summaries={};hashes={}
    saved=json.loads((OUT/'AUDIT.json').read_text()) if rerun else None
    if rerun and saved['code']!=code_id():raise RuntimeError('Stale audit')
    for fold in CFG['folds']:
        for seed in CFG['seeds']:
            model,_=encoder(fold,seed);bank=Bank(model)
            bs=bundles(fold,seed,CFG['select_repeats'])
            for kind in RULES:
                key=f'{fold}/s{seed}/{kind}';p=OUT/'audit_rows'/fold/f's{seed}'/f'{kind}.json.gz'
                fresh=play(bank,bs,kind)
                if rerun:
                    if sha(p)!=saved['hashes'][key]:raise RuntimeError('Audit hash changed: '+key)
                    assert_same(fresh,json.loads(gzip.decompress(p.read_bytes())),key)
                else:
                    p.parent.mkdir(parents=True,exist_ok=True);save_rows(p,fresh)
                rows[key]=fresh;summaries[key]=aggregate(fresh);hashes[key]=sha(p)
            print(f'AUDIT {fold}/s{seed}: protocol vs all controls complete',flush=True)
    gate={};thresholds=CFG['gate']
    # Same protocol must beat all specified noncooperative references on every primary metric.
    for fold in CFG['folds']:
        means={k:{m:float(np.mean([summaries[f'{fold}/s{s}/{k}'][m] for s in CFG['seeds']]))
                  for m in ('E1','P1','depth','cost','cost_per_engaged','collection_commands')} for k in RULES}
        checks={}
        for ref in ('fixed_1','fixed_2','fixed_3','fixed_4','fixed_5','local_greedy','no_handoffs','no_requests'):
            a,b=means['protocol'],means[ref]
            checks[ref]={'E1':a['E1']-b['E1']>=thresholds['E1'],
                'P1':a['P1']-b['P1']>=thresholds['P1'],
                'depth':a['depth']-b['depth']>=thresholds['depth'],
                'cost_per_engaged':a['cost_per_engaged']<=(1-thresholds['cost_per_engaged_relative'])*b['cost_per_engaged']}
        checks['mechanism']={'collection_requires_handoff':means['protocol']['collection_commands']>0 and
                             means['no_handoffs']['collection_commands']==0}
        gate[fold]={'checks':checks,'means':means,'pass':all(v for d in checks.values() for v in d.values())}
    passed=all(g['pass'] for g in gate.values())
    rec={'code':code_id(),'passed':passed,'gate':gate,'summaries':summaries,'hashes':hashes,
         'scope':'Feasibility against tested controls only, not proof that all uncoordinated policies are inferior. '
                 'Primary cost metric is cost per engaged; absolute cost is separately reported.'}
    if rerun:
        if rec!=saved:raise RuntimeError('Audit analysis changed')
        write(OUT/'AUDIT_VERIFY.json',{'passed':True,'gate_passed':passed,'code':code_id(),
                                     'episodes':sum(len(v) for v in rows.values())})
    else:
        write(OUT/'AUDIT.json',rec)
        lines=['# Role-network feasibility audit','',rec['scope'],'',
            '| Fold | Rule | E1 | P1 | Depth | Actual cost | Cost/engaged | Collection commands |',
            '|---|---|---:|---:|---:|---:|---:|---:|']
        for f,g in gate.items():
            for k,m in g['means'].items():lines.append('| '+f+' | '+k+' | '+' | '.join(f'{v:.4f}' for v in m.values())+' |')
            lines.append(f"\n**{f} feasibility gate: {'PASS' if g['pass'] else 'FAIL'}**\n")
        lines+=['','If FAIL, this pipeline stops before full training: the required advantage was not demonstrated. Inspect the controls and mechanism '
                  'rather than silently relaxing criteria or reporting a guaranteed coordination benefit.']
        (OUT/'AUDIT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('AUDIT FULL REPLAY VERIFIED' if rerun else 'AUDIT COMPLETE', 'gate:',passed,flush=True)
    return passed
