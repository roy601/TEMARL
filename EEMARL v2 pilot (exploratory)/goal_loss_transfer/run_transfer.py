"""40 fresh S2/S6 cells; frozen S3 goal-loss implementation, separate artifacts."""
from __future__ import annotations
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import sys
import tempfile
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'goal_loss_pilot'))
import run_goal_loss as G
EP, C, CL, PL, DEV = G.EP, G.C, G.CL, G.PL, G.DEV
FOLDS, SEEDS, ARMS, CONDITIONS = ('S2','S6'), tuple(range(5)), G.ARMS, G.CONDITIONS
RESULTS = HERE / 'results'
PROTOCOL = HERE / 'PROTOCOL.json'
ENCODER_HOME = C.paths.RESULTS / 'goal_loss_transfer'
BASE_SOURCE = G.GR.code_identity
FILES = (Path(__file__), PROTOCOL)
LOADED = {p.name:C.paths.sha_lf(p) for p in FILES}


def source():
    if {p.name:C.paths.sha_lf(p) for p in FILES} != LOADED:
        raise RuntimeError('Transfer source/protocol changed; restart with the original setup.')
    protocol=C.paths.read_json(PROTOCOL)
    if (protocol['folds']!=list(FOLDS) or protocol['seeds']!=list(SEEDS)
            or protocol['arms']!=list(ARMS) or protocol['conditions']!=G.GR.CONDITIONS or protocol['cells']!=40):
        raise RuntimeError('Protocol declaration disagrees with implemented design')
    return {'transfer':LOADED, 'base':BASE_SOURCE()}


def plan():
    return [(f,c,a,s) for f in FOLDS for c in CONDITIONS for a in ARMS for s in SEEDS]


@contextmanager
def fold_context(fold):
    if fold not in FOLDS:
        raise ValueError('Only S2 and S6 are allowed')
    names = ('FOLD','ENCODER_HOME','ENCODER_RECORDS','ENCODER_TRAINED')
    previous = [getattr(EP,n) for n in names]
    previous_id = G.GR.code_identity
    EP.FOLD, EP.ENCODER_HOME = fold, ENCODER_HOME
    EP.ENCODER_RECORDS, EP.ENCODER_TRAINED = ENCODER_HOME/'encoders', ENCODER_HOME/'encoders_trained'
    G.GR.code_identity = lambda: {'source':source(), 'fold':fold}
    try:
        yield
    finally:
        for n,v in zip(names,previous): setattr(EP,n,v)
        G.GR.code_identity = previous_id


def design():
    return CL.design_of({'enc_root':str(ENCODER_HOME/'encoders')})


def dest(root,fold,condition,arm,seed):
    return CL.cell_dir(arm,fold,seed,Path(root)/fold/condition/'schedule')


def manifest():
    out={}
    for f in FOLDS:
        with fold_context(f):
            for s in SEEDS:
                path=EP.registry.record_path('allpos',f,s,EP.ENCODER_RECORDS)
                rec=C.paths.read_json(path)
                checkpoint=C.paths.REPO/rec['checkpoint']
                if not checkpoint.resolve().is_relative_to(EP.ENCODER_TRAINED.resolve()):
                    raise RuntimeError('Encoder checkpoint outside transfer artifact root')
                sha=CL.encoder_sha(C.arms.get(ARMS[0]),f,s,EP.ENCODER_RECORDS,CL.pilot_fold(f))
                if sha!=rec['checkpoint_sha256'] or C.paths.sha_file(checkpoint)!=sha:
                    raise RuntimeError('Encoder hash differs')
                if rec['update_cap']!=C.cells.R.ENCODER_BUDGET['allpos'] or rec['test_used']:
                    raise RuntimeError('Encoder is not full protocol or used test')
                training=checkpoint.parent/'train_result.json'
                tr=C.paths.read_json(training)
                if (tr.get('checkpoint_sha256')!=sha or tr.get('identity')!=rec.get('training_identity')
                        or tr.get('execution_code')!=C.paths.execution_code_identity()):
                    raise RuntimeError('Encoder training-result provenance differs')
                out[f'{f}/s{s}']={'record':C.paths.sha_lf(path),'checkpoint':sha,'training_result':C.paths.sha_lf(training)}
    return out


def encoder_stack_record():
    return C.paths.read_json(ENCODER_HOME/'STACK.json')


def lock(root,stack,write=False):
    root=Path(root)
    encoder_stack=encoder_stack_record()
    if encoder_stack!={'stack':stack}: raise RuntimeError('Encoder and RL software/device stacks differ')
    want={'source':source(),'protocol':C.paths.read_json(PROTOCOL),'stack':stack,'encoders':manifest(), 'encoder_stack':encoder_stack}
    path=root/'RUN_LOCK.json'
    if path.exists() and C.paths.read_json(path)!=want:
        raise RuntimeError('Source/protocol/stack/encoder lock differs; use original setup or a new root')
    if write and not path.exists(): C.paths.write_json(path,want)
    return want


def encoders(root,device):
    DEV.configure(device,1); DEV.preflight(device)
    with PL.single_writer(Path(root)/'run.lock'), PL.single_writer(ENCODER_HOME/'writer.lock'):
        with fold_context(FOLDS[0]): EP.encoder_stack(device,write=True)
        for f in FOLDS:
            with fold_context(f):
                for s in SEEDS:
                    record=EP.registry.record_path('allpos',f,s,EP.ENCODER_RECORDS)
                    if record.exists():
                        EP.fresh_encoder(s,device) # corrupt/existing records fail closed
                        print(f'skip verified encoder {f} s{s}',flush=True)
                    else:
                        print(f'TRAIN full-protocol encoder {f} s{s}',flush=True)
                        EP.registry.adopt('allpos',CL.pilot_fold(f),s,device,train_missing=True,
                            out_root=EP.ENCODER_RECORDS,train_root=EP.ENCODER_TRAINED)
                        EP.fresh_encoder(s,device)
                    source()
        manifest()
    print('ENCODERS PASS: ten matching-fold encoders',flush=True)


def preflight(root,device):
    DEV.configure(device,1); print('Device:',DEV.preflight(device),flush=True)
    for f in FOLDS:
        with fold_context(f):
            EP.encoder_stack(device)
            for s in SEEDS:
                EP.fresh_encoder(s,device)
                print(f'encoder {f} s{s}: loaded, hash verified',flush=True)
    stack=CL.run_stack(device); lock(root,stack)
    print('PREFLIGHT PASS: 40 fresh cells; original evaluation reward',flush=True)
    return stack


def status(f,c,a,s,root,d=None,stack=None,require_actor=True):
    with fold_context(f):
        return G.status(c,a,s,Path(root)/f,design() if d is None else d,stack,require_actor)


def run_cell(f,c,a,s,device,root,d=None,stop_after_update=None):
    with fold_context(f):
        r=G.run_cell(c,a,s,device,Path(root)/f,design() if d is None else d,stop_after_update)
        r['pilot']='S2/S6 goal-loss transfer 1.0'
        C.paths.write_json(dest(root,f,c,a,s)/'result.json',r)
        return r


def job(item):
    f,c,a,s,device,root,*optional=item
    d=optional[0] if optional else None
    DEV.configure(device,1); root=Path(root)
    saved=C.paths.read_json(root/'RUN_LOCK.json')
    if saved['source']!=source() or saved['stack']!=CL.run_stack(device):
        raise RuntimeError('Worker source/stack differs')
    with PL.single_writer(dest(root,f,c,a,s)/'resume'/'writer.lock'):
        st=status(f,c,a,s,root,d,stack=saved['stack'])
        if st=='complete': return 'skip',f'skip complete {f}/{c}/{a}/s{s}'
        print(f'START {f}/{c}/{a}/s{s}: {st}',flush=True)
        r=run_cell(f,c,a,s,device,root,d)
        st=status(f,c,a,s,root,d,stack=saved['stack'])
        if st!='complete': raise RuntimeError(st)
        v=r['final'][G.SETTING]
        return 'done',f'done {f}/{c}/{a}/s{s}: E1 {v["E1"]["value"]:.3f} P1 {v["P1"]["value"]:.3f}'


def checked(root,d=None,check_lock=True):
    saved=C.paths.read_json(Path(root)/'RUN_LOCK.json')
    if check_lock: lock(root,saved['stack'])
    records={}; errors=[]
    for f,c,a,s in plan():
        st=status(f,c,a,s,root,d,saved['stack'])
        if st=='complete': records[f,c,a,s]=C.paths.read_json(dest(root,f,c,a,s)/'result.json')
        else: errors.append(f'{f}/{c}/{a}/s{s}: {st}')
        print(f'verified {len(records)}/{len(plan())}; checked {len(records)+len(errors)}',flush=True)
    if errors: raise RuntimeError('Incomplete/invalid pilot:\n'+'\n'.join(errors))
    return records


def render(records):
    lines=['# S2/S6 goal-loss transfer pilot','',
        'Exploratory validation; two synthetic concurrent streams, penalty 0/5, five seeds per fold. '
        'Evaluation uses original reward. MAPPO local/global critic; IPPO local critic. '
        'Same E1-first selection, entropy/cost schedule and processed-command budget as S3. '
        'No significance or automatic PASS claim.','',
        '| Fold | Condition | Learner | E1 | P1 | Depth | Exposure | Cost/bundle | Joint protection |',
        '|---|---|---|---|---|---|---|---|---|']
    out={'methods':{},'paired':{},'interaction':{},'training_goals':{}}
    for f in FOLDS:
        for c in CONDITIONS:
            for a in ARMS:
                vals={m:float(np.mean([records[f,c,a,s]['final'][G.SETTING][m]['value'] for s in SEEDS])) for m in G.METRICS}
                out['methods'][f'{f}/{c}/{a}']=vals
                lines.append(f'| {f} | {c} | {a} | '+' | '.join(f'{vals[m]:.4f}' for m in G.METRICS)+' |')
        for a in ARMS:
            diffs={m:[records[f,'goal_loss',a,s]['final'][G.SETTING][m]['value']-records[f,'control',a,s]['final'][G.SETTING][m]['value'] for s in SEEDS] for m in G.METRICS}
            out['paired'][f'{f}/{a}']=diffs
            lines+=['',f'## {f}: penalty 5 minus 0, {a}','','| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |','|---|---|---|']
            for m,v in diffs.items(): lines.append(f'| {m} | {np.mean(v):+.4f} | '+' / '.join(f'{x:+.4f}' for x in v)+' |')
        out['interaction'][f]={m:[x-y for x,y in zip(out['paired'][f'{f}/{ARMS[0]}'][m],out['paired'][f'{f}/{ARMS[1]}'][m])] for m in G.METRICS}
    lines+=['','## Training reward ledger','','| Fold | Condition | Learner | Seed | Losses | Penalty | Base reward | Shaped reward |','|---|---|---|---|---|---|---|---|']
    for (f,c,a,s),r in records.items():
        t=r['training_goal_totals'];out['training_goals'][f'{f}/{c}/{a}/s{s}']=t
        lines.append(f'| {f} | {c} | {a} | {s} | {t["goal_losses"]} | {t["penalty"]:.1f} | {t["base_reward"]:.3f} | {t["shaped_reward"]:.3f} |')
    lines+=['','P1/exposure/joint are fractions; E1/depth per stream, cost per bundle. '
        'All seeds and both folds are reported separately. Repeated draws and shared attack pairs are not independent attacks. '
        'Validation is reused for checkpoint selection and reporting; this is not an untouched final test. '
        'Training reward totals across penalty conditions are not performance comparisons. Communication is not tested.']
    return json.loads(json.dumps(out)), '\n'.join(lines)+'\n'


def report(root,verify=False):
    data,text=render(checked(root));data.update(source=source(),protocol=C.paths.read_json(PROTOCOL),lock=C.paths.read_json(Path(root)/'RUN_LOCK.json'))
    root=Path(root)
    if verify:
        if C.paths.read_json(root/'summary.json')!=data or (root/'SUMMARY.md').read_text(encoding='utf-8')!=text:
            raise RuntimeError('Summary is stale or modified')
        print('VERIFY PASS: all 40 cells, actor weights, ledgers and summary valid',flush=True)
    else:
        C.paths.write_json(root/'summary.json',data);(root/'SUMMARY.md').write_text(text,encoding='utf-8')
        print(text,flush=True)


def smoke(device,smoke_encoder=False):
    DEV.configure(device,1); DEV.preflight(device)
    import pilot as CT
    with tempfile.TemporaryDirectory(prefix='goal_transfer_smoke_') as td:
        for f in FOLDS:
            enc=CT.ensure_smoke_encoder(f,0) if smoke_encoder else ENCODER_HOME/'encoders'
            d=CL.design_of(dict(budget=400,hp=dict(CL.TINY_HP),select_repeats=1,final_repeats=1,enc_root=str(enc)))
            for c in CONDITIONS:
                for a in ARMS:
                    root=Path(td)
                    plain=run_cell(f,c,a,0,device,root/'plain',d)
                    try: run_cell(f,c,a,0,device,root/'cut',d,stop_after_update=1)
                    except EP.T.Interrupted: pass
                    else: raise RuntimeError('Smoke did not interrupt')
                    resumed=run_cell(f,c,a,0,device,root/'cut',d)
                    for k in ('actor_pt_sha256','final','exploration_hashes','goal_ledger_sha256','training_goal_totals'):
                        if plain[k]!=resumed[k]: raise RuntimeError(f'Resume differs: {f}/{c}/{a}/{k}')
                    if status(f,c,a,0,root/'cut',d,CL.run_stack(device))!='complete': raise RuntimeError('Smoke cell invalid')
                    print(f'SMOKE PASS {f}/{c}/{a}: resume identical',flush=True)


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command',choices=('selftest','encoders','preflight','smoke','run','report','verify'))
    ap.add_argument('--device',choices=('cpu','cuda'),default='cuda');ap.add_argument('--workers',type=int,default=4)
    ap.add_argument('--root',type=Path,default=RESULTS);ap.add_argument('--smoke-encoder',action='store_true')
    ap.add_argument('--require-actor',action='store_true',help='Weights are always required by this verifier')
    args=ap.parse_args(argv);root=args.root.resolve()
    if args.workers<1: ap.error('workers must be positive')
    if args.smoke_encoder and args.command!='smoke': ap.error('Smoke encoder is only permitted for smoke')
    if args.command=='selftest':
        import unittest
        res=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_transfer'))
        return int(not res.wasSuccessful() or bool(res.skipped))
    if args.command=='encoders': encoders(root,args.device)
    elif args.command=='smoke': smoke(args.device,args.smoke_encoder)
    elif args.command in ('preflight','run'):
        stack=preflight(root,args.device)
        if args.command=='run':
            with PL.single_writer(root/'run.lock'):
                lock(root,stack,write=True)
                def progress(kind,msg):
                    print(msg,flush=True)
                    with (root/'run.log').open('a',encoding='utf-8') as fh: fh.write(f'{kind} {msg}\n')
                jobs=[(*x,args.device,str(root)) for x in plan()]
                tally=PL.run_jobs(jobs,'run_transfer:job',args.workers,progress,
                    names=['/'.join(map(str,x)) for x in plan()],status_every=30,extra_paths=[str(HERE)],
                    heartbeat_of=lambda i: root/jobs[i][0]/jobs[i][1]/'heartbeat'/f'schedule_{jobs[i][2]}_{jobs[i][3]}.json')
                if tally['failed']: return 1
                report(root)
    elif args.command=='report':
        with PL.single_writer(root/'run.lock'): report(root)
    else: report(root,verify=True)
    return 0


if __name__=='__main__': raise SystemExit(main())
