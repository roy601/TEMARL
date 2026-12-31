"""Version 0.3. Six independent cloning gates before any on-policy updates."""
import argparse,sys,json,tempfile,unittest,gzip
from pathlib import Path
from bc import (ROOT as HERE,BASE,OUT,CFG,HP,SPEC,PAIRS,REPO,identity as code_id,
                encoder,setup,stack,plan,write,sha,assert_same,gate,clone_pair,pair,aggregate,Bank,bundles)
from role_common import dest as locate,OUT as OLD,code_id as parent_identity
from warm import train_cell,verify_cell,checked_load,Interrupted,save_rows
from world import LOCAL,GDIM,D
import numpy as np
import torch
import audit
from bc import require_audit,Network,teach


def dest(a,f,s,root=OUT):return locate(a,f,s,root)


sys.path.append(str(REPO/'EEMARL v2 pilot (exploratory)'/'concurrent_training'))
import pool


def preflight(device):
    if device=='cuda' and not torch.cuda.is_available():raise RuntimeError('CUDA is unavailable')
    if len(plan())!=24 or CFG['ticks']%(CFG['n_envs']*CFG['rollout']):raise RuntimeError('Invalid cell/budget plan')
    require_audit()
    previous=json.loads((OLD/'VERIFY.json').read_text())
    if not previous['passed'] or not previous['full_replay'] or previous['cells']!=24 or previous['code']!=parent_identity():
        raise RuntimeError('Original v0.2 comparison unverified')
    for a,f,s in plan():
        if sha(dest(a,f,s,OLD)/'result.json')!=previous['result_hashes'][f'{a}/{f}/s{s}']:
            raise RuntimeError('Old control identity mismatch')
    records={}
    for fold in CFG['folds']:
        for seed in CFG['seeds']:
            model,rec=encoder(fold,seed)
            if not any(s.p1 for b in bundles(fold,seed,1) for s in b[0]):
                raise RuntimeError('No protection-eligible validation streams')
            prior=json.loads((OLD/'PREFLIGHT.json').read_text())['encoders'][f'{fold}/s{seed}']
            if rec['checkpoint_sha256']!=prior['sha256']:
                raise RuntimeError(f'Frozen v0.2 encoder changed for {fold}/s{seed}')
            records[f'{fold}/s{seed}']={'checkpoint':rec['checkpoint'],'sha256':rec['checkpoint_sha256']}
            print('VERIFIED ORIGINAL ENCODER',fold,seed,rec['checkpoint'],flush=True)
    write(OUT/'PREFLIGHT.json',{'code':code_id(),'stack':stack(device),'encoders':records,
        'actor':'eemarl.fusion.gmu.GatedActor, one shared actor, six outputs',
        'critic':'original mappo_cmd.Critic, one shared critic; input adapter differs by learner',
        'hp':HP,'local_dim':LOCAL,'global_dim':GDIM,'cells':len(plan())})


def headroom(bank,draws):
    """Privileged compatibility reference. Future inputs never enter demonstrations or PPO."""
    env=Network(bank)
    rows=[]
    for b in draws:
        env.reset(b)
        while not env.done:
            a=teach(env.local(),env.scorer)
            # The hidden command ABOUT TO EXECUTE is one step ahead of the local history.
            for i in np.flatnonzero(np.isin(a,(3,4))):
                labels=[v.spec.commands[v.t] for v in env.active() if v.stage==1 and v.owner==i]
                if labels:
                    a[i]=max((3,4),key=lambda d:(sum(env.scorer.response_score(l,d) for l in labels),-d))
            env.step(a)
        rows.append(env.summary())
    return aggregate(rows)


def probe():
    result={}
    for f,s in PAIRS:
        model,_=encoder(f,s)
        bank=Bank(model);draws=bundles(f,s,CFG['select_repeats'])
        result[f'{f}/s{s}']=dict(protocol=aggregate(audit.play(bank,draws,'protocol')),
            privileged_lure=headroom(bank,draws))
    write(OUT/'HEADROOM.json',dict(code=code_id(),pairs=result,
          scope='Upcoming command for lure choice only. Nondeployable diagnostic, no upper bound or selection use.'))


def smoke(device):
    code_id.cache_clear()
    oldcfg,oldhp,oldspec=CFG.copy(),HP.copy(),SPEC.copy()
    SPEC.update(episodes=3,epochs=2,warmup=1,release_fraction=.75)
    CFG.update(ticks=16,n_envs=2,rollout=4,select_repeats=1,report_repeats=1)
    HP.update(n_envs=2,rollout_len=4,ppo_epochs=1,n_evals=2)
    try:
        with tempfile.TemporaryDirectory(prefix='role_bc_smoke_') as td:
            root=Path(td)
            import shutil
            f,s=CFG['folds'][0],CFG['seeds'][0]
            clone_pair(f,s,device,root/'whole')
            shutil.copytree(root/'whole'/'bc',root/'resumed'/'bc')
            for arm in CFG['arms']:
                train_cell(arm,f,s,device,root=root/'whole')
                verify_cell(arm,f,s,device,root=root/'whole',rerun=True)
                try:train_cell(arm,f,s,device,root=root/'resumed',stop_after_update=1)
                except Interrupted:pass
                else:raise RuntimeError('Smoke failed to interrupt')
                train_cell(arm,f,s,device,root=root/'resumed')
                rr=verify_cell(arm,f,s,device,root=root/'resumed',rerun=True)
                whole=json.loads((dest(arm,f,s,root/'whole')/'result.json').read_text())
                if rr['curve']!=whole['curve'] or rr['summary']!=whole['summary']:
                    raise RuntimeError('Resume result/curve mismatch')
                for filename in ('actor.pt','resume.pt'):
                    aa=checked_load(dest(arm,f,s,root/'whole')/filename)['networks']
                    bb=checked_load(dest(arm,f,s,root/'resumed')/filename)['networks']
                    for kind in ('actors','critics'):
                        if any(not torch.equal(v,bb[kind][k]) for k,v in aa[kind].items()):
                            raise RuntimeError('Exact resume tensor mismatch')
                    if filename=='resume.pt':
                        original=checked_load(dest(arm,f,s,root/'whole')/'actor_initial.pt')['networks']['actors']
                        if all(torch.equal(v,original[k]) for k,v in aa['actors'].items()):
                            raise RuntimeError('Smoke actor never updated after warm-up')
                    if vars(aa['vnorm'])!=vars(bb['vnorm']):raise RuntimeError('ValueNorm resume mismatch')
                print('ALL SMOKE/RESUME/REPLAY CHECKS PASS',arm,flush=True)
    finally:CFG.clear();CFG.update(oldcfg);HP.clear();HP.update(oldhp);SPEC.clear();SPEC.update(oldspec);code_id.cache_clear()
    write(OUT/'SMOKE.json',{'passed':True,'code':code_id(),'stack':stack(device),'arms':CFG['arms']})


def job(item):
    setup();a,f,s,device=item
    hb=OUT/'heartbeats'/f'{a}_{f}_{s}.json'
    return train_cell(a,f,s,device,heartbeat=lambda **kw:pool.try_write_heartbeat(hb,**kw))


def run(device,workers):
    require_gate(device)
    for name in ('SELFTEST','SMOKE'):
        r=json.loads((OUT/f'{name}.json').read_text())
        if not r['passed'] or r['code']!=code_id():raise RuntimeError('Acceptance gate missing/failed/stale: '+name)
        if name=='SMOKE' and r['stack']!=stack(device):raise RuntimeError('Acceptance stack mismatch')
    preflight(device)
    if not gate(device,True):raise RuntimeError('BC replay rejected')
    manifest={'code':code_id(),'stack':stack(device),'plan':plan(),'gate':sha(OUT/'GATE.json')}
    manifest=json.loads(json.dumps(manifest))
    if (OUT/'MANIFEST.json').exists() and json.loads((OUT/'MANIFEST.json').read_text())!=manifest:
        raise RuntimeError('Existing results belong to another version/stack. Preserve them.')
    write(OUT/'MANIFEST.json',manifest)
    items=[(*j,device) for j in plan()]
    def report(kind,text):
        print(kind,text,flush=True)
        with (OUT/'run.log').open('a',encoding='utf-8') as f:f.write(kind+' '+text+'\n')
    with pool.single_writer(OUT/'.writer.lock'):
        tally=pool.run_jobs(items,'run_bc:job',workers,report,
            names=[f'{a}/{f}/s{s}' for a,f,s,_ in items],status_every=60,extra_paths=[HERE],
            heartbeat_of=lambda i:OUT/'heartbeats'/f'{items[i][0]}_{items[i][1]}_{items[i][2]}.json')
    if tally.get('failed',0) or tally.get('done',0)+tally.get('skip',0)!=24:
        raise RuntimeError('Some cells failed. Same script resumes finished cells/updates.')


def verify(device,rerun):
    require_gate(device)
    if not gate(device,True):raise RuntimeError('BC verification failed')
    hashes={}
    for a,f,s in plan():
        verify_cell(a,f,s,device,rerun=rerun)
        hashes[f'{a}/{f}/s{s}']=sha(dest(a,f,s)/'result.json')
        print('VERIFIED',a,f,s,flush=True)
    # Require identical paired report streams across teacher and learners.
    # Fresh reports are accessed only after selection.
    # All rules on the exact fresh reporting bundles of EVERY learner seed.
    controls={}
    for f in CFG['folds']:
        for s in CFG['seeds']:
            model,_=encoder(f,s);bank=Bank(model);bs=bundles(f,s,CFG['report_repeats'],True)
            for kind in ('fixed_1','local_greedy','protocol','no_handoffs','idle_fixed_1','idle_local_greedy',
                         'legacy_protocol','protocol_idle_only','protocol_legacy_offers'):
                rows=audit.play(bank,bs,kind);p=OUT/'matched_rules'/f/f's{s}'/f'{kind}.json.gz'
                p.parent.mkdir(parents=True,exist_ok=True);save_rows(p,rows)
                if kind=='protocol':
                    for arm in CFG['arms']:
                        learner_rows=json.loads(gzip.decompress((dest(arm,f,s)/'rows.json.gz').read_bytes()))
                        assert_same([(r['runs'],r['offsets']) for r in rows],
                                    [(r['runs'],r['offsets']) for r in learner_rows],'matched streams')
                controls[f'{f}/s{s}/{kind}']={'summary':aggregate(rows),'sha256':sha(p)}
    write(OUT/'MATCHED_RULES.json',{'code':code_id(),'controls':controls})
    for key,ctr in controls.items():
        if sha(OUT/'matched_rules'/(key+'.json.gz'))!=ctr['sha256']:raise RuntimeError('Rule artifact corrupted')
    for fold,seed in PAIRS:
        g=[dest(a,fold,seed) for a in CFG['arms']]
        initial=[json.loads((d/'result.json').read_text())['controls']['initial']['summary'] for d in g]
        if any(v!=initial[0] for v in initial):raise RuntimeError('Unequal BC control evaluations')
    write(OUT/'VERIFY.json',{'passed':True,'full_replay':rerun,'code':code_id(),'cells':24,
        'result_hashes':hashes,'matched_sha256':sha(OUT/'MATCHED_RULES.json'),'stack':stack(device)})


def summary():
    proof=json.loads((OUT/'VERIFY.json').read_text())
    if not proof['passed'] or not proof['full_replay'] or proof['code']!=code_id():
        raise RuntimeError('Full verification required')
    rows=[]
    for a,f,s in plan():
        p=dest(a,f,s)/'result.json'
        if sha(p)!=proof['result_hashes'][f'{a}/{f}/s{s}']:raise RuntimeError('Result changed since verification')
        rows.append(json.loads(p.read_text()))
    if sha(OUT/'MATCHED_RULES.json')!=proof['matched_sha256']:raise RuntimeError('Matched controls changed')
    controls=json.loads((OUT/'MATCHED_RULES.json').read_text())['controls']
    lines=['# Role network v0.3: protocol BC then PPO','',
        'Exploratory validation only. S2/S3, three seeds; reused attacks, fresh draws. '
        'v1 IPPO is PARAMETER-SHARED with a local critic, not four independent networks. '
        'Input meanings adapt to this environment. CF adds simulator work. '
        'Cost/engaged is the primary efficiency metric; total cost is shown separately.', '',
        '| Fold | Arm/control | Checkpoint | E1 | P1 | Depth | Actual cost/bundle | Cost/engaged |',
        '|---|---|---|---:|---:|---:|---:|---:|']
    def line(f,a,label,stats):
        m={k:float(np.mean([r[k] for r in stats])) for k in ('E1','P1','depth','cost','cost_per_engaged')}
        return '| '+f+' | '+a+' | '+label+' | '+' | '.join(f'{v:.4f}' for v in m.values())+' |'
    for f in CFG['folds']+['overall']:
        fs=CFG['folds'] if f=='overall' else [f]
        for a in CFG['arms']:
            rr=[r for r in rows if r['arm']==a and r['fold'] in fs]
            for label in ('initial','final','selected'):
                stats=[r['summary'] if label=='selected' else r['controls'][label]['summary'] for r in rr]
                lines.append(line(f,a,label,stats))
        for k in ('fixed_1','local_greedy','protocol','no_handoffs','idle_fixed_1','idle_local_greedy',
                  'legacy_protocol','protocol_idle_only','protocol_legacy_offers'):
            lines.append(line(f,k,'matched rule',[controls[f'{ff}/s{s}/{k}']['summary'] for ff in fs for s in CFG['seeds']]))
    lines+=['','## Selected updates and compute','',
        '| Arm | Fold | Seed | Selected update | On-policy ticks | Commands | CF steps | Seconds |',
        '|---|---|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        lines.append(f"| {r['arm']} | {r['fold']} | {r['seed']} | {r['selected_update']} | {r['on_policy_ticks']} | "
                     f"{r['processed_commands']} | {r['counterfactual_steps']} | {r['seconds']:.1f} |")
    lines+=['','## All paired selected-policy differences','',
        '| Fold | Contrast | E1: seeds 0/1/2 | P1: seeds 0/1/2 | Depth: seeds 0/1/2 | Actual cost: seeds 0/1/2 |',
        '|---|---|---|---|---|---|']
    by={(r['arm'],r['fold'],r['seed']):r for r in rows}
    for f in CFG['folds']:
        for a,b in [('v1_MAPPO','v1_IPPO'),('v1_MAPPO_CF','v1_IPPO_CF'),('v1_MAPPO_CF','v1_MAPPO'),('v1_IPPO_CF','v1_IPPO')]:
            ds=[' / '.join(f"{by[a,f,s]['summary'][m]-by[b,f,s]['summary'][m]:+.4f}" for s in CFG['seeds'])
                for m in ('E1','P1','depth','cost')]
            lines.append('| '+f+' | '+a+' minus '+b+' | '+' | '.join(ds)+' |')
    lines+=['','No significance or guaranteed superiority claim. Stage-2 collection requires actions from distinct agents, '
             'but independent learners can still discover coordinated policies. A feasibility gate against tested rules '
             'is not a mathematical lower bound on every noncommunicating policy.']

    comparisons(lines,rows,controls)
    write(OUT/'summary.json',{'code':code_id(),'cells':rows,'matched_rules':controls})
    (OUT/'SUMMARY.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('\n'.join(lines),flush=True)



def comparisons(lines,rows,controls):
    lines+=['','## PPO contribution on matched report draws',
        'All four margins required separately on each fold mean. Update zero means the BC clone was retained. '
        'Lower cost/engaged is better. This is exploratory, with a synthetic 29-node graph and full-image decoy assumption. '
        'IPPO_CF is diagnostic only. The protocol sacrifices efficiency relative to idle_fixed_1.', '',
        '| Fold | Arm | BC retained | Handoffs | Collection commands | E1 gain vs rule | P1 gain | Depth gain | Cost/engaged change | All margins |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---|']
    detail={}
    for a in CFG['arms']:
        passed=[]
        for f in CFG['folds']:
            group=sorted([r for r in rows if r['fold']==f and r['arm']==a],key=lambda r:r['seed'])
            def avg(z):return {k:float(np.mean([v[k] for v in z])) for k in z[0] if k in
                               ('E1','P1','depth','cost_per_engaged','handoffs','collection_commands')}
            teacher=[controls[f"{f}/s{r['seed']}/protocol"]['summary'] for r in group]
            baseline=avg(teacher);policy=avg([r['summary'] for r in group])
            flags=audit.metric_checks(policy,baseline)
            retained=sum(r['selected_update']==0 for r in group)
            ok=all(flags.values()) and retained<len(group)
            passed.append(ok)
            lines.append(f"| {f} | {a} | {retained}/3 | {policy['handoffs']:.3f} | {policy['collection_commands']:.3f} | "
                f"{policy['E1']-baseline['E1']:+.3f} | {policy['P1']-baseline['P1']:+.4f} | "
                f"{policy['depth']-baseline['depth']:+.3f} | {policy['cost_per_engaged']/baseline['cost_per_engaged']-1:+.2%} | {ok} |")
            detail[f'{a}/{f}']=dict(checks=flags,retained=retained,paired=[
                dict(seed=r['seed'],**{k:r['summary'][k]-t[k] for k in baseline}) for r,t in zip(group,teacher)])
        detail[a]=dict(both_folds=all(passed))
    lines+=['','## Coordination retention (mean per bundle)','',
        '| Arm | Policy | Handoffs | Collection commands | E1 | P1 |','|---|---|---:|---:|---:|---:|']
    for a in CFG['arms']:
        for label in ('initial','final','selected','muted','no_handoffs'):
            group=[r['controls'][label]['summary'] if label in ('initial','final') else
                r['summary' if label=='selected' else label] for r in rows if r['arm']==a]
            lines.append('| '+a+' | '+label+' | '+' | '.join(f"{np.mean([v[k] for v in group]):.4f}"
                for k in ('handoffs','collection_commands','E1','P1'))+' |')
    lines+=['','## Protocol efficiency and cold-start references','',
        'The idle fixed-low rule was cheaper per engagement in the earlier pilot. '
        'Cold-start rows below use v0.2 selected checkpoints on the same validation draws. '
        'BC demonstration work is additional to the matched PPO budget.', '',
        '| Arm | Previous E1 | Previous P1 | Previous depth | Previous cost/engaged |',
        '|---|---:|---:|---:|---:|']
    for a in CFG['arms']:
        group=[]
        for f,s in PAIRS:
            old=json.loads((dest(a,f,s,OLD)/'result.json').read_text())
            group.append(old['summary'])
        lines.append('| '+a+' | '+' | '.join(f'{np.mean([r[k] for r in group]):.4f}' for k in
            ('E1','P1','depth','cost_per_engaged'))+' |')
    lines+=['','## High service usage and training handoffs','',
        '| Arm | Fold | Seed | High proposals first 5 | High proposals last 20 | Handoffs in training |',
        '|---|---|---:|---:|---:|---:|']
    for r in rows:
        def high(ds):
            counts=np.sum([d['proposed_counts'] for d in ds],axis=0)
            return (counts[2]+counts[5])/counts.sum()
        ds=r['diagnostics']
        lines.append(f"| {r['arm']} | {r['fold']} | {r['seed']} | {high(ds[:5]):.3%} | "
                     f"{high(ds[-20:]):.3%} | {sum(d['handoffs'] for d in ds)} |")
    lines+=['','## CF signal by proposed response (last 20 updates)','',
        '| Arm | Action | Decisions | Immediate mean | Immediate absolute mean | Bootstrap mean | Bootstrap absolute mean |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for a in CFG['arms']:
        if not a.endswith('_CF'):continue
        for i in range(6):
            entries=[d['cf_by_response'][str(i)] for r in rows if r['arm']==a for d in r['diagnostics'][-20:]]
            count=sum(v['count'] for v in entries)
            means=[sum(v['count']*v[k][m] for v in entries if v['count'])/count if count else None
                for k in ('immediate','bootstrap') for m in ('mean','mean_abs')]
            lines.append(f'| {a} | {i} | {count} | '+' | '.join('n/a' if v is None else f'{v:.5f}' for v in means)+' |')
    lines+=['','## PPO versus its own clone on the same report streams','',
        '| Arm | Fold | Checkpoint | E1 change | P1 change | Depth change | Cost/engaged change |',
        '|---|---|---|---:|---:|---:|---:|']
    for arm in CFG['arms']:
        for fold in CFG['folds']:
            group=[r for r in rows if r['arm']==arm and r['fold']==fold]
            for label in ('selected','final'):
                delta=[np.mean([(r['summary'] if label=='selected' else r['controls']['final']['summary'])[m]
                    -r['controls']['initial']['summary'][m] for r in group])
                    for m in ('E1','P1','depth','cost_per_engaged')]
                lines.append(f'| {arm} | {fold} | {label} | '+' | '.join(f'{v:+.5f}' for v in delta)+' |')
    lines+=['','## Total actor training budget','',
            'Six separate training-only BC fits are shared by the arms. Each uses 256 training episodes. Actor and critic LR 0.0005, entropy coefficient 0.01. '
            'Selected policies must independently clear the four teacher margins on both folds for an exploratory gain claim. '
            'Per-cell absolute cost and cold baselines are included above.']
    write(OUT/'CONTRIBUTION.json',detail)


def require_gate(device):
    proof=json.loads((OUT/'GATE_VERIFY.json').read_text())
    data=json.loads((OUT/'GATE.json').read_text())
    if (not proof['passed'] or not data['passed'] or proof['code']!=code_id() or
        proof['digest']!=sha(OUT/'GATE.json') or data['stack']!=stack(device)
        or set(data['pairs'])!={f'{f}/s{s}' for f,s in PAIRS}):
        raise RuntimeError('Unverified or failed gate')
    for f,s in PAIRS:
        folder=pair(f,s);row=data['pairs'][f'{f}/s{s}']
        if not row['passed'] or sha(folder/'actor.pt')!=row['actor'] or sha(folder/'fit.json')!=row['fit']:
            raise RuntimeError('Invalid BC actor or score')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['selftest','preflight','probe','clone','gate','smoke','run','verify','summary'])
    p.add_argument('--device',choices=['cpu','cuda'],default='cuda');p.add_argument('--workers',type=int,default=4)
    a=p.parse_args();setup();OUT.mkdir(exist_ok=True)
    lock=OUT/'IDENTITY.json'
    frozen=json.loads(json.dumps(dict(code=code_id(),stack=stack(a.device))))
    if lock.exists() and json.loads(lock.read_text())!=frozen:
        raise RuntimeError('Preserve existing output: a different source/device stack is present')
    if not lock.exists():
        if a.stage!='selftest':raise RuntimeError('Start with the supplied wrapper')
        write(lock,frozen)
    if a.stage=='selftest':
        suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name) for name in ('test_role','test_bc'))
        r=unittest.TextTestRunner(verbosity=2).run(suite)
        if r.testsRun<42 or not r.wasSuccessful():raise SystemExit(1)
        write(OUT/'SELFTEST.json',dict(code=code_id(),passed=True,tests=r.testsRun))
    elif a.stage=='preflight':preflight(a.device)
    elif a.stage=='probe':probe()
    elif a.stage=='clone':gate(a.device)
    elif a.stage=='gate':
        if not gate(a.device,True):
            print('BC GATE FAILED: skip all PPO cells. See GATE.md.');raise SystemExit(3)
        print('ALL SIX BC GATES REPLAYED AND PASSED')
    elif a.stage=='smoke':
        require_gate(a.device);smoke(a.device)
    elif a.stage=='run':run(a.device,a.workers)
    elif a.stage=='verify':verify(a.device,True)
    elif a.stage=='summary':summary()


if __name__=='__main__':main()
