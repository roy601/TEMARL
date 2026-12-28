"""PC2 entry point. Every numerical execution and acceptance test is performed on PC2."""
import argparse
import gzip
import json
import tempfile
import unittest
import sys
from pathlib import Path

from role_common import A,CFG,HP,HERE,REPO,OUT,M,T,cells,code_id,encoder,plan,dest,sha,setup,stack,write,bundles,assert_same
from world import Bank,D,LOCAL,GDIM
from learning import Learners,Interrupted,train_cell,verify_cell,checked_load,aggregate,evaluate,save_rows
import audit
import numpy as np
import torch

sys.path.append(str(REPO/'EEMARL v2 pilot (exploratory)'/'concurrent_training'))
import pool


def legacy_verify(device):
    """Reproduce the frozen v0.1 controls without rewriting ANY original artifact."""
    source=HERE/'results'
    pin=json.loads((HERE/'analysis_v0_2'/'trace_accounting.json').read_text(encoding='utf-8'))
    from inspect_saved import json_sha
    if (json_sha(source/'AUDIT.json')!=pin['source_audit_canonical_sha256'] or
            json_sha(source/'AUDIT_VERIFY.json')!=pin['source_verify_canonical_sha256']):
        raise RuntimeError('Frozen original audit identity changed')
    old=json.loads((source/'AUDIT.json').read_text(encoding='utf-8'))
    enc=json.loads((source/'PREFLIGHT.json').read_text(encoding='utf-8'))['encoders']
    episodes=0
    for f in CFG['folds']:
        for s in CFG['seeds']:
            model,rec=encoder(f,s)
            if rec['checkpoint_sha256']!=enc[f'{f}/s{s}']['sha256']:
                raise RuntimeError('Original audit encoder changed: '+f+f'/s{s}')
            bank=Bank(model);bs=bundles(f,s,CFG['select_repeats'])
            for key,digest in sorted(old['hashes'].items()):
                if not key.startswith(f'{f}/s{s}/'):continue
                p=source/'audit_rows'/Path(key+'.json.gz')
                if sha(p)!=digest:raise RuntimeError('Frozen original row changed: '+key)
                saved=json.loads(gzip.decompress(p.read_bytes()))
                assert_same(audit.play(bank,bs,key.split('/')[-1],legacy=True),saved,'original/'+key)
                episodes+=len(saved)
            print('ORIGINAL V0.1 FULL REPLAY PASS',f,s,flush=True)
    if episodes!=pin['verified_episodes']:raise RuntimeError('Original replay coverage mismatch')
    write(OUT/'LEGACY_VERIFY.json',{'passed':True,'code':code_id(),'episodes':episodes,
        'source_audit_canonical_sha256':pin['source_audit_canonical_sha256'],'stack':stack(device)})


def preflight(device):
    if device=='cuda' and not torch.cuda.is_available():raise RuntimeError('CUDA is unavailable')
    if len(plan())!=24 or CFG['ticks']%(CFG['n_envs']*CFG['rollout']):raise RuntimeError('Invalid cell/budget plan')
    records={}
    for fold in CFG['folds']:
        for seed in CFG['seeds']:
            model,rec=encoder(fold,seed)
            if not any(s.p1 for b in bundles(fold,seed,1) for s in b[0]):
                raise RuntimeError('No protection-eligible validation streams')
            records[f'{fold}/s{seed}']={'checkpoint':rec['checkpoint'],'sha256':rec['checkpoint_sha256']}
            print('VERIFIED ORIGINAL ENCODER',fold,seed,rec['checkpoint'],flush=True)
    write(OUT/'PREFLIGHT.json',{'code':code_id(),'stack':stack(device),'encoders':records,
        'actor':'eemarl.fusion.gmu.GatedActor, one shared actor, six outputs',
        'critic':'original mappo_cmd.Critic, one shared critic; input adapter differs by learner',
        'hp':HP,'local_dim':LOCAL,'global_dim':GDIM,'cells':len(plan())})


def smoke(device):
    oldcfg,oldhp=CFG.copy(),HP.copy()
    CFG.update(ticks=16,n_envs=2,rollout=4,select_repeats=1,report_repeats=1)
    HP.update(n_envs=2,rollout_len=4,ppo_epochs=1,n_evals=2)
    try:
        with tempfile.TemporaryDirectory(prefix='role_v1_smoke_') as td:
            root=Path(td)
            for arm in CFG['arms']:
                f,s=CFG['folds'][0],CFG['seeds'][0]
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
                    if vars(aa['vnorm'])!=vars(bb['vnorm']):raise RuntimeError('ValueNorm resume mismatch')
                print('ALL SMOKE/RESUME/REPLAY CHECKS PASS',arm,flush=True)
    finally:CFG.clear();CFG.update(oldcfg);HP.clear();HP.update(oldhp)
    write(OUT/'SMOKE.json',{'passed':True,'code':code_id(),'stack':stack(device),'arms':CFG['arms']})


def job(item):
    setup();a,f,s,device=item
    hb=OUT/'heartbeats'/f'{a}_{f}_{s}.json'
    return train_cell(a,f,s,device,heartbeat=lambda **kw:pool.try_write_heartbeat(hb,**kw))


def run(device,workers):
    for name in ('SELFTEST','SMOKE','LEGACY_VERIFY','AUDIT','AUDIT_VERIFY'):
        r=json.loads((OUT/f'{name}.json').read_text())
        if not r['passed'] or r['code']!=code_id():raise RuntimeError('Acceptance gate missing/failed/stale: '+name)
        if name in ('SMOKE','LEGACY_VERIFY') and r['stack']!=stack(device):raise RuntimeError('Acceptance stack mismatch')
    preflight(device)
    manifest={'code':code_id(),'stack':stack(device),'plan':plan()}
    manifest=json.loads(json.dumps(manifest))
    if (OUT/'MANIFEST.json').exists() and json.loads((OUT/'MANIFEST.json').read_text())!=manifest:
        raise RuntimeError('Existing results belong to another version/stack. Preserve them.')
    write(OUT/'MANIFEST.json',manifest)
    items=[(*j,device) for j in plan()]
    def report(kind,text):
        print(kind,text,flush=True)
        with (OUT/'run.log').open('a',encoding='utf-8') as f:f.write(kind+' '+text+'\n')
    with pool.single_writer(OUT/'.writer.lock'):
        tally=pool.run_jobs(items,'run_role:job',workers,report,
            names=[f'{a}/{f}/s{s}' for a,f,s,_ in items],status_every=60,extra_paths=[HERE],
            heartbeat_of=lambda i:OUT/'heartbeats'/f'{items[i][0]}_{items[i][1]}_{items[i][2]}.json')
    if tally.get('failed',0) or tally.get('done',0)+tally.get('skip',0)!=24:
        raise RuntimeError('Some cells failed. Same script resumes finished cells/updates.')


def verify(device,rerun):
    audit.run(rerun=True)
    hashes={}
    for a,f,s in plan():
        verify_cell(a,f,s,device,rerun=rerun)
        hashes[f'{a}/{f}/s{s}']=sha(dest(a,f,s)/'result.json')
        print('VERIFIED',a,f,s,flush=True)
    # All rules on the exact fresh reporting bundles of EVERY learner seed.
    controls={}
    for f in CFG['folds']:
        for s in CFG['seeds']:
            model,_=encoder(f,s);bank=Bank(model);bs=bundles(f,s,CFG['report_repeats'],True)
            for kind in ('fixed_1','local_greedy','protocol','no_handoffs','idle_fixed_1','idle_local_greedy',
                         'legacy_protocol','protocol_idle_only','protocol_legacy_offers'):
                rows=audit.play(bank,bs,kind);p=OUT/'matched_rules'/f/f's{s}'/f'{kind}.json.gz'
                p.parent.mkdir(parents=True,exist_ok=True);save_rows(p,rows)
                controls[f'{f}/s{s}/{kind}']={'summary':aggregate(rows),'sha256':sha(p)}
    write(OUT/'MATCHED_RULES.json',{'code':code_id(),'controls':controls})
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
    controls=json.loads((OUT/'MATCHED_RULES.json').read_text())['controls']
    lines=['# Role-separated CAM-LDS: original v1 network/PPO components','',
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
    (OUT/'SUMMARY.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    write(OUT/'summary.json',{'code':code_id(),'cells':rows,'matched_rules':controls})
    print('\n'.join(lines),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['selftest','preflight','smoke','legacy_verify','audit','audit_verify','gate','run','verify','summary'])
    p.add_argument('--device',choices=['cpu','cuda'],default='cuda');p.add_argument('--workers',type=int,default=4)
    p.add_argument('--rerun',action='store_true');a=p.parse_args();setup();OUT.mkdir(exist_ok=True)
    if a.stage=='selftest':
        suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_role.py')
        with (OUT/'SELFTEST_OUTPUT.txt').open('w',encoding='utf-8') as f:
            class Tee:
                def write(self,value):sys.stderr.write(value);f.write(value)
                def flush(self):sys.stderr.flush();f.flush()
                def isatty(self):return False
            r=unittest.TextTestRunner(verbosity=2,stream=Tee()).run(suite)
        if not r.testsRun or not r.wasSuccessful():raise SystemExit(1)
        write(OUT/'SELFTEST.json',{'passed':True,'code':code_id(),'tests':r.testsRun})
    elif a.stage=='preflight':preflight(a.device)
    elif a.stage=='smoke':smoke(a.device)
    elif a.stage=='legacy_verify':legacy_verify(a.device)
    elif a.stage=='audit':audit.run()
    elif a.stage=='audit_verify':audit.run(rerun=True)
    elif a.stage=='gate':
        r=json.loads((OUT/'AUDIT.json').read_text())
        if r['code']!=code_id():raise RuntimeError('Stale audit')
        print('COORDINATION GATE:',r['passed'],flush=True)
        if not r['passed']:raise SystemExit(3)
    elif a.stage=='run':run(a.device,a.workers)
    elif a.stage=='verify':verify(a.device,a.rerun)
    elif a.stage=='summary':summary()


if __name__=='__main__':
    try:main()
    except Exception:
        import datetime,traceback
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'LAST_ERROR.txt').write_text(datetime.datetime.now(datetime.timezone.utc).isoformat()+'\n'+
            ' '.join(sys.argv)+'\n'+traceback.format_exc(),encoding='utf-8')
        raise
