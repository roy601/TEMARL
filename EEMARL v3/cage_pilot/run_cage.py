"""PC1-only execution entry point. Importing this module does not run experiments."""
import argparse
import gzip
import json
import tempfile
import unittest
from pathlib import Path

from cage_common import A, CFG, HERE, OUT, C, V2, cell_path, encoder, identity, jobs, setup_threads, sha, stack, write
import numpy as np
import torch
from environment import D, GLOBAL, NA, CRITICAL, History
from learning import Interrupted, Learners, aggregate, checked_load, train_cell, verify_cell

# Reuse the already-reviewed permanent spawned-worker pool (no worker recycling).
import sys
sys.path.append(str(V2/'concurrent_training'))
import pool


def preflight(device):
    if device=='cuda' and not torch.cuda.is_available():
        raise RuntimeError('CUDA requested but unavailable')
    if CFG['ticks']%(CFG['n_envs']*CFG['rollout']):
        raise RuntimeError('Training budget is not an exact rollout multiple')
    if len(jobs())!=24: raise RuntimeError('Expected exactly 24 cells')
    records={}
    for fold in CFG['folds']:
        for seed in CFG['seeds']:
            model,rec=encoder(fold,seed)
            parts=C.paths.fingerprint(__import__('mf_folds').parts(__import__('mf_folds').fold_index(fold)))
            records[f'{fold}/s{seed}']={'checkpoint':rec['checkpoint'],
                'sha256':rec['checkpoint_sha256'],'split_identity':parts}
            print(f'ENCODER VERIFIED {fold}/s{seed}: {rec["checkpoint"]}',flush=True)
    write(OUT/'PREFLIGHT.json',{'code':identity(),'stack':stack(device),'encoders':records,
        'actor_local_dim':D,'central_state_dim':GLOBAL,'cells':24,'actions':NA,
        'zone_order':[C.E.POSITIONS[z] for z in C.E.AGENT_ZONE],
        'handoff_links':sorted(__import__('network_sim').LINKS),'critical_service_chains':CRITICAL,
        'base_environment_config':C.cells.config()[0].to_dict(),'pilot_config':CFG})
    return records


def smoke(device):
    # Real trained encoder, scratch outputs only. No production result is accepted.
    old=CFG.copy()
    import mf_bundles as B
    fold,seed=CFG['folds'][0],CFG['seeds'][0]
    count=len(B.triples('select',fold))
    CFG.update(ticks=16,n_envs=2,rollout=4,epochs=1,eval_every=1,
               select_bundles=count,report_bundles=count)
    try:
        with tempfile.TemporaryDirectory(prefix='cage_smoke_') as tmp:
            root=Path(tmp)
            for arm in CFG['arms']:
                train_cell(arm,fold,seed,device,root=root/'whole')
                verify_cell(arm,fold,seed,device,root=root/'whole',rerun=True)
                try:
                    train_cell(arm,fold,seed,device,root=root/'resume',stop_after_update=1)
                except Interrupted:
                    pass
                else: raise RuntimeError('Smoke did not interrupt at update 1')
                train_cell(arm,fold,seed,device,root=root/'resume')
                one=verify_cell(arm,fold,seed,device,root=root/'resume',rerun=True)
                whole=json.loads((cell_path(arm,fold,seed,root/'whole')/'result.json').read_text())
                if one['summary']!=whole['summary'] or one['curve']!=whole['curve']:
                    raise RuntimeError('Resume outcomes differ')
                a=checked_load(cell_path(arm,fold,seed,root/'whole')/'actor.pt')['networks']
                b=checked_load(cell_path(arm,fold,seed,root/'resume')/'actor.pt')['networks']
                for kind in ('actors','critics'):
                    if any(not torch.equal(a[kind][k],b[kind][k]) for k in a[kind]):
                        raise RuntimeError('Resume tensors differ')
                last_a=checked_load(cell_path(arm,fold,seed,root/'whole')/'resume.pt')['networks']
                last_b=checked_load(cell_path(arm,fold,seed,root/'resume')/'resume.pt')['networks']
                for kind in ('actors','critics'):
                    if any(not torch.equal(last_a[kind][k],last_b[kind][k]) for k in last_a[kind]):
                        raise RuntimeError('Final training tensors differ after resume')
                print('SMOKE AND EXACT RESUME PASS:',arm,flush=True)
    finally:
        CFG.clear();CFG.update(old)
    write(OUT/'SMOKE.json',{'passed':True,'code':identity(),'stack':stack(device),
        'arms':CFG['arms'],'exact_resume_tensors':True,'full_smoke_replay':True})


def job(item):
    setup_threads()
    arm,fold,seed,device=item
    heartbeat=OUT/'heartbeats'/f'{arm}_{fold}_{seed}.json'
    return train_cell(arm,fold,seed,device,
        heartbeat=lambda **fields:pool.try_write_heartbeat(heartbeat,**fields))


def run(device,workers):
    preflight(device)
    for name in ('SELFTEST.json','SMOKE.json','RULE_AUDIT.json'):
        p=OUT/name
        if not p.exists() or json.loads(p.read_text())['code']!=identity():
            raise RuntimeError('Required PC1 acceptance stage missing/stale: '+name)
    smoke_proof=json.loads((OUT/'SMOKE.json').read_text())
    if not smoke_proof['passed'] or smoke_proof['stack']!=stack(device):
        raise RuntimeError('Smoke execution stack differs')
    wanted={'code':identity(),'stack':stack(device),'jobs':jobs()}
    # JSON-normalize tuples before comparisons.
    wanted=json.loads(json.dumps(wanted))
    manifest=OUT/'MANIFEST.json'
    if manifest.exists() and json.loads(manifest.read_text())!=wanted:
        raise RuntimeError('Run identity changed; preserve existing outputs and use a new version')
    write(manifest,wanted)
    items=[(*j,device) for j in jobs()]
    log=OUT/'run.log'
    def report(kind,text):
        line=f'{kind}: {text}'
        print(line,flush=True)
        with log.open('a',encoding='utf-8') as f: f.write(line+'\n')
    with pool.single_writer(OUT/'.writer.lock'):
        tally=pool.run_jobs(items,'run_cage:job',workers,report,
            names=[f'{a}/{f}/s{s}' for a,f,s,_ in items],
            heartbeat_of=lambda ix:OUT/'heartbeats'/f'{items[ix][0]}_{items[ix][1]}_{items[ix][2]}.json',
            status_every=60,extra_paths=[HERE])
    if tally.get('failed',0) or tally.get('done',0)+tally.get('skip',0)!=24:
        raise RuntimeError('Some cells failed. Same command resumes completed updates/cells.')


def summary():
    proof=json.loads((OUT/'VERIFY.json').read_text())
    if not proof['passed'] or not proof['full_replay'] or proof['code']!=identity():
        raise RuntimeError('Full replay verification is required before summary')
    rows=[]
    for arm,fold,seed in jobs():
        p=cell_path(arm,fold,seed)/'result.json'
        if proof['result_hashes'][f'{arm}/{fold}/s{seed}']!=sha(p):
            raise RuntimeError('Result changed since verification')
        r=json.loads(p.read_text())
        if r['code']!=identity(): raise RuntimeError('Stale cell in summary')
        rows.append(r)
    lines=['# CAGE-inspired CAM-LDS exploratory pilot','',
        'Two development folds, three seeds per arm. Select attacks reused with fresh draws. '
        'No held-out attack-family or superiority claim. Cost includes executed responses, preparation and messages. '
        'All four actors are separate in every arm. Only central critics receive global physical state. '
        'CF arms use extra simulator branches, counted separately.','',
        '| Fold | Arm | E1 | P1 | Depth | Joint protection | Cost/bundle | Service availability |',
        '|---|---|---:|---:|---:|---:|---:|---:|']
    for fold in CFG['folds']+['overall']:
        for arm in CFG['arms']:
            chosen=[r for r in rows if r['arm']==arm and (fold=='overall' or r['fold']==fold)]
            metrics={k:float(np.mean([r['summary'][k] for r in chosen])) for k in
                     ('E1','P1','depth','joint_protection','cost','service_availability')}
            lines.append('| '+fold+' | '+arm+' | '+' | '.join(f'{v:.4f}' for v in metrics.values())+' |')
    lines+=['','## All paired seed differences','',
        '| Fold | Contrast | Seeds | E1 differences | P1 differences | Depth differences | Cost differences |',
        '|---|---|---|---|---|---|---|']
    lookup={(r['arm'],r['fold'],r['seed']):r for r in rows}
    pairs=[('MAPPO','independent_IPPO'),('MAPPO_CF','independent_IPPO_CF'),
           ('MAPPO_CF','MAPPO'),('independent_IPPO_CF','independent_IPPO')]
    for fold in CFG['folds']:
        for a,b in pairs:
            ds=[[lookup[a,fold,s]['summary'][m]-lookup[b,fold,s]['summary'][m] for s in CFG['seeds']]
                for m in ('E1','P1','depth','cost')]
            lines.append('| '+fold+' | '+a+' minus '+b+' | '+str(CFG['seeds'])+' | '+
                         ' | '.join(' / '.join(f'{d:+.4f}' for d in v) for v in ds)+' |')
    lines+=['','## Message-removal stress test','',
        '| Arm | Mean normal-minus-muted E1 | Mean normal-minus-muted P1 |',
        '|---|---:|---:|']
    for a in CFG['arms']:
        rr=[r for r in rows if r['arm']==a]
        lines.append(f"| {a} | {np.mean([r['summary']['E1']-r['muted']['E1'] for r in rr]):+.4f} | "
                     f"{np.mean([r['summary']['P1']-r['muted']['P1'] for r in rr]):+.4f} |")
    lines+=['','Muting changes policy inputs and removes message costs. This stress test alone does not establish '
        'causal communication benefit or central-critic superiority. See RULE_AUDIT.json for untrained controls.',
        '', '## Training/compute accounting','',
        '| Arm | On-policy joint ticks/cell | Mean commands/cell | Mean CF steps/cell | Mean seconds/cell |',
        '|---|---:|---:|---:|---:|']
    for a in CFG['arms']:
        rr=[r for r in rows if r['arm']==a]
        lines.append(f"| {a} | {CFG['ticks']} | {np.mean([r['processed_commands'] for r in rr]):.0f} | "
                     f"{np.mean([r['counterfactual_steps'] for r in rr]):.0f} | {np.mean([r['seconds'] for r in rr]):.1f} |")
    (OUT/'SUMMARY.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    write(OUT/'summary.json',{'code':identity(),'cells':rows})
    print('\n'.join(lines),flush=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stage',choices=['selftest','preflight','audit','smoke','run','verify','summary'])
    ap.add_argument('--device',choices=['cpu','cuda'],default='cuda')
    ap.add_argument('--workers',type=int,default=4)
    ap.add_argument('--rerun',action='store_true')
    args=ap.parse_args();setup_threads();OUT.mkdir(parents=True,exist_ok=True)
    if args.stage=='selftest':
        suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_pilot.py')
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.testsRun or not result.wasSuccessful(): raise SystemExit(1)
        write(OUT/'SELFTEST.json',{'passed':True,'code':identity(),'tests':result.testsRun})
    elif args.stage=='preflight': preflight(args.device)
    elif args.stage=='audit':
        import rule_audit
        rule_audit.run(args.device)
    elif args.stage=='smoke': smoke(args.device)
    elif args.stage=='run': run(args.device,args.workers)
    elif args.stage=='summary': summary()
    elif args.stage=='verify':
        import rule_audit
        rule_audit.verify(rerun=args.rerun)
        result_hashes={}
        for j in jobs():
            verify_cell(*j,args.device,rerun=args.rerun)
            result_hashes[f'{j[0]}/{j[1]}/s{j[2]}']=sha(cell_path(*j)/'result.json')
            print('VERIFIED',j,flush=True)
        write(OUT/'VERIFY.json',{'passed':True,'code':identity(),'cells':24,'full_replay':args.rerun,
            'episodes_replayed':24*2*CFG['report_bundles'] if args.rerun else 0,
            'stack':stack(args.device),'result_hashes':result_hashes})
        print('ALL 24 CELLS VERIFIED',flush=True)


if __name__=='__main__': main()
