"""PPO for the safe collection mission. Actors and IPPO critics are strictly local."""
import copy
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import random
import sys

import numpy as np
import torch
from torch import nn
from torch.distributions import Categorical

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
SAFE=HERE.parent/'casinolimit_safe_collection'
sys.path.insert(0,str(SAFE))
from mission import Mission,Config,Action
from run_audit import corpus,digest,canonical

WORLD=Config(messages=False,k=1)
SEEDS=tuple(range(5))
ARMS=('MAPPO','independent_IPPO')
HP=dict(budget=131072,envs=8,rollout=64,epochs=4,minibatches=4,lr=0.0003,
        gamma=.99,lam=.95,clip=.2,entropy=.02,grad=.5,checks=4,select_bundles=24,eval_bundles=48)
# The public label universe is fixed by the existing processed corpus, never fitted to evaluation outcomes.
def vocabulary():
    v=json.loads((REPO/'casinolimit_real/out/vocab.json').read_text())
    if isinstance(v,list):return tuple(v)
    if 'techniques' in v:return tuple(v['techniques'])
    if 'labels' in v:return tuple(v['labels'])
    if 'parent_techniques' in v:return tuple(v['parent_techniques'])
    raise ValueError('unsupported vocabulary schema')

def setup(seed,device):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark=False
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.manual_seed(seed)
    if device=='cuda' and not torch.cuda.is_available():raise RuntimeError('CUDA unavailable')

def local(obs,labels):
    index={v:i for i,v in enumerate(labels)}
    x=np.zeros((4,16+16*len(labels)),np.float32)
    for i,o in enumerate(obs):
        x[i,o['zone']]=1
        x[i,4+o['last_executed']]=1
        ss=o['sessions']
        x[i,10:14]=[len(ss)/3,sum(s['mission_attempt'] for s in ss)/3,
                    sum(s['decoy'] for s in ss)/3,sum(s['isolated'] for s in ss)/3]
        # No peer inbox, global load, raw stream identity, time, goal, or hidden exposure.
        hist=o['history'][-16:]
        for j,step in enumerate(hist,start=16-len(hist)):
            for label in step:x[i,16+j*len(labels)+index[label]]=1
    return x

def global_state(env):
    # Current state only, no future commands or random draws. Three fixed stream slots.
    x=[]
    for s,r in zip(env.streams,env.runs):
        x.extend([s['index']/len(r['commands']),s['stage']/4,
                  env.location(s)/3,float(s['exposed']),float(s['isolated']),
                  s['ttl']/3,s['hits']/2,float(s['status'] in ('active','collecting'))])
    return np.asarray(x,np.float32)

class Actor(nn.Module):
    def __init__(self,nlabels):
        super().__init__()
        self.nlabels=nlabels
        self.history=nn.GRU(nlabels,32,batch_first=True)
        self.net=nn.Sequential(nn.Linear(48,128),nn.Tanh(),nn.Linear(128,128),nn.Tanh(),nn.Linear(128,6))
    def forward(self,x):
        _,h=self.history(x[:,16:].reshape(-1,16,self.nlabels))
        return self.net(torch.cat([x[:,:16],h[-1]],-1))

class Critic(nn.Module):
    def __init__(self,width):
        super().__init__()
        self.net=nn.Sequential(nn.Linear(width,128),nn.Tanh(),nn.Linear(128,128),nn.Tanh(),nn.Linear(128,1))
    def forward(self,x):return self.net(x).squeeze(-1)

class Learner:
    def __init__(self,arm,seed,labels,device,hp):
        setup(seed,device)
        self.arm,self.device,self.labels,self.hp=arm,device,labels,hp
        self.actors=nn.ModuleList([Actor(len(labels)) for _ in range(4)]).to(device)
        # Same four separate actors for both methods. Only critic inputs differ.
        width=16+16*len(labels)+(24 if arm=='MAPPO' else 0)
        self.critics=nn.ModuleList([Critic(width) for _ in range(4)]).to(device)
        self.ao=[torch.optim.Adam(a.parameters(),lr=hp['lr']) for a in self.actors]
        self.co=[torch.optim.Adam(c.parameters(),lr=hp['lr']) for c in self.critics]
        self.generator=torch.Generator(device=device).manual_seed(seed+29000)
        self.order=np.random.default_rng(seed+37000)
    def features(self,envs):
        x=np.stack([local(e.observe(),self.labels) for e in envs])
        c=x.copy()
        if self.arm=='MAPPO':
            g=np.stack([global_state(e) for e in envs])
            c=np.concatenate([c,np.repeat(g[:,None,:],4,axis=1)],-1)
        return torch.as_tensor(x,device=self.device),torch.as_tensor(c,device=self.device)
    @torch.no_grad()
    def act(self,x,c,greedy=False):
        ds=[Categorical(logits=a(x[:,i])) for i,a in enumerate(self.actors)]
        ac=torch.stack([d.logits.argmax(-1) if greedy else torch.multinomial(d.probs,1,generator=self.generator).squeeze(-1) for d in ds],1)
        lp=torch.stack([d.log_prob(ac[:,i]) for i,d in enumerate(ds)],1)
        v=torch.stack([a(c[:,i]) for i,a in enumerate(self.critics)],1)
        return ac,lp,v
    def update(self,x,c,act,lp,values,adv,ret):
        diag=[]
        for i in range(4):
            # Local statistics and independent optimizer steps, even with team reward.
            a=adv[:,i]; a=(a-a.mean())/(a.std(unbiased=False)+1e-8)
            for _ in range(self.hp['epochs']):
                for ix in np.array_split(self.order.permutation(len(x)),min(self.hp['minibatches'],len(x))):
                    ix=torch.as_tensor(ix,device=self.device)
                    d=Categorical(logits=self.actors[i](x[ix,i]))
                    ratio=(d.log_prob(act[ix,i])-lp[ix,i]).exp()
                    loss=-torch.minimum(ratio*a[ix],ratio.clamp(1-self.hp['clip'],1+self.hp['clip'])*a[ix]).mean()-self.hp['entropy']*d.entropy().mean()
                    value=self.critics[i](c[ix,i])
                    vl=torch.nn.functional.smooth_l1_loss(value,ret[ix,i])
                    if not torch.isfinite(loss+vl):raise FloatingPointError('nonfinite PPO loss')
                    for model,opt,l in ((self.actors[i],self.ao[i],loss),(self.critics[i],self.co[i],vl)):
                        opt.zero_grad(set_to_none=True); l.backward()
                        nn.utils.clip_grad_norm_(model.parameters(),self.hp['grad'],error_if_nonfinite=True)
                        opt.step()
                    diag.append([loss.item(),vl.item(),d.entropy().mean().item()])
        return np.mean(diag,0).tolist()
    def state(self):
        return dict(actors=self.actors.state_dict(),critics=self.critics.state_dict(),ao=[o.state_dict() for o in self.ao],
                    co=[o.state_dict() for o in self.co],generator=self.generator.get_state(),order=self.order.bit_generator.state)
    def restore(self,s):
        self.actors.load_state_dict(s['actors']);self.critics.load_state_dict(s['critics'])
        for opts,key in ((self.ao,'ao'),(self.co,'co')):
            for o,v in zip(opts,s[key]):o.load_state_dict(v)
        self.generator.set_state(s['generator'].cpu());self.order.bit_generator.state=s['order']

def gae(rew,done,v,last,gamma,lam):
    out=torch.zeros_like(v); carry=torch.zeros_like(last)
    for t in reversed(range(len(rew))):
        nxt=last if t==len(rew)-1 else v[t+1]
        live=1-done[t,:,None]
        carry=rew[t,:,None]+gamma*live*nxt-v[t]+gamma*lam*live*carry
        out[t]=carry
    return out,out+v

def split_data(fold):
    runs,folds=corpus(); f=folds[fold]
    parts={s:sorted(r for r in f[key] if len(runs[r]['commands'])>=8) for s,key in
           [('train','train_runs'),('select','val_runs'),('eval','test_runs')]}
    if any(set(parts[a])&set(parts[b]) for a,b in [('train','select'),('train','eval'),('select','eval')]):
        raise AssertionError('split leakage')
    return runs,parts

def new_env(runs,ids,rng):
    chosen=rng.sample(ids,3)
    return Mission([runs[r] for r in chosen],rng.randrange(2**48),WORLD)

def evaluation_jobs(ids,seed,count):
    rng=random.Random(seed)
    return [(rng.sample(ids,3),rng.randrange(2**48)) for _ in range(count)]

@torch.no_grad()
def evaluate(learner,runs,jobs):
    envs=[Mission([runs[r] for r in ids],seed,WORLD) for ids,seed in jobs]
    for e in envs:e.episode_return=0.
    live=list(envs)
    while live:
        x,c=learner.features(live)
        act,_,_=learner.act(x,c,True)
        for e,actions in zip(live,act.cpu().tolist()):
            _,reward,_,_=e.step([Action(a) for a in actions]);e.events.clear()
            e.episode_return+=reward
        live=[e for e in live if not e.done]
    rows=[dict(e.summary(),episodic_return=e.episode_return) for e in envs]
    keys=('E1','depth','synthetic_P1','pre_E1','post_E1','compromise','unresolved','cost_per_bundle','exposed','handoffs','episodic_return')
    summary={k:float(np.mean([r[k] for r in rows])) for k in keys}
    total=sum(r['engaged_total'] for r in rows)
    summary['cost_per_engaged']=sum(r['cost_per_bundle'] for r in rows)/total if total else None
    return summary,rows

def atomic_save(obj,path):
    tmp=path.with_suffix(path.suffix+'.tmp');torch.save(obj,tmp);tmp.replace(path)

def train(arm,fold,seed,device,hp,out,identity,stop_updates=None):
    labels=vocabulary(); runs,parts=split_data(fold)
    l=Learner(arm,seed,labels,device,hp)
    rng=random.Random(79000+fold*1000+seed)
    envs=[new_env(runs,parts['train'],rng) for _ in range(hp['envs'])]
    steps=commands=updates=0; curves=[]; best=None
    resume=out/'resume.pt'
    if resume.exists():
        s=torch.load(resume,map_location=device,weights_only=False)
        if s['identity']!=identity:raise ValueError('resume identity mismatch')
        l.restore(s['learner']);envs=s['envs'];rng.setstate(s['rng'])
        steps,commands,updates,curves,best=s['steps'],s['commands'],s['updates'],s['curves'],s['best']
    select=evaluation_jobs(parts['select'],82000+fold, hp['select_bundles'])
    while steps<hp['budget']:
        trajectory=[]
        for _ in range(hp['rollout']):
            remaining=hp['budget']-steps
            n=min(remaining,len(envs))
            if n==0:break
            x,c=l.features(envs[:n]);a,lp,v=l.act(x,c)
            rewards=[];done=[]
            for i,action in enumerate(a.cpu().tolist()):
                e=envs[i];_,r,d,info=e.step([Action(int(k)) for k in action]); e.events.clear()
                rewards.append(r);done.append(d);commands+=len(info['rows'])
                if d:envs[i]=new_env(runs,parts['train'],rng)
            # Budget and batch widths are checked before training to keep the final rollout rectangular.
            trajectory.append((x,c,a,lp,v,torch.tensor(rewards,device=device),torch.tensor(done,device=device,dtype=torch.float32)))
            steps+=n
        x,c,a,lp,v,r,d=[torch.stack(t) for t in zip(*trajectory)]
        with torch.no_grad():
            xx,cc=l.features(envs);_,_,last=l.act(xx,cc,True)
            adv,ret=gae(r,d,v,last,hp['gamma'],hp['lam'])
        loss=l.update(x.flatten(0,1),c.flatten(0,1),a.flatten(0,1),lp.flatten(0,1),v.flatten(0,1),adv.flatten(0,1),ret.flatten(0,1))
        updates+=1
        interval=max(1,hp['budget']//hp['checks'])
        if steps//interval > (steps-len(trajectory)*hp['envs'])//interval or steps==hp['budget']:
            summary,_=evaluate(l,runs,select)
            curves.append(dict(steps=steps,commands=commands,summary=summary,loss=loss))
            score=(summary['synthetic_P1'],summary['E1'],summary['depth'],-summary['cost_per_bundle'])
            if best is None or score>best['score']:
                best=dict(score=score,steps=steps,actors=copy.deepcopy(l.actors.state_dict()))
            print(f'{arm} CL{fold+1} seed {seed}: {steps}/{hp["budget"]} steps, P1 {summary["synthetic_P1"]:.3f}, E1 {summary["E1"]:.2f}',flush=True)
        atomic_save(dict(identity=identity,learner=l.state(),envs=envs,rng=rng.getstate(),steps=steps,
                         commands=commands,updates=updates,curves=curves,best=best),resume)
        progress=out/'progress.json'
        tmp=out/'progress.json.tmp'
        tmp.write_text(json.dumps(dict(steps=steps,budget=hp['budget'],commands=commands,updates=updates)),encoding='utf-8')
        try:tmp.replace(progress)
        except PermissionError:pass  # Optional display file can be briefly open in a Windows monitor.
        if stop_updates is not None and updates>=stop_updates:return None
    if steps!=hp['budget'] or best is None:raise AssertionError('incomplete training')
    l.actors.load_state_dict(best['actors'])
    atomic_save(dict(identity=identity,actors=best['actors'],labels=labels,selected_steps=best['steps']),out/'actor.pt')
    final_jobs=evaluation_jobs(parts['eval'],96000+fold,hp['eval_bundles'])
    summary,rows=evaluate(l,runs,final_jobs)
    return dict(identity=identity,arm=arm,fold=fold,seed=seed,steps=steps,commands=commands,
                selected_steps=best['steps'],curves=curves,summary=summary,rows=rows,
                eval_jobs=final_jobs,actor_sha256=hashlib.sha256((out/'actor.pt').read_bytes()).hexdigest(),
                actor_parameters=sum(p.numel() for p in l.actors.parameters()),
                critic_parameters=sum(p.numel() for p in l.critics.parameters()))
