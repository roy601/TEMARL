"""Matched fixed lure_file versus ACK/reservation chain: accounting only, no intervention or training."""
from pathlib import Path
import sys,json,argparse,hashlib
from collections import Counter
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'role_network_ack'))
import run_ack as A
C,R=A.C,A.R
PARENT=A.OUT;OUT=HERE/'results'
METHODS=('fixed_4','protocol')
COST_GROUPS=('collection_hosting','reservation','trap_serving','production_response','standby')
METRICS=('E1','P1','depth','cost','cost_per_engaged','exposure')

def identity():return C.paths.fingerprint(dict(version=1,parent=A.identity(),files={p.name:C.paths.sha_lf(p) for p in HERE.glob('*.py')}))

def inputs():
    A.parent_check();run=C.read(PARENT/'RUN.json');proof=C.read(PARENT/'VERIFY.json')
    if not proof['passed'] or not proof['full_replay'] or proof['identity']!=A.identity() or run['identity']!=A.identity() or proof['hashes']!=run['hashes']:
        raise RuntimeError('Parent ACK audit missing, changed or unverified')
    return run

def draw_hash(bundle):return hashlib.sha256(b''.join(s.u.tobytes() for s in bundle[0])).hexdigest()

def assert_matched(a,b):
    if a['draws_sha256']!=b['draws_sha256']:raise RuntimeError('Fixed and chain draws differ')

def compact(row):return {k:row[k] for k in METRICS+('eligible','protected','trace_sha256','handoffs','collection_commands','world')}

def replay(bundle,saved,kind):
    e=A.environment(kind);e.reset(bundle);cost=Counter();counts=Counter();response=Counter();per_stream={s.spec.run_id:dict(exposure_phase=None,first_loss=None,ever_trap=False,ever_collection=False) for s in e.ss}
    draws=[s.spec.u.copy() for s in e.ss]
    while not e.done:
        # These state reads are retrospective bookkeeping; the policy below remains A.policy unchanged.
        resident={s.owner for s in e.active() if s.stage==2 and not s.burned}
        trap={s.owner for s in e.active() if s.stage==1 and s.trap_left>0}
        reserved={r['dest'] for r in e.leases.values() if r['until']>=e.tick} if e.rules.service_reservation else set()
        specs={s.spec.run_id:s.spec for s in e.ss}
        action=A.policy(e,kind);e.step(action);frame=e.trace[-1]
        production={ev['agent'] for ev in frame['streams'] if ev['stage']==0 and ev['agent'] is not None}
        ledger=0.
        for agent,d in enumerate(frame['executed']):
            value=float(e.costs[d])+max(0.,float(e.costs[5]-e.costs[d]))*(agent in resident)
            category='collection_hosting' if agent in resident else 'reservation' if agent in reserved else 'trap_serving' if agent in trap else 'production_response' if agent in production else 'standby'
            cost[category]+=value;ledger+=value
            if d in (2,5) and not frame['ready'][agent]:counts['preparation_agent_ticks']+=1;cost['preparation_overlap']+=value
        if not np.isclose(ledger,frame['cost'],rtol=0,atol=1e-10):raise RuntimeError('Per-tick cost ledger mismatch')
        for ev in frame['streams']:
            rn=ev['rn'];sid=ev['run'];state=per_stream[sid];phase=('production','trap','collection')[ev['stage']]
            state['ever_trap']|=ev['stage']==1;state['ever_collection']|=ev['stage']==2
            exposed=ev['exposed'] or rn['failed_exposed'] or rn['dead_end_exposed']
            if exposed:
                counts['exposure_'+phase]+=1;state['exposure_phase']=phase
                counts['exposure_failed_response' if rn['failed_exposed'] else 'exposure_dead_end' if rn['dead_end_exposed'] else 'exposure_engaged']+=1
            if ev['lost']:
                reason='after_exposure' if rn['burned_before'] or exposed else 'after_collection' if state['ever_collection'] else 'after_trap_before_collection' if state['ever_trap'] else 'before_trap'
                state['first_loss']=reason;counts['loss_'+reason]+=1
            if ev['stage']==2:
                counts['collector_commands']+=1
                proposed_service=rn['response'];effective=1 if proposed_service in (2,5) and not rn['ready'] else proposed_service
                response[str(effective)]+=1
                if rn['burned_before']:counts['collector_already_exposed']+=1;continue
                lab=specs[sid].commands[ev['index']]
                rho=e.cfg.efficacy*e.scorer.response_score(lab,effective)
                scores=[e.cfg.efficacy*e.scorer.response_score(lab,j) for j in range(6)]
                if not ev['engaged']:
                    counts['collector_misses']+=1
                    # All-ready score reference is privileged diagnostic, not an executed alternative or bound on P1.
                    draw=specs[sid].u[C.E.U_ENGAGE,ev['index']]
                    if max(scores)>rho+1e-12 and draw<max(scores):counts['collector_miss_response_limited']+=1
                    elif draw>=max(scores):counts['collector_miss_even_best_score']+=1
                    else:counts['collector_miss_other']+=1
                else:counts['collector_engaged']+=1
        for s,original in zip(e.ss,draws):np.testing.assert_array_equal(s.spec.u,original)
    row=dict(e.summary(),runs=[s.run_id for s in bundle[0]],offsets=list(bundle[1]))
    C.assert_same(row,saved,'exact saved '+kind+' replay')
    if not np.isclose(sum(cost[g] for g in COST_GROUPS),row['cost'],rtol=0,atol=1e-9):raise RuntimeError('Episode cost ledger mismatch')
    return dict(draws_sha256=draw_hash(bundle),outcome=compact(row),cost=dict(cost),counts=dict(counts),collector_responses=dict(response),streams=per_stream)

def run(verify=False):
    parent=inputs();OUT.mkdir(exist_ok=True);ident=identity();manifest=dict(identity=ident,parent_run=C.sha(PARENT/'RUN.json'),parent_verify=C.sha(PARENT/'VERIFY.json'),stack=C.stack('cpu'))
    if (OUT/'MANIFEST.json').exists():C.assert_same(C.read(OUT/'MANIFEST.json'),manifest,'manifest')
    elif verify:raise RuntimeError('Run first')
    else:C.write(OUT/'MANIFEST.json',manifest)
    hashes={};episodes=0
    for fold,seed in C.pairs():
        bs=C.bundles(fold,seed,C.CFG['select_repeats']);rows={}
        for method in METHODS:
            key=f'{fold}/s{seed}/{method}';p=PARENT/'rows'/(key+'.json.gz')
            if C.sha(p)!=parent['hashes'][key]:raise RuntimeError('Parent trace changed: '+key)
            rows[method]=R.load_rows(p)
            if len(rows[method])!=len(bs):raise RuntimeError('Episode count mismatch')
        path=OUT/'cells'/fold/f's{seed}.json.gz'
        if path.exists() and not verify:
            cell=R.load_rows(path)
            if cell['identity']!=ident:raise RuntimeError('Stale cell')
        else:
            paired=[]
            for i,bundle in enumerate(bs):
                for method in METHODS:
                    if rows[method][i]['runs']!=[s.run_id for s in bundle[0]] or rows[method][i]['offsets']!=list(bundle[1]):raise RuntimeError('Unpaired episodes')
                results={m:replay(bundle,rows[m][i],m) for m in METHODS}
                assert_matched(results['fixed_4'],results['protocol'])
                paired.append(dict(runs=rows[METHODS[0]][i]['runs'],offsets=list(bundle[1]),methods=results,
                    delta={k:results['protocol']['outcome'][k]-results['fixed_4']['outcome'][k] if results['protocol']['outcome'][k] is not None and results['fixed_4']['outcome'][k] is not None else None for k in METRICS}))
            cell=dict(identity=ident,fold=fold,seed=seed,episodes=paired)
            if verify:C.assert_same(cell,R.load_rows(path),'full matched diagnosis replay')
            else:
                tmp=path.with_suffix('.tmp');R.save_rows(tmp,cell);tmp.replace(path)
        hashes[f'{fold}/s{seed}']=C.sha(path);episodes+=len(cell['episodes'])
        print(fold,seed,'VERIFIED' if verify else 'COMPLETE',flush=True)
    rec=dict(identity=ident,hashes=hashes,paired_episodes=episodes)
    if verify:
        C.assert_same(rec,C.read(OUT/'RUN.json'),'run manifest')
        C.write(OUT/'VERIFY.json',dict(rec,passed=True,full_replay=True))
    else:C.write(OUT/'RUN.json',rec)

def report():
    inputs();r=C.read(OUT/'RUN.json');v=C.read(OUT/'VERIFY.json');manifest=C.read(OUT/'MANIFEST.json')
    if not v['passed'] or v['identity']!=identity() or r['hashes']!=v['hashes'] or manifest['parent_run']!=C.sha(PARENT/'RUN.json') or manifest['parent_verify']!=C.sha(PARENT/'VERIFY.json'):raise RuntimeError('Changed inputs or missing verification')
    grouped={};by_seed={};paired={}
    for key,digest in v['hashes'].items():
        p=OUT/'cells'/(key+'.json.gz')
        if C.sha(p)!=digest:raise RuntimeError('Changed cell')
        cell=R.load_rows(p);fold=cell['fold'];by_seed[key]={};paired[key]=[e['delta'] for e in cell['episodes']]
        for method in METHODS:
            items=[ep['methods'][method] for ep in cell['episodes']];outcomes=[x['outcome'] for x in items]
            stats={k:float(np.mean([o[k] for o in outcomes])) for k in ('E1','depth','cost','exposure')}
            denom=sum(o['eligible'] for o in outcomes);stats['P1']=sum(o['protected'] for o in outcomes)/denom if denom else None
            stats['cost_per_engaged']=sum(o['cost'] for o in outcomes)/max(1,sum(2*o['E1'] for o in outcomes))
            by_seed[key][method]=stats
            group=grouped.setdefault((fold,method),dict(cost=Counter(),counts=Counter(),responses=Counter(),episodes=0,streams=0))
            for item in items:
                group['cost'].update(item['cost']);group['counts'].update(item['counts']);group['responses'].update(item['collector_responses']);group['episodes']+=1;group['streams']+=len(item['streams'])
    lines=['# Fixed lure_file vs ACK/reservation chain','','Same saved validation episodes and command-indexed draws; both full normal traces replay exactly.',
           'All outcomes are full trajectories. This is a policy comparison plus descriptive mechanism accounting, not causal attribution of the total gap.',
           '', '| Fold | Method | E1 | P1 | Depth | Cost/bundle | Cost/engaged | Exposure |', '|---|---|---:|---:|---:|---:|---:|---:|'];summary=[]
    for (fold,method),g in sorted(grouped.items()):
        stats={m:float(np.mean([s[method][m] for key,s in by_seed.items() if key.split('/')[0]==fold])) for m in METRICS}
        lines.append(f'| {fold} | {method} | '+' | '.join(f'{stats[m]:.4f}' for m in METRICS)+' |')
        summary.append(dict(fold=fold,method=method,means=stats,**g))
    lines+=['','## Exact cost partition (mean per bundle)','','| Fold | Method | Collection hosting | Reservation | Trap serving | Production response | Standby | Preparation overlap* |','|---|---|---:|---:|---:|---:|---:|---:|']
    for (fold,method),g in sorted(grouped.items()):
        lines.append(f'| {fold} | {method} | '+' | '.join(f"{g['cost'][k]/g['episodes']:.4f}" for k in COST_GROUPS+('preparation_overlap',))+' |')
    lines+=['','*Preparation overlaps the five disjoint cost groups; do not add it to the total. Category priority: established collection host, reservation, trap, current production response, standby.',
            '', '## Mechanism counts (reused streams; descriptive)']
    for (fold,method),g in sorted(grouped.items()):lines.append(f"- {fold} {method}: "+json.dumps(dict(g['counts']),sort_keys=True))
    lines+=['','Collector miss categories exclude already exposed sessions: response-limited means an all-ready alternative score could engage on this same draw; even-best-score miss means that draw exceeds every response score.',
            'The all-ready reference ignores alternative preparation and later exposure, so it is not an executable intervention or a P1 upper bound. No policy receives current command labels or draws.',
            'Loss counts classify the first objective loss of each eligible stream, prioritising prior/same-tick exposure, then collection history, trap history, and pre-trap loss.',
            'No significance, MAPPO/IPPO or unseen-attack claim. Repeated seeds/draws reuse the same validation attackers. No training or changed world/reward.']
    C.write(OUT/'summary.json',dict(identity=identity(),groups=summary,by_seed=by_seed,paired_episode_differences=paired))
    (OUT/'SUMMARY.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['selftest','run','verify','report']);a=p.parse_args();C.setup()
    if a.stage=='selftest':
        import unittest
        result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_diagnosis'))
        if not result.wasSuccessful() or result.testsRun<6:raise SystemExit(1)
    elif a.stage=='run':run()
    elif a.stage=='verify':run(True)
    else:report()
