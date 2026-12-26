"""Four separate PPO learners; MAPPO differs only in critic inputs.

CF is a one-step simulator counterfactual TD advantage, not COMA or plain IPPO.
Every branch uses the identical pre-step state and pre-drawn environmental uniforms.
Critics always regress team-reward GAE returns, never the CF difference.
"""
import copy
import gzip
import json
import random
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

from cage_common import A, CFG, C, OUT, Source, cell_path, encoder, evaluation_bundles, identity, sha, stack, write
from environment import D, GLOBAL, NA, History, Mission


def net(n,out):
    return nn.Sequential(nn.Linear(n,CFG['hidden']),nn.Tanh(),
                         nn.Linear(CFG['hidden'],CFG['hidden']),nn.Tanh(),nn.Linear(CFG['hidden'],out))


class Learners:
    def __init__(self,arm,seed,device):
        self.central = arm.startswith('MAPPO')
        self.cf = arm.endswith('_CF')
        self.device = device
        actors,critics = [],[]
        for i in range(A):
            torch.manual_seed(19000+seed*11+i)
            actors.append(net(D,NA))
            torch.manual_seed(29000+seed*11+i)
            critics.append(net(GLOBAL+D+A if self.central else D,1))
        self.actors,self.critics = nn.ModuleList(actors).to(device),nn.ModuleList(critics).to(device)
        self.oa = [torch.optim.Adam(a.parameters(),lr=CFG['lr'],eps=1e-5) for a in self.actors]
        self.oc = [torch.optim.Adam(c.parameters(),lr=CFG['lr'],eps=1e-5) for c in self.critics]

    def tensor(self,x):
        return torch.as_tensor(np.asarray(x),dtype=torch.float32,device=self.device)

    @torch.no_grad()
    def actions(self,x,greedy=False):
        # x: episodes x agent x local features. No critic input enters an actor.
        acts,logp = [],[]
        for i,actor in enumerate(self.actors):
            dist = torch.distributions.Categorical(logits=actor(self.tensor(x[:,i])))
            a = dist.logits.argmax(-1) if greedy else dist.sample()
            acts.append(a.cpu().numpy());logp.append(dist.log_prob(a).cpu().numpy())
        return np.stack(acts,1),np.stack(logp,1)

    @torch.no_grad()
    def values(self,x):
        return np.stack([c(self.tensor(x[:,i])).squeeze(-1).cpu().numpy()
                         for i,c in enumerate(self.critics)],1)

    def state(self):
        return {'actors':copy.deepcopy(self.actors.state_dict()),'critics':copy.deepcopy(self.critics.state_dict())}

    def load(self,state):
        self.actors.load_state_dict(state['actors']);self.critics.load_state_dict(state['critics'])


def gae(rew,done,v,vnext,gamma,lam):
    """Both termination and bootstrap are per environment; rollout truncation keeps bootstrap."""
    out = np.zeros_like(v)
    carry = np.zeros_like(v[0])
    for t in reversed(range(len(rew))):
        live = 1-done[t,:,None]
        delta = rew[t,:,None]+gamma*live*vnext[t]-v[t]
        carry = delta+gamma*lam*live*carry
        out[t] = carry
    return out,out+v


def cf_credit(reward,baseline_reward,done,baseline_done,next_value,baseline_value,gamma):
    return (np.asarray(reward)[:,None]-np.asarray(baseline_reward)+gamma*(
        (1-np.asarray(done)[:,None])*next_value-(1-np.asarray(baseline_done))*baseline_value))


def collect(learners,envs,source,T):
    buf = {k:[] for k in ('x','c','act','logp','v','vn','r','done','cf')}
    commands = branches = 0
    for _ in range(T):
        x = np.stack([e.local() for e in envs])
        c = np.stack([e.critic_inputs(learners.central) for e in envs])
        act,lp = learners.actions(x)
        v = learners.values(c)
        cf_rewards,cf_done,cf_c = [],[],[]
        if learners.cf:
            for k,e in enumerate(envs):
                rr,dd,cc = [],[],[]
                for i in range(A):
                    shadow = e.clone()
                    alternate = act[k].copy();alternate[i]=0  # ordinary, silent, no preparation
                    r,d,_ = shadow.step(alternate)
                    rr.append(r);dd.append(d)
                    cc.append(shadow.critic_inputs(learners.central)[i])
                    branches+=1
                cf_rewards.append(rr);cf_done.append(dd);cf_c.append(cc)
            cf_values = learners.values(np.asarray(cf_c))
        rewards,dones,nc = [],[],[]
        for k,e in enumerate(envs):
            r,d,info = e.step(act[k])
            commands+=len(info['streams'])
            rewards.append(r);dones.append(d)
            nc.append(e.critic_inputs(learners.central))
        vn = learners.values(np.asarray(nc))
        difference = np.zeros_like(v)
        if learners.cf:
            difference = cf_credit(rewards,cf_rewards,dones,cf_done,vn,cf_values,CFG['gamma'])
        for key,val in [('x',x),('c',c),('act',act),('logp',lp),('v',v),('vn',vn),
                        ('r',rewards),('done',dones),('cf',difference)]:
            buf[key].append(val)
        for k,d in enumerate(dones):
            if d: envs[k].reset(source.next())
    return {k:np.asarray(v) for k,v in buf.items()},commands,branches


def update(learners,b):
    advantage,ret = gae(b['r'],b['done'],b['v'],b['vn'],CFG['gamma'],CFG['gae_lambda'])
    if learners.cf: advantage = b['cf']
    stats = []
    for i in range(A):
        # Each agent owns its optimizer, statistics and rollout samples in all arms.
        x = learners.tensor(b['x'][:,:,i].reshape(-1,D))
        c = learners.tensor(b['c'][:,:,i].reshape(-1,b['c'].shape[-1]))
        a = torch.as_tensor(b['act'][:,:,i].reshape(-1),device=learners.device)
        oldlp = learners.tensor(b['logp'][:,:,i].reshape(-1))
        oldv = learners.tensor(b['v'][:,:,i].reshape(-1))
        target = learners.tensor(ret[:,:,i].reshape(-1))
        ad = learners.tensor(advantage[:,:,i].reshape(-1))
        ad = (ad-ad.mean())/(ad.std(unbiased=False)+1e-8)
        for _ in range(CFG['epochs']):
            for ix in torch.randperm(len(a),device=learners.device).split(CFG['minibatch']):
                dist = torch.distributions.Categorical(logits=learners.actors[i](x[ix]))
                lp = dist.log_prob(a[ix])
                ratio = (lp-oldlp[ix]).exp()
                loss = -torch.minimum(ratio*ad[ix],ratio.clamp(1-CFG['clip'],1+CFG['clip'])*ad[ix]).mean()
                loss -= CFG['entropy']*dist.entropy().mean()
                learners.oa[i].zero_grad(set_to_none=True)
                loss.backward()
                ga = nn.utils.clip_grad_norm_(learners.actors[i].parameters(),CFG['grad_clip'])
                learners.oa[i].step()
                val = learners.critics[i](c[ix]).squeeze(-1)
                clipped = oldv[ix]+(val-oldv[ix]).clamp(-CFG['clip'],CFG['clip'])
                vloss = .5*torch.maximum((val-target[ix]).square(),(clipped-target[ix]).square()).mean()
                learners.oc[i].zero_grad(set_to_none=True)
                vloss.backward()
                gc = nn.utils.clip_grad_norm_(learners.critics[i].parameters(),CFG['grad_clip'])
                learners.oc[i].step()
                row = [float(loss.detach()),float(vloss.detach()),float(ga),float(gc)]
                if not np.isfinite(row).all(): raise FloatingPointError('Nonfinite PPO update')
                stats.append(row)
    return dict(zip(('actor_loss','value_loss','actor_gradient','critic_gradient'),np.mean(stats,axis=0).tolist()))


def aggregate(rows):
    n = len(rows)
    if not n: raise ValueError('No evaluation rows')
    out = {k:float(np.mean([r[k] for r in rows])) for k in
           ('E1','depth','cost','joint_protection','service_availability','messages','prepares','unprepared','handoffs','denials')}
    out['P1'] = sum(r['protected'] for r in rows)/sum(r['eligible'] for r in rows)
    out['episodes'] = n
    out['cost_per_engaged'] = sum(r['cost'] for r in rows)/max(1,sum(r['E1']*3 for r in rows))
    return out


def evaluate(learners,bank,bundles,mute=False):
    rows = []
    e = Mission(bank)
    for bundle in bundles:
        e.reset(bundle)
        while not e.done:
            a,_ = learners.actions(e.local()[None],greedy=True)
            e.step(a[0],mute=mute)
        rows.append(dict(e.summary(),runs=[s.run_id for s in bundle.specs],offsets=list(bundle.offsets)))
    return rows


def torch_save(path,obj):
    path = Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp = path.with_suffix('.tmp')
    torch.save(obj,tmp);tmp.replace(path)
    path.with_suffix(path.suffix+'.sha256').write_text(sha(path),encoding='utf-8')


def checked_load(path):
    path = Path(path)
    if path.with_suffix(path.suffix+'.sha256').read_text(encoding='utf-8').strip()!=sha(path):
        raise RuntimeError('Checkpoint integrity failure: '+str(path))
    return torch.load(path,map_location='cpu',weights_only=False)


def save_rows(path,rows):
    data = json.dumps(rows,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    Path(path).write_bytes(gzip.compress(data,mtime=0))


def cell_identity(arm,fold,seed,rec,device):
    return C.paths.fingerprint({'code':identity(),'arm':arm,'fold':fold,'seed':seed,
        'encoder':rec['checkpoint_sha256'],'stack':stack(device)})


class Interrupted(RuntimeError):
    pass


def train_cell(arm,fold,seed,device,heartbeat=lambda **kw:None,root=OUT,stop_after_update=None):
    model,rec = encoder(fold,seed)
    bank = History(model)
    ident = cell_identity(arm,fold,seed,rec,device)
    dest = cell_path(arm,fold,seed,root);dest.mkdir(parents=True,exist_ok=True)
    if (dest/'result.json').exists():
        verify_cell(arm,fold,seed,device,root=root,rerun=False)
        return 'skip',f'{arm} {fold} s{seed} complete and valid'
    learners = Learners(arm,seed,device)
    np.random.seed(seed);random.seed(seed);torch.manual_seed(39000+seed)
    source = Source(fold,seed,C.cells.config()[0])
    envs = [Mission(bank) for _ in range(CFG['n_envs'])]
    for e in envs: e.reset(source.next())
    selected = evaluation_bundles(fold,seed,CFG['select_bundles'])
    total = CFG['ticks']//(CFG['n_envs']*CFG['rollout'])
    state = dict(update=0,commands=0,branches=0,curve=[],best=None,seconds=0.)
    resume = dest/'resume.pt'
    if resume.exists():
        saved = checked_load(resume)
        if saved['identity']!=ident: raise RuntimeError('Resume identity/stack changed')
        learners.load(saved['networks'])
        for opt,s in zip(learners.oa+learners.oc,saved['optimizers']): opt.load_state_dict(s)
        source,envs,state = saved['source'],saved['envs'],saved['state']
        for e in envs: e.bank=bank
        random.setstate(saved['python_rng']);np.random.set_state(saved['numpy_rng'])
        torch.set_rng_state(saved['torch_rng'])
        if device=='cuda': torch.cuda.set_rng_state_all(saved['cuda_rng'])
    start = time.time()
    def checkpoint_selection(upd):
        summary = aggregate(evaluate(learners,bank,selected))
        state['curve'].append(dict(update=upd,**summary))
        key = (summary['P1'],summary['E1'],summary['depth'],-summary['cost'])
        if state['best'] is None or key>state['best']['key']:
            state['best'] = dict(key=key,update=upd,summary=summary,networks=learners.state())
    if not state['curve']: checkpoint_selection(0)
    for u in range(state['update'],total):
        heartbeat(phase='rollout',update=u,total=total)
        b,nc,nb = collect(learners,envs,source,CFG['rollout'])
        diagnostics = update(learners,b)
        state['commands']+=nc;state['branches']+=nb;state['update']=u+1
        if (u+1)%CFG['eval_every']==0 or u+1==total:
            checkpoint_selection(u+1)
        if (u+1)%8==0 or u+1==total or u+1==stop_after_update:
            state['seconds']+=time.time()-start;start=time.time()
            torch_save(resume,{'identity':ident,'networks':learners.state(),
                'optimizers':[o.state_dict() for o in learners.oa+learners.oc],
                'source':source,'envs':envs,'state':state,'python_rng':random.getstate(),
                'numpy_rng':np.random.get_state(),'torch_rng':torch.get_rng_state(),
                'cuda_rng':torch.cuda.get_rng_state_all() if device=='cuda' else []})
        if u+1==stop_after_update:
            raise Interrupted('Intentional smoke resume checkpoint')
        heartbeat(phase='update complete',update=u+1,total=total,**diagnostics)
    learners.load(state['best']['networks'])
    report = evaluation_bundles(fold,seed,CFG['report_bundles'],reporting=True)
    rows = evaluate(learners,bank,report)
    muted = evaluate(learners,bank,report,mute=True)
    torch_save(dest/'actor.pt',{'identity':ident,'networks':state['best']['networks'],'arm':arm,
                              'fold':fold,'seed':seed,'encoder_sha256':rec['checkpoint_sha256']})
    save_rows(dest/'rows.json.gz',rows);save_rows(dest/'rows_muted.json.gz',muted)
    result = {'identity':ident,'code':identity(),'arm':arm,'fold':fold,'seed':seed,'stack':stack(device),
        'encoder_sha256':rec['checkpoint_sha256'],'checkpoint':rec['checkpoint'],
        'actor_sha256':sha(dest/'actor.pt'),'rows_sha256':sha(dest/'rows.json.gz'),
        'muted_sha256':sha(dest/'rows_muted.json.gz'),'summary':aggregate(rows),'muted':aggregate(muted),
        'curve':state['curve'],'selected_update':state['best']['update'],
        'on_policy_ticks':CFG['ticks'],'processed_commands':state['commands'],
        'counterfactual_steps':state['branches'],'seconds':state['seconds']+time.time()-start,
        'actor_parameters':[sum(p.numel() for p in a.parameters()) for a in learners.actors],
        'critic_parameters':[sum(p.numel() for p in c.parameters()) for c in learners.critics]}
    write(dest/'result.json',result)
    return 'done',f"{arm} {fold} s{seed}: E1 {result['summary']['E1']:.3f} P1 {result['summary']['P1']:.3f}"


def verify_cell(arm,fold,seed,device,root=OUT,rerun=False):
    dest = cell_path(arm,fold,seed,root)
    r = json.loads((dest/'result.json').read_text(encoding='utf-8'))
    model,rec = encoder(fold,seed)
    if r['identity']!=cell_identity(arm,fold,seed,rec,device):
        raise RuntimeError('Cell identity or execution stack mismatch')
    expected_branches=CFG['ticks']*A if arm.endswith('_CF') else 0
    if (r['on_policy_ticks']!=CFG['ticks'] or r['counterfactual_steps']!=expected_branches
            or not 0<r['processed_commands']<=3*CFG['ticks']):
        raise RuntimeError('Training or counterfactual budget mismatch')
    ck = checked_load(dest/'actor.pt')
    if ck['identity']!=r['identity'] or sha(dest/'actor.pt')!=r['actor_sha256']:
        raise RuntimeError('Actor checkpoint mismatch')
    for filename,key,summary in [('rows.json.gz','rows_sha256','summary'),('rows_muted.json.gz','muted_sha256','muted')]:
        if sha(dest/filename)!=r[key]: raise RuntimeError('Evaluation row hash mismatch')
        rows = json.loads(gzip.decompress((dest/filename).read_bytes()))
        if len(rows)!=CFG['report_bundles'] or aggregate(rows)!=r[summary]:
            raise RuntimeError('Evaluation count or summary differs')
        if rerun:
            learners = Learners(arm,seed,device);learners.load(ck['networks'])
            fresh = evaluate(learners,History(model),evaluation_bundles(fold,seed,CFG['report_bundles'],True),
                             mute=summary=='muted')
            if fresh!=rows: raise RuntimeError('Full evaluation replay differs; no tolerance accepted')
    return r
