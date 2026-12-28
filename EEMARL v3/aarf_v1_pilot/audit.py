"""Mandatory development feasibility gate; no claim about all independent policies."""
import gzip
import json
import numpy as np
from role_common import A,CFG,E,OUT,bundles,code_id,encoder,plan,sha,write,assert_same
from world import Bank,Network,TRAP,COLLECT
from learning import aggregate,save_rows

RULES=('ordinary','fixed_1','fixed_2','fixed_3','fixed_4','fixed_5',
       'local_greedy','protocol','no_handoffs','no_requests','idle_fixed_1','idle_local_greedy',
       'legacy_protocol','protocol_idle_only','protocol_legacy_offers')
GATE_REFERENCES=('fixed_1','fixed_2','fixed_3','fixed_4','fixed_5','local_greedy','no_handoffs','no_requests')


def metric_checks(a,b):
    t=CFG['gate']
    return {'E1':a['E1']-b['E1']>=t['E1'],'P1':a['P1']-b['P1']>=t['P1'],
        'depth':a['depth']-b['depth']>=t['depth'],
        'cost_per_engaged':a['cost_per_engaged']<=(1-t['cost_per_engaged_relative'])*b['cost_per_engaged']}


def actions(x,kind,scorer,legacy=False):
    if kind=='legacy_protocol':legacy=True
    if kind=='ordinary':return np.zeros(A,np.int64)
    if kind.startswith('fixed_'):return np.full(A,int(kind[-1]),np.int64)
    out=[]
    for i,row in enumerate(x):
        if kind in ('idle_fixed_1','idle_local_greedy') and row[E.O_SIGHTED]<=0:
            out.append(0);continue
        if kind=='idle_fixed_1':out.append(1);continue
        if kind in ('local_greedy','idle_local_greedy'):
            lab=tuple(np.flatnonzero(row[E.O_TECH:E.O_TECH+E.NT]))
            out.append(max(range(1,6),key=lambda a:(scorer.response_score(lab,a),-a)) if lab else 1)
            continue
        # A distributed endpoint protocol: reads only its own row, no joint want/global state.
        req=row[E.O_WIRED]
        if row[E.O_LOAD]>0:op=5
        elif req>.75 and i in COLLECT:op=5
        elif req>0 and i in TRAP:op=2
        elif row[E.O_MYCOMP]>0:
            # Equal-price lure classes: use only the last locally observed labels.
            lab=tuple(np.flatnonzero(row[E.O_TECH:E.O_TECH+E.NT]))
            op=max((3,4),key=lambda a:(scorer.response_score(lab,a),-a)) if lab and not legacy and kind!='protocol_idle_only' else 3
        elif row[E.O_SIGHTED]>0 and i in TRAP:op=2
        else:op=1 if legacy else 0  # no local demand, trap, collection or incoming request: service off
        out.append(op)
    return np.asarray(out,np.int64)


def play(bank,bs,kind,legacy=False):
    legacy=legacy or kind=='legacy_protocol'
    out=[]
    e=Network(bank,handoffs=kind!='no_handoffs',messages=kind!='no_requests',
              legacy_offers=legacy or kind=='protocol_legacy_offers')
    for b in bs:
        e.reset(b)
        while not e.done:e.step(actions(e.local(),kind,e.scorer,legacy=legacy))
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
    gate={}
    # Same protocol must beat all specified noncooperative references on every primary metric.
    for fold in CFG['folds']:
        means={k:{m:float(np.mean([summaries[f'{fold}/s{s}/{k}'][m] for s in CFG['seeds']]))
                  for m in ('E1','P1','depth','cost','cost_per_engaged','collection_commands')} for k in RULES}
        checks={}
        for ref in GATE_REFERENCES:
            a,b=means['protocol'],means[ref]
            checks[ref]=metric_checks(a,b)
        checks['mechanism']={'collection_requires_handoff':means['protocol']['collection_commands']>0 and
                             means['no_handoffs']['collection_commands']==0}
        gate[fold]={'checks':checks,'means':means,'pass':all(v for d in checks.values() for v in d.values())}
    passed=all(g['pass'] for g in gate.values())
    rec={'code':code_id(),'passed':passed,'gate':gate,'summaries':summaries,'hashes':hashes,
         'gate_references':list(GATE_REFERENCES),'gate_thresholds':CFG['gate'],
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
        lines+=['','Additional diagnostics (not replacements for original gate controls): idle_fixed_1 / idle_local_greedy '
            'switch unused services off; legacy_protocol reproduces the original world/controller; protocol_idle_only '
            'uses fixed credential lure with new offers and sleeping; protocol_legacy_offers uses the new controller '
            'with the old payload-gated offers. Other cases use corrected offers.']
        (OUT/'AUDIT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('AUDIT FULL REPLAY VERIFIED' if rerun else 'AUDIT COMPLETE', 'gate:',passed,flush=True)
    return passed
