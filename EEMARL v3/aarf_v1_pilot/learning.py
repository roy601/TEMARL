"""Original v1 shared gated actor, shared critic, ValueNorm and PPO update.
Only the environment/input adapter and CF actor advantage are new. No v1 file is edited.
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

from role_common import A,H,E,CFG,HP,cells,paths,M,T,OUT,Source,dest as cell_path,encoder,bundles as evaluation_bundles,code_id as identity,sha,stack,write,build_actor,assert_same
from world import D,GDIM,LOCAL,Bank,Network



class Learners:
    """Original v1 shared GatedActor/Critic and one optimizer each."""
    def __init__(self,arm,seed,device,model):
        self.central='MAPPO' in arm;self.cf=arm.endswith('_CF');self.device=device
        torch.manual_seed(seed)
        actor=build_actor('gmu').to(device)
        actor.configure_reliability(model)
        critic=M.Critic(GDIM+H+A if self.central else LOCAL+H).to(device)
        self.actors=nn.ModuleList([actor]);self.critics=nn.ModuleList([critic])
        self.oa=[torch.optim.Adam(actor.parameters(),lr=HP['lr'],eps=1e-5)]
        self.oc=[torch.optim.Adam(critic.parameters(),lr=HP['lr'],eps=1e-5)]
        self.vnorm=M.ValueNorm()
    def tensor(self,x):return torch.as_tensor(np.asarray(x),dtype=torch.float32,device=self.device)
    @torch.no_grad()
    def actions(self,x,greedy=False):
        self.actors.eval()
        NE=len(x);q=self.tensor(x.reshape(-1,D))
        logits=self.actors[0](q[:,:LOCAL],q[:,LOCAL:LOCAL+H],recent=q[:,-1])
        dist=torch.distributions.Categorical(logits=logits)
        a=logits.argmax(-1) if greedy else dist.sample()
        return a.cpu().numpy().reshape(NE,A),dist.log_prob(a).cpu().numpy().reshape(NE,A)
    @torch.no_grad()
    def values(self,x):
        self.critics.eval()
        NE=len(x);v=self.critics[0](self.tensor(x.reshape(-1,x.shape[-1]))).cpu().numpy().reshape(NE,A)
        return np.asarray(self.vnorm.denormalize(v),np.float32) if self.vnorm.debias>0 else v
    def state(self):
        return dict(actors=copy.deepcopy(self.actors.state_dict()),critics=copy.deepcopy(self.critics.state_dict()),
                    vnorm=copy.deepcopy(self.vnorm))
    def load(self,s):
        self.actors.load_state_dict(s['actors']);self.critics.load_state_dict(s['critics']);self.vnorm=copy.deepcopy(s['vnorm'])

def cf_credit(reward,baseline_reward,done,baseline_done,next_value,baseline_value,gamma):
    return (np.asarray(reward)[:,None]-np.asarray(baseline_reward)+gamma*(
        (1-np.asarray(done)[:,None])*next_value-(1-np.asarray(baseline_done))*baseline_value))


def collect(learners,envs,source,T):
    buf = {k:[] for k in ('x','c','act','exe','transfers','logp','v','vn','r','done','cf')}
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
        rewards,dones,nc,exe,transfers = [],[],[],[],[]
        for k,e in enumerate(envs):
            r,d,info = e.step(act[k])
            commands+=len(info['streams'])
            rewards.append(r);dones.append(d)
            exe.append(info['executed']);transfers.append(info['transfers'])
            nc.append(e.critic_inputs(learners.central))
        vn = learners.values(np.asarray(nc))
        difference = np.zeros_like(v)
        if learners.cf:
            difference = cf_credit(rewards,cf_rewards,dones,cf_done,vn,cf_values,CFG['gamma'])
        for key,val in [('x',x),('c',c),('act',act),('logp',lp),('v',v),('vn',vn),
                        ('r',rewards),('done',dones),('cf',difference),('exe',exe),('transfers',transfers)]:
            buf[key].append(val)
        for k,d in enumerate(dones):
            if d: envs[k].reset(source.next())
    return {k:np.asarray(v) for k,v in buf.items()},commands,branches


def update(learners,b):
    # Original v1 GAE, shared-batch normalization, PopArt-like scale preservation,
    # clipped policy loss, normalized clipped Huber value loss and hyperparameters.
    adv,ret=M.compute_gae(b['r'],b['done'],b['v'],b['vn'][-1],HP['gamma'],HP['gae_lambda'])
    if learners.cf:adv=b['cf']
    x=learners.tensor(b['x'].reshape(-1,D));c=learners.tensor(b['c'].reshape(-1,b['c'].shape[-1]))
    act=torch.as_tensor(b['act'].reshape(-1),device=learners.device)
    logp=learners.tensor(b['logp'].reshape(-1));target=learners.tensor(ret.reshape(-1))
    actor,critic=learners.actors[0],learners.critics[0]
    T.update_value_scale(critic,learners.oc[0],learners.vnorm,target)
    old=learners.tensor(learners.vnorm.normalize(b['v'].reshape(-1)))
    target=learners.tensor(learners.vnorm.normalize(ret.reshape(-1)))
    ad=learners.tensor(adv.reshape(-1));ad=(ad-ad.mean())/(ad.std()+1e-8)
    actor.train();critic.train();stats=[]
    for _ in range(HP['ppo_epochs']):
        for ix in T.minibatches(torch.randperm(len(act),device=learners.device),HP['n_minibatch']):
            dist=torch.distributions.Categorical(logits=actor(x[ix,:LOCAL],x[ix,LOCAL:LOCAL+H],recent=x[ix,-1]))
            loss=M.clipped_policy_loss(dist.log_prob(act[ix]),logp[ix],ad[ix],dist.entropy(),HP['clip'],HP['entropy_coef'])
            learners.oa[0].zero_grad(set_to_none=True);loss.backward()
            ga=nn.utils.clip_grad_norm_(actor.parameters(),HP['max_grad_norm']);learners.oa[0].step()
            value=critic(c[ix]);vc=old[ix]+(value-old[ix]).clamp(-HP['clip'],HP['clip'])
            lv=torch.maximum(torch.nn.functional.huber_loss(value,target[ix],delta=HP['huber_delta'],reduction='none'),
                torch.nn.functional.huber_loss(vc,target[ix],delta=HP['huber_delta'],reduction='none')).mean()
            learners.oc[0].zero_grad(set_to_none=True);lv.backward()
            gc=nn.utils.clip_grad_norm_(critic.parameters(),HP['max_grad_norm']);learners.oc[0].step()
            lp=dist.log_prob(act[ix]);ratio=(lp-logp[ix]).exp()
            row=[float(loss.detach()),float(lv.detach()),float(ga),float(gc),float(dist.entropy().mean().detach()),
                 float((logp[ix]-lp).mean().detach()),float(((ratio-1).abs()>HP['clip']).float().mean().detach())]
            if not np.isfinite(row).all():raise FloatingPointError('Invalid PPO update')
            stats.append(row)
    result=dict(zip(('actor_loss','value_loss','actor_gradient','critic_gradient','entropy','approx_kl','clip_fraction'),
                    np.mean(stats,axis=0).tolist()))
    var=float(np.var(ret));result['explained_variance']=float(1-np.var(ret-b['v'])/var) if var>1e-12 else None
    return result

def aggregate(rows):
    if not rows:raise ValueError('No evaluation rows')
    out={k:float(np.mean([r[k] for r in rows])) for k in ('E1','depth','cost','handoffs','collection_commands','denials','exposure')}
    el=sum(r['eligible'] for r in rows)
    out['P1']=sum(r['protected'] for r in rows)/el if el else None
    jp=[r['joint_protection'] for r in rows if r['joint_protection'] is not None]
    out['joint_protection']=float(np.mean(jp)) if jp else None
    out['episodes']=len(rows);out['eligible']=el
    out['cost_per_engaged']=sum(r['cost'] for r in rows)/max(1,sum(r['E1']*2 for r in rows))
    return out

def evaluate(learners,bank,bundles,mute=False,handoffs=True):
    rows = []
    e = Network(bank,messages=not mute,handoffs=handoffs)
    for bundle in bundles:
        e.reset(bundle)
        while not e.done:
            a,_ = learners.actions(e.local()[None],greedy=True)
            e.step(a[0])
        rows.append(dict(e.summary(),runs=[s.run_id for s in bundle[0]],offsets=list(bundle[1])))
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
    return paths.fingerprint({'code':identity(),'arm':arm,'fold':fold,'seed':seed,
        'encoder':rec['checkpoint_sha256'],'stack':stack(device)})


class Interrupted(RuntimeError):
    pass


def train_cell(arm,fold,seed,device,heartbeat=lambda **kw:None,root=OUT,stop_after_update=None):
    model,rec = encoder(fold,seed)
    bank = Bank(model)
    ident = cell_identity(arm,fold,seed,rec,device)
    dest = cell_path(arm,fold,seed,root);dest.mkdir(parents=True,exist_ok=True)
    if (dest/'result.json').exists():
        verify_cell(arm,fold,seed,device,root=root,rerun=False)
        return 'skip',f'{arm} {fold} s{seed} complete and valid'
    learners = Learners(arm,seed,device,model)
    np.random.seed(seed);random.seed(seed);torch.manual_seed(39000+seed)
    source = Source(fold,seed,cells.config()[0])
    envs = [Network(bank) for _ in range(CFG['n_envs'])]
    for e in envs: e.reset(source.next())
    selected = evaluation_bundles(fold,seed,CFG['select_repeats'])
    total = CFG['ticks']//(CFG['n_envs']*CFG['rollout'])
    state = dict(update=0,commands=0,branches=0,curve=[],diagnostics=[],best=None,initial=learners.state(),seconds=0.)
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
        key = (summary['E1'],summary['P1'],-upd)
        if upd>0 and (state['best'] is None or key>state['best']['key']):
            state['best'] = dict(key=key,update=upd,summary=summary,networks=learners.state())
    if not state['curve']: checkpoint_selection(0)
    for u in range(state['update'],total):
        heartbeat(phase='rollout',update=u,total=total)
        b,nc,nb = collect(learners,envs,source,CFG['rollout'])
        diagnostics = update(learners,b)
        state['diagnostics'].append(dict(update=u+1,**diagnostics,
            proposed_counts=np.bincount(b['act'].ravel(),minlength=6).tolist(),
            executed_counts=np.bincount(b['exe'].ravel(),minlength=6).tolist(),
            request_visible=float(np.mean(b['x'][...,E.O_WIRED]>0)),
            trap_visible=float(np.mean(b['x'][...,E.O_MYCOMP]>0)),
            collector_active=float(np.mean(b['x'][...,E.O_LOAD]>0)),
            handoffs=int(b['transfers'].sum())))
        state['commands']+=nc;state['branches']+=nb;state['update']=u+1
        if u+1 in {int(round(total*k/HP['n_evals'])) for k in range(1,HP['n_evals']+1)}:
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
    final_networks=learners.state()
    learners.load(state['best']['networks'])
    report = evaluation_bundles(fold,seed,CFG['report_repeats'],reporting=True)
    rows = evaluate(learners,bank,report)
    muted = evaluate(learners,bank,report,mute=True)
    broken = evaluate(learners,bank,report,handoffs=False)
    torch_save(dest/'actor.pt',{'identity':ident,'networks':state['best']['networks'],'arm':arm,
                              'fold':fold,'seed':seed,'encoder_sha256':rec['checkpoint_sha256']})
    save_rows(dest/'rows.json.gz',rows);save_rows(dest/'rows_muted.json.gz',muted)
    save_rows(dest/'rows_no_handoffs.json.gz',broken)
    controls={}
    for label,networks in [('initial',state['initial']),('final',final_networks)]:
        learners.load(networks)
        control_rows=evaluate(learners,bank,report)
        save_rows(dest/f'rows_{label}.json.gz',control_rows)
        torch_save(dest/f'actor_{label}.pt',{'identity':ident,'networks':networks,'arm':arm})
        controls[label]={'summary':aggregate(control_rows),'rows_sha256':sha(dest/f'rows_{label}.json.gz'),
                         'actor_sha256':sha(dest/f'actor_{label}.pt')}
    result = {'controls':controls,'identity':ident,'code':identity(),'arm':arm,'fold':fold,'seed':seed,'stack':stack(device),
        'encoder_sha256':rec['checkpoint_sha256'],'checkpoint':rec['checkpoint'],
        'actor_sha256':sha(dest/'actor.pt'),'rows_sha256':sha(dest/'rows.json.gz'),
        'muted_sha256':sha(dest/'rows_muted.json.gz'),'summary':aggregate(rows),'muted':aggregate(muted),
        'no_handoffs':aggregate(broken),'no_handoffs_sha256':sha(dest/'rows_no_handoffs.json.gz'),
        'curve':state['curve'],'diagnostics':state['diagnostics'],'selected_update':state['best']['update'],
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
            or not 0<r['processed_commands']<=2*CFG['ticks']):
        raise RuntimeError('Training or counterfactual budget mismatch')
    ck = checked_load(dest/'actor.pt')
    if ck['identity']!=r['identity'] or sha(dest/'actor.pt')!=r['actor_sha256']:
        raise RuntimeError('Actor checkpoint mismatch')
    for filename,key,summary in [('rows.json.gz','rows_sha256','summary'),('rows_muted.json.gz','muted_sha256','muted'),
            ('rows_no_handoffs.json.gz','no_handoffs_sha256','no_handoffs')]:
        if sha(dest/filename)!=r[key]: raise RuntimeError('Evaluation row hash mismatch')
        rows = json.loads(gzip.decompress((dest/filename).read_bytes()))
        if len(rows)!=len(evaluation_bundles(fold,seed,CFG['report_repeats'],True)) or aggregate(rows)!=r[summary]:
            raise RuntimeError('Evaluation count or summary differs')
        if rerun:
            learners = Learners(arm,seed,device,model);learners.load(ck['networks'])
            fresh = evaluate(learners,Bank(model),evaluation_bundles(fold,seed,CFG['report_repeats'],True),
                             mute=summary=='muted',handoffs=summary!='no_handoffs')
            assert_same(fresh,rows,f'{arm}/{fold}/s{seed}/{summary}')
    if not 0<r['selected_update']<=CFG['ticks']//(CFG['n_envs']*CFG['rollout']):
        raise RuntimeError('Initialization is not an eligible trained checkpoint')
    for label in ('initial','final'):
        ck=checked_load(dest/f'actor_{label}.pt')
        control=r['controls'][label];p=dest/f'rows_{label}.json.gz'
        if ck['identity']!=r['identity'] or sha(dest/f'actor_{label}.pt')!=control['actor_sha256'] or sha(p)!=control['rows_sha256']:
            raise RuntimeError('Control checkpoint/row integrity failure')
        saved=json.loads(gzip.decompress(p.read_bytes()))
        if aggregate(saved)!=control['summary']:raise RuntimeError('Control summary mismatch')
        if rerun:
            learners=Learners(arm,seed,device,model);learners.load(ck['networks'])
            assert_same(evaluate(learners,Bank(model),evaluation_bundles(fold,seed,CFG['report_repeats'],True)),
                        saved,f'{arm}/{fold}/s{seed}/{label}')
    return r
