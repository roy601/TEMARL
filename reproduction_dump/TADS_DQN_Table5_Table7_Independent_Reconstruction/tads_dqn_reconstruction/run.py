"""Run only offline synthetic experiments. No sockets, network or attack tools."""
import argparse,csv,json,platform,sys,time,hashlib
from pathlib import Path
import numpy as np
import torch
from tads.env import Environment
from tads.dqn import DQN
from tads.baselines import select
ROOT=Path(__file__).resolve().parent
T5=['PSO','SA','GA','Greedy','TS','TADS-DQN','ADE','Random']
T7=['TADS-DQN','no_reduction','no_event','no_per','no_cost','random_switch','basic_dqn']
def flags(method):
    return (method in ('no_reduction','basic_dqn'),method not in ('no_event','basic_dqn'),method not in ('no_per','basic_dqn'),method not in ('no_cost','basic_dqn'))
def write_csv(path,rows):
    if not rows: return
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def evaluate(method,seed,epochs,train_steps,cycle_steps,out):
    full,dual,per,cost=flags(method); rng=np.random.default_rng(seed+900000); agent=None; training={}
    if method=='TADS-DQN' or method in set(T7)-{'random_switch'}:
        agent=DQN(seed,full,per); training=agent.train(seed*10000+100000,epochs,train_steps,dual,cost)
        torch.save(agent.model.state_dict(),out/'models'/f'{method}_{seed}.pt')
    env=Environment(seed,20*cycle_steps); cycles=[]; actions=[]
    for cycle in range(20):
        totals=dict(real=0,decoy=0,closed=0,total=0,switches=0,active_added=0); times=[]
        for _ in range(cycle_steps):
            a=None
            if env.trigger(dual):
                start=time.perf_counter_ns()
                a=env.actions(full)[agent.choose(env.obs())] if agent else select(method,env,rng,full,cost)
                times.append((time.perf_counter_ns()-start)/1e6)
            before=env.state.copy(); step=env.t; _,reward,_,c=env.step(a,cost)
            for k in totals: totals[k]+=c[k]
            actions.append(dict(method=method,seed=seed,cycle=cycle+1,step=step,action=str(a),state_before=''.join(map(str,before.ravel())),state_after=''.join(map(str,env.state.ravel())),reward=reward,**{k:c[k] for k in totals}))
        if totals['total']==0: raise RuntimeError('zero offered units in cycle')
        cycles.append(dict(method=method,seed=seed,cycle=cycle+1,**totals,asr=100*totals['real']/totals['total'],decoy_rate=100*totals['decoy']/totals['total'],decision_count=len(times),decision_ms=float(np.mean(times)) if times else None,switch_proxy_pct=100*(totals['switches']+totals['active_added'])/(25*cycle_steps*2)))
    write_csv(out/'raw'/f'{method}_{seed}_steps.csv',actions)
    write_csv(out/'raw'/f'{method}_{seed}_cycles.csv',cycles)
    (out/'raw'/f'{method}_{seed}_training.json').write_text(json.dumps(training,indent=2))
    return cycles

def summarize(rows):
    a=np.array([r['asr'] for r in rows]); ms=[r['decision_ms'] for r in rows if r['decision_ms'] is not None]
    return dict(mean_asr=float(a.mean()),max_asr=float(a.max()),min_asr=float(a.min()),range_asr=float(a.max()-a.min()),sd_asr=float(a.std(ddof=1)),local_decision_ms=float(np.mean(ms)) if ms else None,switch_proxy_pct=float(np.mean([r['switch_proxy_pct'] for r in rows])))
def compare(out,table,rows):
    with (ROOT/'reference'/f'{table}.csv').open() as f: ref={r['method']:r for r in csv.DictReader(f)}
    comparisons=[]
    for r in rows:
        for k,v in ref[r['method']].items():
            if k=='method': continue
            val=r.get(k); target=float(v)
            comparisons.append(dict(method=r['method'],metric=k,published=target,simulated=val,absolute_error_pp=abs(val-target) if val is not None else None,status='NOT_COMPARABLE' if val is None else 'UNVALIDATED_SYNTHETIC'))
    write_csv(out/f'{table}_comparison.csv',comparisons)
def main():
    p=argparse.ArgumentParser(); p.add_argument('--profile',choices=['smoke','full'],default='smoke'); p.add_argument('--table',choices=['5','7','both'],default='both'); p.add_argument('--out',required=True,type=Path); args=p.parse_args()
    out=args.out.resolve(); out.mkdir(parents=True,exist_ok=False); (out/'raw').mkdir(); (out/'models').mkdir()
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    epochs,steps,cycle_steps=(2,50,3) if args.profile=='smoke' else (1000,200,10)
    seeds=[1101,1102,1103]; methods=list(dict.fromkeys((T5 if args.table in ('5','both') else [])+(T7 if args.table in ('7','both') else [])))
    manifest=dict(profile=args.profile,table=args.table,seeds=seeds,epochs=epochs,train_steps=steps,cycle_steps=cycle_steps,python=sys.version,numpy=np.__version__,torch=torch.__version__,platform=platform.platform(),source_hashes={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [ROOT/'run.py',*sorted((ROOT/'tads').glob('*.py'))]},status='RUNNING',environment='SYNTHETIC_OFFLINE')
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    data={}
    try:
        for m in methods:
            # Table 5 uses one sequence; Table 7 uses three sequences. Shared TADS run reused.
            selected=seeds if m in T7 and args.table in ('7','both') else seeds[:1]
            for seed in selected:
                data[m,seed]=evaluate(m,seed,epochs,steps,cycle_steps,out); print(m,seed,'completed',flush=True)
        if args.table in ('5','both'):
            rows=[dict(method=m,**summarize(data[m,seeds[0]])) for m in T5]; write_csv(out/'table5_simulated.csv',rows); compare(out,'table5',rows)
        if args.table in ('7','both'):
            rows=[]; per_run=[]
            for m in T7:
                ss=[summarize(data[m,s]) for s in seeds]; per_run.extend(dict(method=m,seed=s,**z) for s,z in zip(seeds,ss)); rows.append(dict(method=m,**{k:float(np.mean([z[k] for z in ss])) for k in ss[0]}))
            write_csv(out/'table7_per_run.csv',per_run); write_csv(out/'table7_simulated.csv',rows); compare(out,'table7',rows)
        manifest['status']='COMPLETED_SYNTHETIC_RUN'; manifest['original_tables_validated']=0
    except Exception as exc:
        manifest['status']='FAILED'; manifest['error']=repr(exc); raise
    finally: (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
if __name__=='__main__': main()
