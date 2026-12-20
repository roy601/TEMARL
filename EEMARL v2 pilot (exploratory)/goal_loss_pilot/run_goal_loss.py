"""20-cell S3 goal-loss penalty pilot: MAPPO/IPPO x penalty 0/5 x five seeds."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import tempfile
import numpy as np
import torch
HERE = Path(__file__).resolve().parent
INVOCATION_DIR = Path.cwd()
import goal_reward as GR
EP, C, CI = GR.EP, GR.C, GR.CI
CL, PL, DEV = EP.CL, EP.PL, EP.DEV
CONDITIONS, ARMS, SEEDS = tuple(GR.CONDITIONS), EP.ARMS, tuple(range(5))
ENTROPY, SETTING = 'schedule', 'primary_K1_dead0'
RESULTS, PROTOCOL = HERE / 'results', HERE / 'PROTOCOL.json'
METRICS = ('E1','P1','depth','exposed','cost_per_bundle','joint_protection')


def plan():
    return [(c,a,s) for c in CONDITIONS for a in ARMS for s in SEEDS]


def dest(root, condition, arm, seed):
    return EP.dest(Path(root)/condition, ENTROPY, arm, seed)


def control_signature(controls):
    return {f'{c}/{a}/s{s}': {'identity':r['identity_sha256'], 'encoder':r['encoder_checkpoint_sha256'],
            'primary_rows':r['hashes']['rows_'+SETTING]} for (c,a,s),r in controls.items()}


def locks(root, stack, controls, write=False):
    want={'stack':stack, 'protocol':C.paths.read_json(PROTOCOL), 'source':GR.code_identity(),
          'controls':C.paths.fingerprint(control_signature(controls))}
    p=Path(root)/'RUN_LOCK.json'
    if p.exists() and C.paths.read_json(p)!=want:
        raise RuntimeError('Goal-loss stack, source, protocol or encoder/control provenance differs; use the original setup or a new results root.')
    if write and not p.exists():
        C.paths.write_json(p,want)
    return want


def controls_checked():
    return EP.checked(EP.RESULTS,require_actor=False)


def preflight(root,device):
    DEV.configure(device,1)
    print('Device:',DEV.preflight(device),flush=True)
    controls=controls_checked()
    stack=C.paths.read_json(EP.RESULTS/'RUN_STACK.json')['stack']
    if CL.run_stack(device)!=stack:
        raise RuntimeError('Use the same PC 2 device/software/thread stack as the completed exploration encoders.')
    EP.encoder_stack(device)
    for s in SEEDS:
        _,r=EP.fresh_encoder(s,device)
        if any(controls[c,a,s]['encoder_checkpoint_sha256']!=r['checkpoint_sha256'] for c in EP.CONDITIONS for a in ARMS):
            raise RuntimeError(f'Encoder s{s} differs from the controls')
        print(f'encoder S3 s{s}: loaded and verified',flush=True)
    locks(root,stack,controls)
    print(f'PREFLIGHT PASS: {len(plan())} fresh cells, penalty 0/5, MAPPO critic {CI.FULL_DIM}, IPPO critic {CI.critic_dim(False)}',flush=True)
    return controls,stack


def critic_parameters(arm):
    width=CI.critic_dim(C.arms.get(arm).centralised)
    with torch.random.fork_rng(devices=[]):
        return width,sum(p.numel() for p in C.M.Critic(width).parameters())


def status(condition,arm,seed,root,design=None,stack=None,require_actor=False):
    if condition not in CONDITIONS or arm not in ARMS:
        raise ValueError('Unknown condition or arm')
    with GR.binding(condition):
        st=EP.status(ENTROPY,arm,seed,Path(root)/condition,design,stack=stack,require_actor=require_actor)
    if st!='complete':
        return st
    try:
        p=dest(root,condition,arm,seed)
        r=C.paths.read_json(p/'result.json')
        width,params=critic_parameters(arm)
        if (r['goal_loss_condition']!=condition or r['goal_loss_lambda']!=GR.CONDITIONS[condition]
                or r['goal_loss_source']!=GR.code_identity() or r['critic_width']!=width or r['critic_parameters']!=params):
            return 'invalid: goal-loss condition/source/critic differs'
        f=p/'training_goal_ledger.json.gz'
        if C.paths.sha_file(f)!=r['goal_ledger_sha256']:
            return 'invalid: training goal ledger changed'
        ledger=CL.read_rows(f)
        why=GR.validate_ledger(ledger,condition,expected_ticks=r['ticks'],expected_envs=CL.design_of(design)['hp']['n_envs'])
        why=why or GR.validate_ppo_reward(ledger,CL.read_rows(p/'training_diagnostics.json.gz'))
        if why:
            return 'invalid: '+why
        totals={k:sum(x[k] for x in ledger) for k in ('ticks','goal_losses','penalty','base_reward','shaped_reward','ppo_reward')}
        if not CL.close(totals,r['training_goal_totals']):
            return 'invalid: goal ledger totals differ'
    except (OSError,EOFError,ValueError,KeyError,TypeError,IndexError) as ex:
        return 'invalid: '+str(ex)
    return 'complete'


def run_cell(condition,arm,seed,device='cpu',root=RESULTS,design=None,stop_after_update=None):
    capture={}
    with GR.binding(condition,capture):
        r=EP.run_cell(ENTROPY,arm,seed,device,Path(root)/condition,design,stop_after_update=stop_after_update)
    ledger=capture['goal_loss_ledger']
    p=dest(root,condition,arm,seed)
    width,params=critic_parameters(arm)
    r.update(goal_loss_condition=condition,goal_loss_lambda=GR.CONDITIONS[condition],goal_loss_source=GR.code_identity(),
             critic_width=width,critic_parameters=params,goal_ledger_sha256=CL.write_rows(p/'training_goal_ledger.json.gz',ledger),
             training_goal_totals={k:sum(x[k] for x in ledger) for k in ('ticks','goal_losses','penalty','base_reward','shaped_reward','ppo_reward')})
    C.paths.write_json(p/'result.json',r)
    return r


def job(item):
    condition,arm,seed,device,root,design=item
    DEV.configure(device,1)
    root=Path(root)
    lock=C.paths.read_json(root/'RUN_LOCK.json')
    if lock['source']!=GR.code_identity() or lock['stack']!=CL.run_stack(device):
        raise RuntimeError('Worker source or stack differs from lock')
    with PL.single_writer(dest(root,condition,arm,seed)/'resume'/'writer.lock'):
        st=status(condition,arm,seed,root,design,lock['stack'],True)
        if st=='complete':
            return 'skip',f'skip complete {condition} {arm} S3 s{seed}'
        print(f'START {condition} {arm} S3 s{seed}: {st}',flush=True)
        r=run_cell(condition,arm,seed,device,root,design)
        why=status(condition,arm,seed,root,design,lock['stack'],True)
        if why!='complete':
            raise RuntimeError(why)
        v=r['final'][SETTING]
        return 'done',f"done {condition} {arm} S3 s{seed}: E1 {v['E1']['value']:.3f}, P1 {v['P1']['value']:.3f}, training losses {r['training_goal_totals']['goal_losses']}"


def checked(root,require_actor=False,design=None):
    lock=Path(root)/'RUN_LOCK.json'
    if not lock.exists():
        raise RuntimeError('Goal-loss pilot not started: RUN_LOCK.json missing; 0 complete cells')
    stack=C.paths.read_json(lock)['stack']
    records,errors={},[]
    counts={'complete':0,'missing':0,'invalid':0}
    for c,a,s in plan():
        st=status(c,a,s,root,design,stack,require_actor)
        if st=='complete':
            counts['complete']+=1
            records[c,a,s]=C.paths.read_json(dest(root,c,a,s)/'result.json')
        else:
            counts['missing' if st=='missing' else 'invalid']+=1
            errors.append(f'{c}/{a}/s{s}: {st}')
    print(f'planned {len(plan())} | complete {counts["complete"]} | missing {counts["missing"]} | invalid {counts["invalid"]}',flush=True)
    if errors:
        raise RuntimeError('Incomplete goal-loss pilot:\n'+'\n'.join(errors))
    return records


def make_report(root,controls,require_actor=False,design=None):
    if not (Path(root)/'RUN_LOCK.json').exists():
        raise RuntimeError('Goal-loss pilot not started: 0 complete cells')
    stack=C.paths.read_json(Path(root)/'RUN_LOCK.json')['stack']
    locks(root,stack,controls)
    records=checked(root,require_actor,design)
    out={'protocol':C.paths.read_json(PROTOCOL),'source':GR.code_identity(),'stack':stack,
         'provenance':control_signature(controls),'methods':{},'paired':{},'interaction':{},'training_goals':{}}
    lines=['# S3 goal-loss penalty pilot','',
        'Exploratory validation only. Twenty fresh cells: penalty 0/5 x MAPPO/IPPO x five seeds. '
        'MAPPO uses the completed local+global critic; IPPO uses its original local critic. '
        'Actor, world, entropy/cost schedule, budget, E1-first selection and evaluation draws are unchanged. '
        'Evaluation always uses the ORIGINAL reward with no goal-loss penalty. No automatic PASS or significance claim.','',
        '| Condition | Learner | E1 | P1 | Depth | Exposure | Cost/bundle | Joint protection |','|---|---|---|---|---|---|---|---|']
    for c in CONDITIONS:
        for a in ARMS:
            vals={m:float(np.mean([records[c,a,s]['final'][SETTING][m]['value'] for s in SEEDS])) for m in METRICS}
            out['methods'][f'{c}/{a}']=vals
            lines.append(f'| {c} | {a} | '+' | '.join(f'{vals[m]:.4f}' for m in METRICS)+' |')
    for a in ARMS:
        ds={m:[records['goal_loss',a,s]['final'][SETTING][m]['value']-records['control',a,s]['final'][SETTING][m]['value'] for s in SEEDS] for m in METRICS}
        out['paired'][a]=ds
        lines+=['',f'## Penalty 5 minus 0: {a}','','| Metric | Mean | Seeds '+' / '.join(map(str,SEEDS))+' |','|---|---|---|']
        for m,values in ds.items():
            lines.append(f'| {m} | {np.mean(values):+.4f} | '+' / '.join(f'{x:+.4f}' for x in values)+' |')
    lines+=['','## Difference in penalty effects: MAPPO minus IPPO','','| Metric | Mean | Seeds '+' / '.join(map(str,SEEDS))+' |','|---|---|---|']
    for m in METRICS:
        ds=[x-y for x,y in zip(out['paired']['allpos_MAPPO'][m],out['paired']['allpos_IPPO'][m])]
        out['interaction'][m]=ds
        lines.append(f'| {m} | {np.mean(ds):+.4f} | '+' / '.join(f'{x:+.4f}' for x in ds)+' |')
    lines+=['','## Training reward accounting','','| Condition | Learner | Seed | Goal losses | Penalty total | Base reward | Shaped reward |','|---|---|---|---|---|---|---|']
    for (c,a,s),r in records.items():
        t=r['training_goal_totals']
        out['training_goals'][f'{c}/{a}/s{s}']=t
        lines.append(f'| {c} | {a} | {s} | {t["goal_losses"]} | {t["penalty"]:.1f} | {t["base_reward"]:.3f} | {t["shaped_reward"]:.3f} |')
    lines+=['','P1/exposure/joint protection are fractions; E1/depth are per stream and cost per bundle. '
        'Training reward totals include the cost curriculum; shaped returns across different penalties are not performance comparisons. '
        'Only eligible streams newly reaching their objective receive a training penalty, once each. '
        'This is one predeclared penalty magnitude, not a dose search. '
        'Selection and reporting reuse S3 validation attacks; repeated draws are not independent attacks. '
        'Training may change E1, exposure, cost and protection together. Communication is not tested.']
    return json.loads(json.dumps(out)),'\n'.join(lines)+'\n'


def write_report(root,controls,require_actor=False,design=None):
    data,text=make_report(root,controls,require_actor,design)
    C.paths.write_json(Path(root)/'summary.json',data)
    (Path(root)/'SUMMARY.md').write_text(text,encoding='utf-8')
    print(text)


def smoke(device,smoke_encoder=False):
    DEV.configure(device,1)
    DEV.preflight(device)
    if smoke_encoder:
        import pilot as CT
        enc_root=CT.ensure_smoke_encoder('S3',0)
    else:
        EP.fresh_encoder(0,device)
        enc_root=EP.ENCODER_RECORDS
    design=CL.design_of(dict(budget=400,hp=dict(CL.TINY_HP),select_repeats=1,final_repeats=1,enc_root=str(enc_root)))
    with tempfile.TemporaryDirectory(prefix='goal_loss_smoke_') as td:
        root=Path(td)
        for c in CONDITIONS:
            for a in ARMS:
                plain=run_cell(c,a,0,device,root/'plain',design)
                try:
                    run_cell(c,a,0,device,root/'cut',design,stop_after_update=1)
                except EP.T.Interrupted:
                    pass
                else:
                    raise RuntimeError('Smoke did not interrupt')
                resumed=run_cell(c,a,0,device,root/'cut',design)
                if any(plain[k]!=resumed[k] for k in ('actor_pt_sha256','final','exploration_hashes','goal_ledger_sha256')):
                    raise RuntimeError(f'Smoke resume differs: {c}/{a}')
                why=status(c,a,0,root/'cut',design,CL.run_stack(device),True)
                if why!='complete':
                    raise RuntimeError(why)
                print(f'SMOKE {c}/{a}: actor, episodes, diagnostics and goal ledger resume identically',flush=True)
    print('SMOKE PASS',flush=True)


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command',choices=('selftest','preflight','smoke','run','report','verify'))
    ap.add_argument('--device',choices=('cpu','cuda'),default='cuda')
    ap.add_argument('--workers',type=int,default=4)
    ap.add_argument('--root',type=Path,default=RESULTS)
    ap.add_argument('--require-actor',action='store_true')
    ap.add_argument('--smoke-encoder',action='store_true')
    a=ap.parse_args(argv)
    if a.workers<1:
        ap.error('workers must be positive')
    if a.smoke_encoder and a.command!='smoke':
        ap.error('--smoke-encoder is for smoke only')
    a.root=(INVOCATION_DIR/a.root).resolve()
    if a.command=='selftest':
        import unittest
        res=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_goal_loss'))
        return int(not res.wasSuccessful() or bool(res.skipped))
    if a.command=='smoke':
        smoke(a.device,a.smoke_encoder)
        return 0
    if a.command in ('preflight','run'):
        controls,stack=preflight(a.root,a.device)
    else:
        controls=controls_checked()
    if a.command=='run':
        with PL.single_writer(a.root/'run.lock'):
            locks(a.root,stack,controls,True)
            log=a.root/'run.log'
            def report(kind,msg):
                print(msg,flush=True)
                with log.open('a',encoding='utf-8') as fh:
                    fh.write(f'{kind} {msg}\n')
            jobs=[(c,arm,s,a.device,str(a.root),EP.production_design()) for c,arm,s in plan()]
            tally=PL.run_jobs(jobs,'run_goal_loss:job',a.workers,report,names=[f'{c}/{arm}/s{s}' for c,arm,s in plan()],
                heartbeat_of=lambda i: a.root/jobs[i][0]/'heartbeat'/f'{ENTROPY}_{jobs[i][1]}_{jobs[i][2]}.json',
                status_every=30,extra_paths=[str(HERE)])
            GR.code_identity()
            if tally['failed']:
                return 1
            controls=controls_checked()
            write_report(a.root,controls,True)
        return 0
    if a.command=='report':
        with PL.single_writer(a.root/'run.lock'):
            write_report(a.root,controls,a.require_actor)
    elif a.command=='verify':
        data,text=make_report(a.root,controls,a.require_actor)
        if C.paths.read_json(a.root/'summary.json')!=data or (a.root/'SUMMARY.md').read_text(encoding='utf-8')!=text:
            raise RuntimeError('Summary is stale or modified')
        print('VERIFY PASS: all goal-loss cells, ledgers, controls and report valid',flush=True)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
