"""40-cell S2/S3 delayed communication versus own-information control; no new world rules."""
from __future__ import annotations
import argparse,copy,json,tempfile
from pathlib import Path
import torch
import numpy as np
INVOCATION=Path.cwd()
import messages as M
G,EP,C,CL,PL,DEV=M.G,M.EP,M.C,M.CL,M.PL,M.DEV
HERE=Path(__file__).resolve().parent;RESULTS=HERE/'results'
FOLDS=('S2','S3');MODES=('self','peer');ARMS=EP.ARMS;SEEDS=tuple(range(5));BASE_TRAIN=G.GR._BASE_TRAIN

def plan():return [(f,m,a,s) for f in FOLDS for m in MODES for a in ARMS for s in SEEDS]
def dest(root,f,m,a,s):return CL.cell_dir(a,f,s,Path(root)/f/m/'goal_loss'/'schedule')
def design(f):
 with M.binding(f,'self'):return EP.production_design()
def encoder_manifest(device=None):
 out={};stacks=[]
 for f in FOLDS:
  with M.binding(f,'self'):
   stacks.append(C.paths.read_json(EP.ENCODER_HOME/'STACK.json')['stack'])
   for s in SEEDS:
    rp=EP.registry.record_path('allpos',f,s,EP.ENCODER_RECORDS);r=C.paths.read_json(rp);ck=C.paths.REPO/r['checkpoint'];tr=C.paths.read_json(ck.parent/'train_result.json')
    if (not ck.resolve().is_relative_to(EP.ENCODER_TRAINED.resolve()) or r['test_used'] or r['update_cap']!=C.cells.R.ENCODER_BUDGET['allpos']
      or CL.encoder_sha(C.arms.get(ARMS[0]),f,s,EP.ENCODER_RECORDS,CL.pilot_fold(f))!=r['checkpoint_sha256']
      or C.paths.sha_file(ck)!=r['checkpoint_sha256'] or tr['checkpoint_sha256']!=r['checkpoint_sha256']
      or tr['identity']!=r['training_identity'] or tr['execution_code']!=C.paths.execution_code_identity()):raise RuntimeError('Encoder provenance differs')
    if device is not None:EP.fresh_encoder(s,device);print(f'encoder {f}/s{s}: loaded and verified',flush=True)
    out[f'{f}/s{s}']={'record':C.paths.sha_lf(rp),'checkpoint':r['checkpoint_sha256'],'training_result':C.paths.sha_lf(ck.parent/'train_result.json')}
 if any(x!=stacks[0] for x in stacks):raise RuntimeError('S2/S3 encoder software/device stacks differ')
 return out,stacks[0]
def lock(root,stack,write=False):
 enc,enc_stack=encoder_manifest()
 if stack!=enc_stack:raise RuntimeError('Encoder and RL stack differ')
 want={'source':M.source(),'stack':stack,'encoders':enc,'protocol':C.paths.read_json(HERE/'PROTOCOL.json')}
 p=Path(root)/'RUN_LOCK.json'
 if p.exists() and C.paths.read_json(p)!=want:raise RuntimeError('Source/protocol/stack/encoder run lock differs')
 if write and not p.exists():C.paths.write_json(p,want)
def preflight(root,device):
 DEV.configure(device,1);print(DEV.preflight(device),flush=True);encoder_manifest(device)
 stack=CL.run_stack(device);lock(root,stack);print('PREFLIGHT PASS: 40 cells, no encoder training',flush=True);return stack

def run_cell(f,m,a,s,device,root,d=None,stop_after_update=None):
 capture={};old=G.GR._BASE_TRAIN
 def collect(*args,**kw):
  res=BASE_TRAIN(*args,**kw);capture.update(res);return res
 G.GR._BASE_TRAIN=collect
 try:
  with M.binding(f,m):
   dd=EP.production_design() if d is None else d
   r=G.run_cell('goal_loss',a,s,device,Path(root)/f/m,dd,stop_after_update)
   p=dest(root,f,m,a,s);cfg,_=C.cells.config();fb=CL.final_bundles(CL.pilot_fold(f),s,CL.design_of(dd)['final_repeats'])
   M.ZERO=True
   try:rows=EP.EV.evaluate(capture['actor'],fb,capture['bank'],cfg,device=device,setting=G.SETTING)
   finally:M.ZERO=False
   r.update(pilot='S2/S3 delayed raw-message pilot 1.0',message_source=M.source(),message_mode=m,message_actor_parameters=sum(x.numel() for x in capture['actor'].parameters()),
    zero_message_hash=CL.write_rows(p/'rows_zero_message.json.gz',rows),zero_message_summary=EP.EV.summarise(rows))
   C.paths.write_json(p/'result.json',r);return r
 finally:G.GR._BASE_TRAIN=old

def status(f,m,a,s,root,d=None,stack=None):
 with M.binding(f,m):
  dd=EP.production_design() if d is None else d
  st=G.status('goal_loss',a,s,Path(root)/f/m,dd,stack,True)
  if st!='complete':return st
  try:
   p=dest(root,f,m,a,s);r=C.paths.read_json(p/'result.json')
   with torch.random.fork_rng(devices=[]):n=sum(x.numel() for x in M.MessageActor().parameters())
   if r['message_source']!=M.source() or r['message_mode']!=m or r['message_actor_parameters']!=n:return 'invalid: message identity/architecture differs'
   if C.paths.sha_file(p/'rows_zero_message.json.gz')!=r['zero_message_hash']:return 'invalid: zero-message rows changed'
   rows=CL.read_rows(p/'rows_zero_message.json.gz');cfg,_=C.cells.config();bundles=CL.final_bundles(CL.pilot_fold(f),s,CL.design_of(dd)['final_repeats'])
   why=CL.check_rows(rows,[b.key for b in bundles],G.SETTING,bundles,cfg.goal_steps)
   if why or not CL.close(EP.EV.summarise(rows),r['zero_message_summary']):return 'invalid: zero-message evaluation differs '+str(why)
  except (OSError,ValueError,KeyError,TypeError,EOFError) as ex:return 'invalid: '+str(ex)
  return 'complete'

def job(item):
 f,m,a,s,device,root,*optional=item;d=optional[0] if optional else None;root=Path(root);DEV.configure(device,1)
 saved=C.paths.read_json(root/'RUN_LOCK.json')
 if saved['source']!=M.source() or saved['stack']!=CL.run_stack(device):raise RuntimeError('Worker source/stack differs')
 with PL.single_writer(dest(root,f,m,a,s)/'resume'/'writer.lock'):
  st=status(f,m,a,s,root,d,saved['stack'])
  if st=='complete':return 'skip',f'skip {f}/{m}/{a}/s{s}'
  print(f'START {f}/{m}/{a}/s{s}: {st}',flush=True);run_cell(f,m,a,s,device,root,d)
  st=status(f,m,a,s,root,d,saved['stack'])
  if st!='complete':raise RuntimeError(st)
  return 'done',f'done {f}/{m}/{a}/s{s}'

def report(root,verify=False,d=None,check_lock=True):
 root=Path(root);saved=C.paths.read_json(root/'RUN_LOCK.json')
 if check_lock:lock(root,saved['stack'])
 records={};errors=[]
 for f,m,a,s in plan():
  st=status(f,m,a,s,root,d,saved['stack']);print(f'{f}/{m}/{a}/s{s}: {st}',flush=True)
  if st!='complete':errors.append(f'{f}/{m}/{a}/s{s}: {st}')
  else:records[f,m,a,s]=C.paths.read_json(dest(root,f,m,a,s)/'result.json')
 if errors:raise RuntimeError('Incomplete pilot:\n'+'\n'.join(errors))
 out={'source':M.source(),'lock':saved,'methods':{},'paired':{},'zero_message':{},'parameters':{}}
 lines=['# S2/S3 delayed communication pilot','','Exploratory validation. Fixed raw broadcast, learned receiver; self-information capacity control. Forty fresh training cells; unchanged natural workload and goal-loss objective. Not a learned sender protocol.','',
 '| Fold | Mode | Learner | E1 | P1 | Depth | Exposure | Cost/bundle | Joint protection |','|---|---|---|---|---|---|---|---|---|']
 for f in FOLDS:
  for m in MODES:
   for a in ARMS:
    vals={k:float(np.mean([records[f,m,a,s]['final'][G.SETTING][k]['value'] for s in SEEDS])) for k in G.METRICS}
    out['methods'][f'{f}/{m}/{a}']=vals;lines.append(f'| {f} | {m} | {a} | '+' | '.join(f'{vals[k]:.4f}' for k in G.METRICS)+' |')
  for a in ARMS:
   ds={k:[records[f,'peer',a,s]['final'][G.SETTING][k]['value']-records[f,'self',a,s]['final'][G.SETTING][k]['value'] for s in SEEDS] for k in G.METRICS}
   out['paired'][f'{f}/{a}']=ds
   lines+=['',f'## Peer minus self: {f}/{a}','','| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |','|---|---|---|']
   for k,v in ds.items():lines.append(f'| {k} | {np.mean(v):+.4f} | '+' / '.join(f'{x:+.4f}' for x in v)+' |')
 for (f,m,a,s),r in records.items():
  name=f'{f}/{m}/{a}/s{s}';out['parameters'][name]=r['message_actor_parameters']
  out['zero_message'][name]={k:r['zero_message_summary'][k]['value']-r['final'][G.SETTING][k]['value'] for k in G.METRICS}
 lines+=['','Zero-message minus normal evaluation differences and actor parameter counts are in summary.json. Both modes have identical actor size and critic information. Message interventions establish dependence only, not timing causality. Full per-cell primary/sensitivity and episode data remain in result files. Selection/reporting reuse attacks, draws are dependent; no significance or superiority claim.']
 out=json.loads(json.dumps(out));text='\n'.join(lines)+'\n'
 if verify:
  if C.paths.read_json(root/'summary.json')!=out or (root/'SUMMARY.md').read_text(encoding='utf-8')!=text:raise RuntimeError('Summary stale/changed')
  print('VERIFY PASS: all 40 cells, actor weights, traces, ledgers and message interventions valid',flush=True)
 else:C.paths.write_json(root/'summary.json',out);(root/'SUMMARY.md').write_text(text,encoding='utf-8');print(text,flush=True)

def smoke(device,fixture=False):
 DEV.configure(device,1);DEV.preflight(device)
 import pilot as CT
 with tempfile.TemporaryDirectory() as td:
  for f in FOLDS:
   with M.binding(f,'self'):enc=CT.ensure_smoke_encoder(f,0) if fixture else EP.ENCODER_RECORDS
   d=CL.design_of(dict(budget=400,hp=dict(CL.TINY_HP),select_repeats=1,final_repeats=1,enc_root=str(enc)))
   for m in MODES:
    for a in ARMS:
     root=Path(td);plain=run_cell(f,m,a,0,device,root/'plain',d)
     try:run_cell(f,m,a,0,device,root/'cut',d,stop_after_update=1)
     except EP.T.Interrupted:pass
     else:raise RuntimeError('Smoke did not interrupt')
     resumed=run_cell(f,m,a,0,device,root/'cut',d)
     for k in ('actor_pt_sha256','final','exploration_hashes','goal_ledger_sha256','zero_message_hash','zero_message_summary'):
      if plain[k]!=resumed[k]:raise RuntimeError(f'Resume differs: {f}/{m}/{a}/{k}')
     st=status(f,m,a,0,root/'cut',d,CL.run_stack(device))
     if st!='complete':raise RuntimeError(st)
     print(f'SMOKE PASS {f}/{m}/{a}: complete resume identical',flush=True)

def main(argv=None):
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('command',choices=('selftest','preflight','smoke','run','verify','report'))
 ap.add_argument('--device',choices=('cpu','cuda'),default='cuda');ap.add_argument('--workers',type=int,default=4);ap.add_argument('--root',type=Path,default=RESULTS)
 ap.add_argument('--require-actor',action='store_true');ap.add_argument('--smoke-encoder',action='store_true');args=ap.parse_args(argv);root=(INVOCATION/args.root).resolve()
 if args.workers<1:ap.error('workers must be positive')
 if args.smoke_encoder and args.command!='smoke':ap.error('Fixture encoder only permitted for smoke')
 if args.command=='selftest':
  import unittest
  r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_communication'));return int(not r.wasSuccessful() or bool(r.skipped))
 if args.command=='smoke':smoke(args.device,args.smoke_encoder)
 elif args.command in ('preflight','run'):
  stack=preflight(root,args.device)
  if args.command=='run':
   with PL.single_writer(root/'run.lock'):
    lock(root,stack,True)
    def progress(k,msg):
     print(msg,flush=True)
     with (root/'run.log').open('a',encoding='utf-8') as fp:fp.write(f'{k} {msg}\n')
    jobs=[(*x,args.device,str(root)) for x in plan()]
    tally=PL.run_jobs(jobs,'run_communication:job',args.workers,progress,names=['/'.join(map(str,x)) for x in plan()],status_every=30,extra_paths=[str(HERE)],
     heartbeat_of=lambda i:root/jobs[i][0]/jobs[i][1]/'goal_loss'/'heartbeat'/f'schedule_{jobs[i][2]}_{jobs[i][3]}.json')
    if tally['failed']:return 1
    report(root)
 elif args.command=='report':
  with PL.single_writer(root/'run.lock'):report(root)
 else:report(root,True)
 return 0
if __name__=='__main__':raise SystemExit(main())
