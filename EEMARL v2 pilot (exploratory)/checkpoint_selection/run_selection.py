"""S6 ten-training-cell paired checkpoint-selection experiment."""
from __future__ import annotations
import argparse,copy,json,shutil,sys,tempfile
from contextlib import contextmanager
from pathlib import Path
import numpy as np
import torch
HERE=Path(__file__).resolve().parent
INVOCATION_DIR=Path.cwd()
sys.path.insert(0,str(HERE.parent/'goal_loss_transfer'))
import run_transfer as PT
import selection_train as ST
G,EP,C,CL,PL,DEV=PT.G,PT.EP,PT.C,PT.CL,PT.PL,PT.DEV
ORIGINAL_T=EP.T
NEW_TRAIN=ST.train
EP.T=ST
G.GR._BASE_TRAIN=ST.train
G.GR._BASE_IDENTITY=ST.run_identity
RESULTS=HERE/'results'
PROTOCOL=HERE/'PROTOCOL.json'
ARMS=PT.ARMS;SEEDS=tuple(range(5));FOLD='S6';CONDITION='goal_loss';FLOOR=.95
FILES=(Path(__file__),HERE/'selection_train.py',PROTOCOL)
LOADED={p.name:C.paths.sha_lf(p) for p in FILES}


def source():
    if {p.name:C.paths.sha_lf(p) for p in FILES}!=LOADED:raise RuntimeError('Selection code/protocol changed')
    p=C.paths.read_json(PROTOCOL)
    if p['floor_fraction']!=FLOOR or p['fold']!=FOLD or p['cells']!=10 or p['seeds']!=list(SEEDS) or p['arms']!=list(ARMS) or p['penalty']!=5:
        raise RuntimeError('Protocol disagrees with executable design')
    return {'selection':LOADED,'base':PT.source()}


def plan():return [(a,s) for a in ARMS for s in SEEDS]
def dest(root,a,s):return PT.dest(root,FOLD,CONDITION,a,s)


def choose(bank):
    if not bank:raise ValueError('No selectable checkpoint')
    for b in bank:
        if b['update']<=0 or not np.isfinite([b['summary']['E1']['value'],b['summary']['P1']['value']]).all():
            raise ValueError('Invalid candidate')
    ordered=sorted(bank,key=lambda b:b['update'])
    if len({b['update'] for b in bank})!=len(bank):raise ValueError('Duplicate candidate')
    first=max(ordered,key=lambda b:EP.EV.key(b['summary']))
    floor=FLOOR*first['summary']['E1']['value']
    other=max((b for b in ordered if b['summary']['E1']['value']>=floor),
        key=lambda b:(b['summary']['P1']['value'],b['summary']['E1']['value']))
    return first,other,floor


def encoder_manifest():
    out={}
    with PT.fold_context(FOLD):
        for s in SEEDS:
            rp=EP.registry.record_path('allpos',FOLD,s,EP.ENCODER_RECORDS);rec=C.paths.read_json(rp)
            sha=CL.encoder_sha(C.arms.get(ARMS[0]),FOLD,s,EP.ENCODER_RECORDS,CL.pilot_fold(FOLD))
            ck=C.paths.REPO/rec['checkpoint'];tr=ck.parent/'train_result.json';meta=C.paths.read_json(tr)
            if (not ck.resolve().is_relative_to(EP.ENCODER_TRAINED.resolve()) or rec['test_used']
                    or rec['update_cap']!=C.cells.R.ENCODER_BUDGET['allpos'] or C.paths.sha_file(ck)!=sha
                    or meta['checkpoint_sha256']!=sha or meta['identity']!=rec['training_identity']
                    or meta['execution_code']!=C.paths.execution_code_identity()):raise RuntimeError('Encoder provenance differs')
            out[str(s)]={'record':C.paths.sha_lf(rp),'checkpoint':sha,'training_result':C.paths.sha_lf(tr)}
    return out


def lock(root,stack,write=False):
    if PT.encoder_stack_record()!={'stack':stack}:raise RuntimeError('Encoder stack differs')
    want={'source':source(),'protocol':C.paths.read_json(PROTOCOL),'stack':stack,'encoders':encoder_manifest()}
    path=Path(root)/'RUN_LOCK.json'
    if path.exists() and C.paths.read_json(path)!=want:raise RuntimeError('Run lock differs; do not mix runs')
    if write and not path.exists():C.paths.write_json(path,want)


def preflight(root,device):
    DEV.configure(device,1);print(DEV.preflight(device),flush=True)
    with PT.fold_context(FOLD):
        EP.encoder_stack(device)
        for s in SEEDS:
            EP.fresh_encoder(s,device);print(f'S6 encoder s{s}: verified',flush=True)
    stack=CL.run_stack(device);lock(root,stack)
    print('PREFLIGHT PASS: 10 training cells, two selected policies per cell',flush=True)
    return stack


def run_cell(a,s,device,root,d=None,stop_after_update=None):
    capture={};old=G.GR._BASE_TRAIN
    def collect(*args,**kwargs):
        res=NEW_TRAIN(*args,**kwargs);capture.update(res);return res
    G.GR._BASE_TRAIN=collect
    try:r=PT.run_cell(FOLD,CONDITION,a,s,device,root,d,stop_after_update)
    finally:G.GR._BASE_TRAIN=old
    p=dest(root,a,s);bank=capture['checkpoint_bank'];first,other,floor=choose(bank)
    if first['update']!=r['best_update']:raise RuntimeError('Recorded E1-first differs from original selection')
    meta={'floor_fraction':FLOOR,'selection_floor':floor,'e1_first_update':first['update'],'p1_floor_update':other['update'],'candidates':[]}
    for b in bank:
        name=f'checkpoints/u{b["update"]}.pt';f=p/name;f.parent.mkdir(exist_ok=True)
        torch.save(b['actor'],f)
        meta['candidates'].append({'update':b['update'],'summary':b['summary'],'path':name,'sha256':C.paths.sha_file(f)})
    selected=p/f'checkpoints/u{other["update"]}.pt'
    shutil.copyfile(selected,p/'p1_actor.pt')
    actor=copy.deepcopy(capture['actor']);actor.load_state_dict(other['actor'])
    cfg,_=C.cells.config();dd=CL.design_of(PT.design() if d is None else d)
    fb=CL.final_bundles(CL.pilot_fold(FOLD),s,dd['final_repeats'])
    final={};hashes={}
    for setting in CL.SETTINGS:
        PL.try_write_heartbeat(Path(root)/FOLD/CONDITION/'heartbeat'/f'schedule_{a}_{s}.json',phase=f'P1-floor evaluation {setting}',update=r['best_update'],commands=r['commands_achieved'])
        rows=EP.EV.evaluate(actor,fb,capture['bank'],cfg,C.S.SETTINGS[setting],device,setting=setting)
        name=f'p1_rows_{setting}.json.gz';hashes[name]=CL.write_rows(p/name,rows);final[setting]=EP.EV.summarise(rows)
    meta.update(actor_sha256=C.paths.sha_file(p/'p1_actor.pt'),final=final,row_hashes=hashes,source=source())
    C.paths.write_json(p/'selection.json',meta)
    r['checkpoint_selection_sha256']=C.paths.sha_lf(p/'selection.json');r['pilot']='S6 paired checkpoint selection 1.0'
    C.paths.write_json(p/'result.json',r)
    return r,meta


def status(a,s,root,d=None,stack=None):
    st=PT.status(FOLD,CONDITION,a,s,root,d,stack,True)
    if st!='complete':return st
    try:
        p=dest(root,a,s);r=C.paths.read_json(p/'result.json');meta=C.paths.read_json(p/'selection.json')
        if C.paths.sha_lf(p/'selection.json')!=r['checkpoint_selection_sha256'] or meta['source']!=source():raise ValueError('selection provenance differs')
        first,other,floor=choose(meta['candidates'])
        if (first['update']!=r['best_update'] or first['update']!=meta['e1_first_update'] or other['update']!=meta['p1_floor_update']
                or floor!=meta['selection_floor'] or meta['floor_fraction']!=FLOOR):raise ValueError('selection rule differs')
        curve=[x for x in r['curve'] if x.get('selectable',True)]
        if [b['update'] for b in meta['candidates']]!=[x['update'] for x in curve]:raise ValueError('Candidate bank incomplete')
        for b,x in zip(meta['candidates'],curve):
            if b['path']!=f'checkpoints/u{b["update"]}.pt' or C.paths.sha_file(p/b['path'])!=b['sha256']:raise ValueError('Candidate weight missing/changed')
            for metric in G.METRICS:
                if b['summary'][metric]['value']!=x['val_'+metric]:raise ValueError('Candidate score differs from training curve')
        if C.paths.sha_file(p/'p1_actor.pt')!=meta['actor_sha256'] or meta['actor_sha256']!=other['sha256']:raise ValueError('Selected P1 actor differs')
        if set(meta['row_hashes'])!={f'p1_rows_{n}.json.gz' for n in CL.SETTINGS} or set(meta['final'])!=set(CL.SETTINGS):raise ValueError('Sensitivity files missing')
        dd=CL.design_of(PT.design() if d is None else d)
        bundles=CL.final_bundles(CL.pilot_fold(FOLD),s,dd['final_repeats']);cfg,_=C.cells.config()
        for setting in CL.SETTINGS:
            name=f'p1_rows_{setting}.json.gz'
            if C.paths.sha_file(p/name)!=meta['row_hashes'][name]:raise ValueError('P1 rows changed')
            rows=CL.read_rows(p/name)
            if not CL.close(EP.EV.summarise(rows),meta['final'][setting]):raise ValueError('P1 summary differs')
            why=CL.check_rows(rows,[b.key for b in bundles],setting,bundles,cfg.goal_steps)
            if why:raise ValueError(why)
    except (OSError,ValueError,KeyError,TypeError,EOFError) as ex:return 'invalid: '+str(ex)
    return 'complete'


def job(item):
    a,s,device,root,*optional=item;d=optional[0] if optional else None
    DEV.configure(device,1);root=Path(root);saved=C.paths.read_json(root/'RUN_LOCK.json')
    if saved['source']!=source() or saved['stack']!=CL.run_stack(device):raise RuntimeError('Worker source/stack differs')
    with PL.single_writer(dest(root,a,s)/'resume'/'writer.lock'):
        why=status(a,s,root,d,saved['stack'])
        if why=='complete':return 'skip',f'skip {a}/s{s}'
        print(f'START {a}/s{s}: {why}',flush=True);run_cell(a,s,device,root,d)
        why=status(a,s,root,d,saved['stack'])
        if why!='complete':raise RuntimeError(why)
        return 'done',f'done {a}/s{s}: both selections evaluated'


def report(root,verify=False,d=None,check_lock=True):
    root=Path(root);saved=C.paths.read_json(root/'RUN_LOCK.json')
    if check_lock:lock(root,saved['stack'])
    records={};errors=[]
    for a,s in plan():
        st=status(a,s,root,d,saved['stack']);print(f'{a}/s{s}: {st}',flush=True)
        if st!='complete':errors.append(f'{a}/s{s}: {st}')
        else:records[a,s]=(C.paths.read_json(dest(root,a,s)/'result.json'),C.paths.read_json(dest(root,a,s)/'selection.json'))
    if errors:raise RuntimeError('Incomplete pilot:\n'+'\n'.join(errors))
    data={'source':source(),'lock':saved,'methods':{},'paired':{},'selection':{}}
    lines=['# S6 paired checkpoint-selection pilot','','Exploratory validation. Ten training trajectories, two selected policies per trajectory. Penalty 5 and training settings unchanged. Selection E1 floor does not guarantee final E1.','',
        '| Learner | Selection | E1 | P1 | Depth | Exposure | Cost/bundle | Joint protection |','|---|---|---|---|---|---|---|---|']
    for a in ARMS:
        for policy in ('e1_first','p1_floor'):
            vals={m:float(np.mean([(records[a,s][0] if policy=='e1_first' else records[a,s][1])['final'][G.SETTING][m]['value'] for s in SEEDS])) for m in G.METRICS}
            data['methods'][a+'/'+policy]=vals
            lines.append(f'| {a} | {policy} | '+' | '.join(f'{vals[m]:.4f}' for m in G.METRICS)+' |')
        ds={m:[records[a,s][1]['final'][G.SETTING][m]['value']-records[a,s][0]['final'][G.SETTING][m]['value'] for s in SEEDS] for m in G.METRICS}
        data['paired'][a]=ds
        lines+=['',f'## P1-floor minus E1-first: {a}','','| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |','|---|---|---|']
        for m,v in ds.items():lines.append(f'| {m} | {np.mean(v):+.4f} | '+' / '.join(f'{x:+.4f}' for x in v)+' |')
    lines+=['','## Selection and final E1 floor audit','','| Learner | Seed | E1-first update | P1-floor update | Final E1 >= 95% of E1-first |','|---|---|---|---|---|']
    for (a,s),(r,m) in records.items():
        e1=r['final'][G.SETTING]['E1']['value'];alt=m['final'][G.SETTING]['E1']['value'];ok=alt>=FLOOR*e1
        data['selection'][f'{a}/s{s}']={k:m[k] for k in ('e1_first_update','p1_floor_update','selection_floor')};data['selection'][f'{a}/s{s}']['final_floor_met']=ok
        lines.append(f'| {a} | {s} | {m["e1_first_update"]} | {m["p1_floor_update"]} | {ok} |')
    lines+=['','No significance, automatic PASS or superiority claim. Same validation attacks select/report; repeats are not independent attacks. No new communication or reward tested. All candidate weights retained.']
    data=json.loads(json.dumps(data));text='\n'.join(lines)+'\n'
    if verify:
        if C.paths.read_json(root/'summary.json')!=data or (root/'SUMMARY.md').read_text(encoding='utf-8')!=text:raise RuntimeError('Summary stale/changed')
        print('VERIFY PASS: all 10 training cells, candidate weights, both policy evaluations and report valid',flush=True)
    else:C.paths.write_json(root/'summary.json',data);(root/'SUMMARY.md').write_text(text,encoding='utf-8');print(text,flush=True)


def smoke(device,fixture=False):
    DEV.configure(device,1);DEV.preflight(device)
    import pilot as CT
    enc=CT.ensure_smoke_encoder(FOLD,0) if fixture else PT.ENCODER_HOME/'encoders'
    d=CL.design_of(dict(budget=400,hp=dict(CL.TINY_HP),select_repeats=1,final_repeats=1,enc_root=str(enc)))
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for a in ARMS:
            plain,pm=run_cell(a,0,device,root/'plain',d)
            try:run_cell(a,0,device,root/'cut',d,stop_after_update=1)
            except ST.Interrupted:pass
            else:raise RuntimeError('Smoke did not interrupt')
            resumed,rm=run_cell(a,0,device,root/'cut',d)
            if any(plain[k]!=resumed[k] for k in ('actor_pt_sha256','final','exploration_hashes','goal_ledger_sha256')) or pm!=rm:raise RuntimeError('Dual selection resume differs')
            st=status(a,0,root/'cut',d,CL.run_stack(device))
            if st!='complete':raise RuntimeError(st)
            print(f'SMOKE PASS {a}: both selections and complete candidate bank resume identically',flush=True)


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('command',choices=('selftest','preflight','smoke','run','report','verify'))
    ap.add_argument('--device',choices=('cpu','cuda'),default='cuda');ap.add_argument('--workers',type=int,default=4)
    ap.add_argument('--root',type=Path,default=RESULTS);ap.add_argument('--smoke-encoder',action='store_true');ap.add_argument('--require-actor',action='store_true')
    args=ap.parse_args(argv);root=(INVOCATION_DIR/args.root).resolve()
    if args.workers<1:ap.error('workers must be positive')
    if args.smoke_encoder and args.command!='smoke':ap.error('Smoke encoder permitted only for smoke')
    if args.command=='selftest':
        import unittest
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_selection'));return int(not r.wasSuccessful() or bool(r.skipped))
    if args.command=='smoke':smoke(args.device,args.smoke_encoder)
    elif args.command in ('run','preflight'):
        stack=preflight(root,args.device)
        if args.command=='run':
            with PL.single_writer(root/'run.lock'):
                lock(root,stack,True)
                def progress(k,msg):
                    print(msg,flush=True)
                    with (root/'run.log').open('a',encoding='utf-8') as f:f.write(f'{k} {msg}\n')
                jobs=[(a,s,args.device,str(root)) for a,s in plan()]
                tally=PL.run_jobs(jobs,'run_selection:job',args.workers,progress,names=[f'{a}/s{s}' for a,s in plan()],status_every=30,extra_paths=[str(HERE)],
                    heartbeat_of=lambda i:root/FOLD/CONDITION/'heartbeat'/f'schedule_{jobs[i][0]}_{jobs[i][1]}.json')
                if tally['failed']:return 1
                report(root)
    elif args.command=='report':
        with PL.single_writer(root/'run.lock'):report(root)
    else:report(root,True)
    return 0
if __name__=='__main__':raise SystemExit(main())
