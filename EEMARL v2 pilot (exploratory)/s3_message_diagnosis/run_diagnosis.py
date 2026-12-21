"""Frozen S3 message use and response/slot diagnosis. No training."""
from __future__ import annotations
import argparse,json,sys,tempfile
from pathlib import Path
from collections import Counter
import numpy as np
import torch
HERE=Path(__file__).resolve().parent;INVOCATION=Path.cwd()
sys.path.insert(0,str(HERE.parent/'communication_pilot'))
import run_communication as P
M,G,EP,C,CL,PL,DEV=P.M,P.G,P.EP,P.C,P.CL,P.PL,P.DEV
AR=EP.AR;COL=AR.COL;TCOL=AR.TCOL
MODES=P.MODES;ARMS=P.ARMS;SEEDS=tuple(range(5));FOLD='S3';RESULTS=HERE/'results'
FILES=(Path(__file__),HERE/'PROTOCOL.json');LOADED={p.name:C.paths.sha_lf(p) for p in FILES}
D_COLUMNS=('T','agent','normal_action','zero_action','base_action','residual_l2','payload_logits_l2','message_l2','normal_margin','zero_margin')
D={k:i for i,k in enumerate(D_COLUMNS)}

def source():
 if {p.name:C.paths.sha_lf(p) for p in FILES}!=LOADED:raise RuntimeError('Diagnosis code/protocol changed')
 return {'diagnosis':LOADED,'parent':M.source()}
def plan():return [(m,a,s) for m in MODES for a in ARMS for s in SEEDS]
def dest(root,m,a,s):return Path(root)/m/a/f's{s}'
def parent_info(m,a,s,parent,d=None,stack=None):
 st=P.status(FOLD,m,a,s,parent,d,stack)
 if st!='complete':raise RuntimeError(f'Parent {m}/{a}/s{s}: {st}')
 folder=P.dest(parent,FOLD,m,a,s);r=C.paths.read_json(folder/'result.json')
 with M.binding(FOLD,m):
  enc_root=EP.ENCODER_RECORDS if d is None else Path(d['enc_root'])
  rp=EP.registry.record_path('allpos',FOLD,s,enc_root);rec=C.paths.read_json(rp);ck=C.paths.REPO/rec['checkpoint']
  if C.paths.sha_file(ck)!=r['encoder_checkpoint_sha256']:raise RuntimeError('Parent encoder weight bytes differ')
  tr=ck.parent/'train_result.json'
  enc_provenance={'record':C.paths.sha_lf(rp),'training':C.paths.sha_lf(tr)}
 return folder,r,{'actor':r['actor_pt_sha256'],'rows':r['hashes']['rows_'+G.SETTING], 'encoder':r['encoder_checkpoint_sha256'],
  'encoder_provenance':enc_provenance,'identity':r['identity_sha256'],'zero_rows':r['zero_message_hash'],'result':C.paths.sha_lf(folder/'result.json')}

def first_difference(actual,expected,path='rows'):
 if isinstance(actual,dict) and isinstance(expected,dict):
  if set(actual)!=set(expected):return path+': keys differ'
  for k in expected:
   result=first_difference(actual[k],expected[k],path+'.'+str(k))
   if result:return result
 elif isinstance(actual,list) and isinstance(expected,list):
  if len(actual)!=len(expected):return f'{path}: lengths {len(actual)} vs {len(expected)}'
  for i,(a,b) in enumerate(zip(actual,expected)):
   result=first_difference(a,b,f'{path}[{i}]')
   if result:return result
 elif actual!=expected:return f'{path}: actual={actual!r}, expected={expected!r}'
 return None

@torch.no_grad()
def rollout(actor,bundles,bank,cfg,device):
 rows=[];traces=[];decisions=[]
 from eemarl.fusion.reliability import RecentError
 recent_fn=RecentError.from_actor(actor) if actor.needs_recent else None
 actor.eval()
 for start in range(0,len(bundles),EP.EV.BATCH):
  chunk=bundles[start:start+EP.EV.BATCH];envs=[];logs=[[] for _ in chunk]
  for b in chunk:
   ad=M.MessageDiagnostic(cfg,recent_fn=recent_fn,cell_seed=0)
   ad.reset(b,[bank.table(sp) for sp in b.specs],[False]*len(b.specs));envs.append(ad)
  live=[i for i,e in enumerate(envs) if not e.done]
  while live:
   local,h,mask,sighted,recent=EP.EV.actor_tensors([envs[i] for i in live],device)
   # Step only with the canonical parent Module.__call__, never reconstructed logits.
   normal=actor(local,h,mask,sighted,recent=recent)
   zero_local=local.clone();zero_local[:,M.L:]=0
   zero=actor(zero_local,h,mask,sighted,recent=recent)
   base=M.ACT.TwoStreamGatedActor.forward(actor,local[:,:M.L],h,mask,sighted,recent=recent)
   residual=actor.message_branch(local[:,M.L:]);zero_residual=actor.message_branch(zero_local[:,M.L:])
   if not torch.isfinite(normal).all() or not torch.isfinite(zero).all():raise RuntimeError('Nonfinite actor logits')
   act=normal.argmax(-1);za=zero.argmax(-1);ba=base.argmax(-1)
   margin=lambda x: x.topk(2,dim=-1).values[:,0]-x.topk(2,dim=-1).values[:,1]
   values=torch.stack([act.float(),za.float(),ba.float(),residual.norm(dim=-1),(residual-zero_residual).norm(dim=-1),local[:,M.L:].norm(dim=-1),margin(normal),margin(zero)],-1).cpu().numpy().reshape(len(live),4,8)
   acts=act.cpu().numpy().reshape(len(live),4)
   for j,i in enumerate(live):
    T=int(envs[i].env.T)
    for agent in range(4):logs[i].append([T,agent,*[int(x) if k<3 else float(x) for k,x in enumerate(values[j,agent])]])
    envs[i].step(np.asarray(acts[j],np.int64))
   live=[i for i in live if not envs[i].done]
  rows.extend(e.row({'setting':G.SETTING}) for e in envs);traces.extend(e.trace() for e in envs);decisions.extend(logs)
 return rows,traces,decisions

def analyze(rows,traces,decisions,bundles,cfg):
 counts=Counter();sums=Counter();proposed=[0]*6;executed=[0]*6;goals=[]
 for bi,(row,tr,ds,bundle) in enumerate(zip(rows,traces,decisions,bundles)):
  why=AR.check_trace(tr,row,bundle,cfg)
  if why:raise RuntimeError(why)
  for x in ds:
   if len(x)!=len(D_COLUMNS) or not 0<=x[D['agent']]<4 or any(not 0<=x[D[k]]<6 for k in ('normal_action','zero_action','base_action')):raise RuntimeError('Malformed message decision')
  lookup={(x[D['T']],x[D['agent']]):x for x in ds}
  if len(lookup)!=4*len(tr['ticks']) or len(ds)!=len(lookup):raise RuntimeError('Incomplete/duplicate message decisions')
  tickmap={x[TCOL['T']]:x for x in tr['ticks']}
  for tick in tr['ticks']:
   for agent in range(4):
    d=lookup[tick[TCOL['T']],agent]
    if d[D['normal_action']]!=tick[TCOL['proposed']][agent]:raise RuntimeError('Actor decision and executed trajectory disagree')
    if any(not np.isfinite(v) or v<0 for v in d[5:]):raise RuntimeError('Invalid message magnitude/margin')
    counts['agent_decisions']+=1;counts['all_action_changes']+=d[D['normal_action']]!=d[D['zero_action']]
    sums['payload_logits_l2']+=d[D['payload_logits_l2']];sums['residual_l2']+=d[D['residual_l2']]
  # Distinct agent-decisions: two same-zone commands must not double-count message-use frequency.
  reached=set();threat_decisions=set()
  for c in tr['cmds']:
   ag=c[COL['ag']];T=c[COL['T']]
   if ag>=0:reached.add((T,ag))
   if not c[COL['threat']] or not bundle.specs[c[COL['slot']]].p1:continue
   counts['goal_commands']+=1
   if ag<0:counts['undefended_goal_commands']+=1;continue
   threat_decisions.add((T,ag));d=lookup[T,ag];prop=c[COL['prop']];exe=c[COL['d']]
   proposed[prop]+=1;executed[exe]+=1
   denied=bool(c[COL['req']] and not c[COL['granted']]);burn=bool(c[COL['burned_before']]);progress=c[COL['progress_after']]>c[COL['progress_before']]
   counts['goal_high_denied']+=denied;counts['goal_no_high_request']+=not bool(c[COL['req']]);counts['goal_already_exposed']+=burn;counts['goal_progress_events']+=progress
   spec=bundle.specs[c[COL['slot']]];labels=spec.commands[c[COL['t']]]
   ref=AR._reference(cfg,C.S.PRIMARY_RULES,AR.PRIMARY)
   scores=[float(ref.score(labels,a)) for a in range(6)]
   cheap=max((0,1,3,4),key=lambda a:(scores[a],-a));hi=max((2,5),key=lambda a:(scores[a],-a))
   if not burn and scores[cheap]>scores[exe]+1e-9:counts['unexposed_goal_better_cheap_score']+=1
   winners=[i for i,a in enumerate(tickmap[T][TCOL['executed']]) if a in C.S.HIGH]
   serving=[dict(slot=x[COL['slot']],agent=x[COL['ag']],threat=x[COL['threat']],burned=x[COL['burned_before']]) for x in tr['cmds'] if x[COL['T']]==T]
   goals.append(dict(bundle=bi,key=bundle.key,slot=c[COL['slot']],T=T,t=c[COL['t']],agent=ag,proposed=prop,executed=exe,
    high_denied=denied,already_exposed=burn,engaged=bool(c[COL['engaged']]),progress_added=bool(progress),slot_winners=winners,commands_this_tick=serving,
    chosen_score=scores[exe],best_cheap_action=cheap,best_cheap_score=scores[cheap],best_high_action=hi,best_high_score=scores[hi],
    zero_message_action=d[D['zero_action']],payload_logits_l2=d[D['payload_logits_l2']]))
  for prefix,keys in (('attacked',reached),('goal',threat_decisions)):
   counts[prefix+'_decisions']+=len(keys)
   counts[prefix+'_action_changes']+=sum(lookup[k][D['normal_action']]!=lookup[k][D['zero_action']] for k in keys)
   sums[prefix+'_payload_logits_l2']+=sum(lookup[k][D['payload_logits_l2']] for k in keys)
 return {'counts':dict(counts),'sums':dict(sums),'goal_proposed':proposed,'goal_executed':executed,'classification':AR.classify(traces)},goals


def run_cell(m,a,s,device,root,parent=P.RESULTS,d=None,stack=None):
 folder,r,provenance=parent_info(m,a,s,parent,d,stack)
 with M.binding(FOLD,m):
  dd=EP.production_design() if d is None else d
  encoder,rec=EP.registry.load('allpos',CL.pilot_fold(FOLD),s,device,out_root=Path(dd['enc_root']))
  if rec['checkpoint_sha256']!=r['encoder_checkpoint_sha256']:raise RuntimeError('Encoder differs from parent')
  with torch.random.fork_rng(devices=[]):actor=M.MessageActor().to(device)
  actor.configure_reliability(encoder);actor.load_state_dict(torch.load(folder/'actor.pt',map_location=device,weights_only=True));actor.eval()
  bank=C.M.HistoryBank(encoder,C.cells.data.W,device,h_zero=False);cfg,_=C.cells.config();bundles=CL.final_bundles(CL.pilot_fold(FOLD),s,CL.design_of(dd)['final_repeats'])
  rows,traces,decisions=rollout(actor,bundles,bank,cfg,device)
  expected=CL.read_rows(folder/f'rows_{G.SETTING}.json.gz')
  mismatch=first_difference(C.paths._clean(rows),expected)
  if mismatch:raise RuntimeError('Normal replay differs from parent: '+mismatch+'; exact check retained, no results accepted')
  analysis,goals=analyze(rows,traces,decisions,bundles,cfg)
  p=dest(root,m,a,s);p.mkdir(parents=True,exist_ok=True)
  hashes={name:CL.write_rows(p/(name+'.json.gz'),data) for name,data in (('rows',rows),('traces',traces),('messages',decisions),('goal_decisions',goals))}
  out=dict(mode=m,arm=a,seed=s,source=source(),parent=provenance,hashes=hashes,analysis=analysis,
   normal=EP.EV.summarise(rows),parent_zero_message=r['zero_message_summary'],decision_columns=D_COLUMNS)
  C.paths.write_json(p/'result.json',out)
  return out

def valid(m,a,s,root,parent,d=None,stack=None):
 try:
  p=dest(root,m,a,s);r=C.paths.read_json(p/'result.json');folder,old,pr=parent_info(m,a,s,parent,d,stack)
  if r['source']!=source() or r['parent']!=pr or (r['mode'],r['arm'],r['seed'])!=(m,a,s) or r['decision_columns']!=list(D_COLUMNS):return False
  names=('rows','traces','messages','goal_decisions')
  if set(r['hashes'])!=set(names):return False
  for n in names:
   if C.paths.sha_file(p/(n+'.json.gz'))!=r['hashes'][n]:return False
  data={n:CL.read_rows(p/(n+'.json.gz')) for n in names}
  if data['rows']!=CL.read_rows(folder/f'rows_{G.SETTING}.json.gz'):return False
  with M.binding(FOLD,m):dd=EP.production_design() if d is None else d
  bundles=CL.final_bundles(CL.pilot_fold(FOLD),s,CL.design_of(dd)['final_repeats']);cfg,_=C.cells.config()
  if not (len(data['rows'])==len(data['traces'])==len(data['messages'])==len(bundles)):return False
  analysis,goals=analyze(data['rows'],data['traces'],data['messages'],bundles,cfg)
  return C.paths._clean(analysis)==r['analysis'] and C.paths._clean(goals)==data['goal_decisions'] and CL.close(EP.EV.summarise(data['rows']),r['normal']) and old['zero_message_summary']==r['parent_zero_message']
 except (OSError,ValueError,KeyError,TypeError,EOFError,RuntimeError):return False

def manifest(parent,stack=None):
 return {f'{m}/{a}/s{s}':parent_info(m,a,s,parent,stack=stack)[2] for m,a,s in plan()}
def lock(root,parent,stack,write=False):
 want={'source':source(),'parents':manifest(parent,stack),'stack':stack}
 path=Path(root)/'RUN_LOCK.json'
 if path.exists() and C.paths.read_json(path)!=want:raise RuntimeError('Diagnosis source/parent/stack lock differs')
 if write and not path.exists():C.paths.write_json(path,want)
def preflight(root,parent,device):
 DEV.configure(device,1);print(DEV.preflight(device),flush=True)
 stack=C.paths.read_json(parent/'RUN_LOCK.json')['stack']
 if CL.run_stack(device)!=stack:raise RuntimeError('Use original communication training device/software/thread stack')
 for s in SEEDS:
  with M.binding(FOLD,'peer'):EP.fresh_encoder(s,device)
 lock(root,parent,stack);print('PREFLIGHT PASS: 20 frozen S3 policies, no training',flush=True);return stack

def report(root,parent,d=None,check_lock=True):
 root=Path(root);stack=C.paths.read_json(root/'RUN_LOCK.json')['stack']
 if check_lock:lock(root,parent,stack)
 records={};errors=[]
 for m,a,s in plan():
  ok=valid(m,a,s,root,parent,d,stack);print(f'{m}/{a}/s{s}: {"valid" if ok else "MISSING/INVALID"}',flush=True)
  if ok:records[m,a,s]=C.paths.read_json(dest(root,m,a,s)/'result.json')
  else:errors.append(f'{m}/{a}/s{s}')
 if errors:raise RuntimeError('Incomplete diagnosis: '+', '.join(errors))
 out={'source':source(),'cells':{'/'.join(map(str,k)):v for k,v in records.items()}}
 lines=['# S3 message-use and response/slot diagnosis','','No training. Normal replay matched every parent primary episode. Same-state zero-message comparisons are action/logit diagnostics, not P1 counterfactuals. Parent episode-level zero-message results are reported separately.','',
  '| Mode | Learner | E1 | P1 | Goal decision action-change % | Attacked decision action-change % | Parent full-zero P1 change (pp) | Goal-high denied | Unexposed goals with higher cheap score |','|---|---|---|---|---|---|---|---|---|']
 for m in MODES:
  for a in ARMS:
   rs=[records[m,a,s] for s in SEEDS];counts=Counter()
   for r in rs:counts.update(r['analysis']['counts'])
   ratio=lambda key:100*counts[key+'_action_changes']/counts[key+'_decisions'] if counts[key+'_decisions'] else None
   lines.append(f'| {m} | {a} | {np.mean([r["normal"]["E1"]["value"] for r in rs]):.3f} | {100*np.mean([r["normal"]["P1"]["value"] for r in rs]):.2f}% | {ratio("goal")} | {ratio("attacked")} | {100*np.mean([r["parent_zero_message"]["P1"]["value"]-r["normal"]["P1"]["value"] for r in rs]):+.3f} | {counts["goal_high_denied"]} | {counts["unexposed_goal_better_cheap_score"]} |')
 lines+=['','Per-seed response histograms, exposure/denial/lost-pathway associations, slot uses and partner events are in summary.json and cell results. Each defended goal command, its slot winners and message sensitivity are in goal_decisions.json.gz. Denial and exposure are not mutually exclusive; counts do not prove causal loss attribution. Per-command payoff alternatives ignore future exposure/partner value and do not establish better full-episode P1. All rows/traces are retrospective. No goal labels are fed to the actor, no weights updated, no sealed test opened.']
 return C.paths._clean(out),'\n'.join(lines)+'\n'

def main(argv=None):
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('command',choices=('selftest','preflight','run','verify'));ap.add_argument('--device',choices=('cpu','cuda'),default='cuda');ap.add_argument('--root',type=Path,default=RESULTS);ap.add_argument('--parent',type=Path,default=P.RESULTS)
 args=ap.parse_args(argv);root=(INVOCATION/args.root).resolve();parent=(INVOCATION/args.parent).resolve()
 if args.command=='selftest':
  import unittest
  r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_diagnosis'));return int(not r.wasSuccessful() or bool(r.skipped))
 if args.command in ('preflight','run'):
  stack=preflight(root,parent,args.device)
  if args.command=='preflight':return 0
 else:stack=C.paths.read_json(root/'RUN_LOCK.json')['stack']
 with PL.single_writer(root/'run.lock'):
  if args.command=='run':
   lock(root,parent,stack,True)
   for i,(m,a,s) in enumerate(plan()):
    if not valid(m,a,s,root,parent,stack=stack):run_cell(m,a,s,args.device,root,parent,stack=stack)
    print(f'FROZEN POLICIES {i+1}/{len(plan())}: {m}/{a}/s{s}',flush=True)
  data,text=report(root,parent)
  if args.command=='verify':
   if C.paths.read_json(root/'summary.json')!=data or (root/'SUMMARY.md').read_text(encoding='utf-8')!=text:raise RuntimeError('Summary stale or modified')
   print('VERIFY PASS: all frozen policies, parent-matched rows, message traces and diagnoses valid',flush=True)
  else:C.paths.write_json(root/'summary.json',data);(root/'SUMMARY.md').write_text(text,encoding='utf-8');print(text,flush=True)
 return 0
if __name__=='__main__':raise SystemExit(main())
