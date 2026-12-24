"""Persistent-worker training pilot, identity checking and exact saved-policy replay."""
import argparse
import concurrent.futures
import gzip
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import platform
import sys
import time
import unittest

os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import torch
import numpy as np
import core as C

HERE=Path(__file__).resolve().parent
DEFAULT=HERE/'results'

def stack(device):
    C.setup(0,device)
    return dict(device=device,torch=torch.__version__,numpy=np.__version__,cuda=torch.version.cuda,
                cudnn=torch.backends.cudnn.version(),python=platform.python_version(),
                system=platform.system(),gpu=torch.cuda.get_device_name(0) if device=='cuda' else platform.processor())

def design(hp):
    if hp['envs']<1 or hp['rollout']<1 or hp['budget']<1 or hp['budget']%hp['envs']:raise ValueError('positive budget must divide evenly by positive env count')
    files=[C.HERE/'core.py',C.SAFE/'mission.py',C.SAFE/'run_audit.py',C.REPO/'casinolimit_encoder/cl_split.py',C.REPO/'casinolimit_real/out/steps.jsonl',C.REPO/'casinolimit_real/out/vocab.json']
    return dict(version=1,hp=hp,world=C.asdict(C.WORLD),files={str(p.relative_to(C.REPO)):C.digest(p) for p in files},
                selection='lexicographic synthetic_P1, E1, depth, negative cost on validation only',
                budget_unit='joint decisions; all four agents receive one transition per joint decision',
                actor='four separate local GRU actors per arm; no messages or CF',seeds=C.SEEDS)

def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value,indent=2,allow_nan=False),encoding='utf-8');temp.replace(path)

def folder(root,arm,fold,seed):return root/'cells'/arm/f'CL{fold+1}'/f's{seed}'

def jobs():return [(a,f,s) for f in range(5) for s in C.SEEDS for a in C.ARMS]

def identity(d,st,arm,fold,seed):return dict(design=d,stack=st,arm=arm,fold=fold,seed=seed)

def validate(root,arm,fold,seed,d,st,rerun=False):
    p=folder(root,arm,fold,seed)
    r=json.loads((p/'result.json').read_text())
    expected=identity(d,st,arm,fold,seed)
    if C.canonical(r['identity'])!=C.canonical(expected):raise ValueError('cell identity differs')
    if (r['arm'],r['fold'],r['seed'])!=(arm,fold,seed):raise ValueError('cell metadata differs')
    if r['steps']!=d['hp']['budget']:raise ValueError('budget incomplete')
    if hashlib.sha256((p/'actor.pt').read_bytes()).hexdigest()!=r['actor_sha256']:raise ValueError('actor hash differs')
    ck=torch.load(p/'actor.pt',map_location='cpu',weights_only=False)
    if C.canonical(ck['identity'])!=C.canonical(expected):raise ValueError('actor identity differs')
    if len(r['rows'])!=d['hp']['eval_bundles'] or len(r['eval_jobs'])!=d['hp']['eval_bundles']:raise ValueError('episode coverage differs')
    for row in r['rows']:
        if abs(row['synthetic_P1']+row['compromise']+row['unresolved']-1)>1e-8:raise ValueError('outcome accounting differs')
    if rerun:
        runs,parts=C.split_data(fold)
        js=C.evaluation_jobs(parts['eval'],96000+fold,d['hp']['eval_bundles'])
        if C.canonical(js)!=C.canonical(r['eval_jobs']):raise ValueError('evaluation schedule differs')
        l=C.Learner(arm,seed,C.vocabulary(),st['device'],d['hp'])
        l.actors.load_state_dict(ck['actors'])
        summary,rows=C.evaluate(l,runs,js)
        if summary!=r['summary'] or rows!=r['rows']:raise ValueError('policy replay differs')
    return r

def cell(root,arm,fold,seed,d,st):
    root=Path(root);p=folder(root,arm,fold,seed);p.mkdir(parents=True,exist_ok=True)
    if (p/'result.json').exists():
        validate(root,arm,fold,seed,d,st)
        return 'skip'
    r=C.train(arm,fold,seed,st['device'],d['hp'],p,identity(d,st,arm,fold,seed))
    write_json(p/'result.json',r)
    validate(root,arm,fold,seed,d,st)
    return 'done'

def summary(root,rows):
    text=['# Safe collection MAPPO versus fully independent IPPO','',
          'Exploratory synthetic mission evaluation. Five attacker-group folds and five training seeds. '
          'Both actors receive only local inputs. No messages, counterfactual credit or pretrained encoders. '
          'P1 denotes synthetic containment. New seeds do not create new attackers.','',
          '| Fold | Method | E1 | Synthetic P1 | Depth | Cost/bundle | Cost/engaged |',
          '|---|---|---:|---:|---:|---:|---:|']
    for fold in list(range(5))+[None]:
        for arm in C.ARMS:
            group=[r for r in rows if r['arm']==arm and (fold is None or r['fold']==fold)]
            vals=[sum(r['summary'][k] for r in group)/len(group) for k in ('E1','synthetic_P1','depth','cost_per_bundle')]
            engaged=sum(x['engaged_total'] for r in group for x in r['rows'])
            cost=sum(x['cost_per_bundle'] for r in group for x in r['rows'])
            ce=f'{cost/engaged:.4f}' if engaged else 'N/A'
            text.append('| '+('Overall' if fold is None else f'CL{fold+1}')+' | '+arm+' | '+' | '.join(f'{v:.4f}' for v in vals)+' | '+ce+' |')
    text+=['','## Paired MAPPO minus independent IPPO','',
           '| Fold | Seed | E1 delta | Synthetic P1 delta | Depth delta | Cost/bundle delta |',
           '|---|---|---:|---:|---:|---:|']
    for f in range(5):
        for s in C.SEEDS:
            a=next(r for r in rows if (r['arm'],r['fold'],r['seed'])==('MAPPO',f,s))
            b=next(r for r in rows if (r['arm'],r['fold'],r['seed'])==('independent_IPPO',f,s))
            text.append(f'| CL{f+1} | {s} | '+' | '.join(f"{a['summary'][k]-b['summary'][k]:+.4f}" for k in ('E1','synthetic_P1','depth','cost_per_bundle'))+' |')
    text+=['','Equal budget is the number of joint simulator decisions, not wall time or processed commands. '
           'Processed-command counts and critic/actor parameter counts are recorded per cell. '
           'Local GRU history encoders are trained from scratch inside each separate actor. '
           'Checkpoint selection uses validation synthetic P1 first. No significance or automatic superiority claim.']
    (root/'SUMMARY.md').write_text('\n'.join(text)+'\n',encoding='utf-8')

def verify(root,rerun=False):
    lock=json.loads((root/'LOCK.json').read_text())
    d=design(lock['design']['hp'])
    if C.canonical(d)!=C.canonical(lock['design']):raise ValueError('design changed')
    st=stack(lock['stack']['device'])
    if st!=lock['stack']:raise ValueError('device/software stack changed')
    rows=[];errors=[]
    for arm,f,s in jobs():
        try:rows.append(validate(root,arm,f,s,d,st,rerun))
        except Exception as e:errors.append(f'{arm} CL{f+1} s{s}: {e}')
    print(f'planned 50 | complete {len(rows)} | missing/invalid {len(errors)}',flush=True)
    if errors:raise RuntimeError('\n'.join(errors))
    summary(root,rows)
    print('VERIFY PASS'+(' including all saved-policy replays' if rerun else ''),flush=True)

def preflight(device):
    print(stack(device))
    labels=C.vocabulary();runs,folds=C.corpus()
    for f in range(5):
        _,p=C.split_data(f)
        if min(map(len,p.values()))<3:raise ValueError('insufficient distinct attackers')
        print(f'CL{f+1}: train/select/eval '+str([len(p[k]) for k in ('train','select','eval')]))
    unknown={t for r in runs.values() for c in r['commands'] for t in c['labels']}-set(labels)
    if unknown:raise ValueError(f'unknown labels: {unknown}')
    design(C.HP)
    print(f'PREFLIGHT PASS: {len(labels)} technique labels; 50 cells; no pretrained encoders required')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=('selftest','preflight','smoke','run','verify'))
    p.add_argument('--device',choices=('cpu','cuda'),default='cpu')
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--results',type=Path,default=DEFAULT)
    p.add_argument('--rerun',action='store_true')
    a=p.parse_args()
    if a.stage=='selftest':
        suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_training.py')
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    if a.stage=='preflight':preflight(a.device)
    if a.stage=='smoke':
        from test_training import smoke
        smoke(a.device)
        import tempfile
        from test_training import SMALL
        with tempfile.TemporaryDirectory() as temp:
            d=design(SMALL);st=stack(a.device)
            with concurrent.futures.ProcessPoolExecutor(max_workers=2,mp_context=multiprocessing.get_context('spawn')) as pool:
                fs=[pool.submit(cell,temp,arm,0,0,d,st) for arm in C.ARMS]
                for f in fs:f.result()
            for arm in C.ARMS:validate(Path(temp),arm,0,0,d,st,True)
        print('ENTRY-POINT SMOKE PASS: two spawned workers, both learners, saved-policy replay',flush=True)
    if a.stage=='verify':verify(a.results,a.rerun)
    if a.stage=='run':
        if a.workers<1:raise ValueError('workers must be positive')
        st=stack(a.device);d=design(C.HP);root=a.results;root.mkdir(parents=True,exist_ok=True)
        lock=dict(design=d,stack=st)
        path=root/'LOCK.json'
        if path.exists() and C.canonical(json.loads(path.read_text()))!=C.canonical(lock):raise ValueError('run stack/design lock mismatch')
        write_json(path,lock)
        failures=[]
        context=multiprocessing.get_context('spawn')
        with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers,mp_context=context) as pool:
            fs={pool.submit(cell,str(root),arm,f,s,d,st):(arm,f,s) for arm,f,s in jobs()}
            pending=set(fs);complete=0
            while pending:
                done,pending=concurrent.futures.wait(pending,timeout=30,return_when=concurrent.futures.FIRST_COMPLETED)
                for future in done:
                    try:print(f'{fs[future]} {future.result()}',flush=True)
                    except Exception as e:failures.append((fs[future],str(e)));print(f'FAILED {fs[future]} {e}',flush=True)
                    complete+=1
                processed=0
                for progress in root.glob('cells/*/CL*/s*/progress.json'):
                    try:processed+=json.loads(progress.read_text())['steps']
                    except (OSError,ValueError):pass
                print(f'Finished {complete}/50; training decisions {processed}/{50*C.HP["budget"]}; active/pending {len(pending)}; failures {len(failures)}',flush=True)
        if failures:raise RuntimeError(str(failures))
        verify(root)
    return 0

if __name__=='__main__':sys.exit(main())
