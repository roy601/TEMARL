"""v0.3 warm-start PPO. Reuses v0.2 simulation, frozen encoders, rollout and evaluation."""
from bc import (A,H,E,CFG,HP,paths,M,T,OUT,Source,encoder,bundles as evaluation_bundles,
                identity,sha,stack,write,assert_same,Bank,Network,LOCAL,D,Learners,
                evaluate,aggregate,torch_save,checked_load,save_rows,pair,choose,SPEC,logits)
from role_common import dest as cell_path,cells
import time,random,json,gzip,copy
import numpy as np
import torch
from torch import nn


from learning import cf_credit


def collect(learners,envs,source,T):
    buf = {k:[] for k in ('x','c','act','exe','transfers','logp','v','vn','r','done','cf','immediate','bootstrap')}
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
        immediate=np.zeros_like(v);bootstrap=np.zeros_like(v)
        if learners.cf:
            difference = cf_credit(rewards,cf_rewards,dones,cf_done,vn,cf_values,CFG['gamma'])
            immediate=np.asarray(rewards)[:,None]-np.asarray(cf_rewards)
            bootstrap=CFG['gamma']*((1-np.asarray(dones)[:,None])*vn-(1-np.asarray(cf_done))*cf_values)
            if not np.allclose(difference,immediate+bootstrap,rtol=0,atol=1e-7):raise RuntimeError('CF decomposition')
        for key,val in [('x',x),('c',c),('act',act),('logp',lp),('v',v),('vn',vn),
                        ('r',rewards),('done',dones),('cf',difference),('immediate',immediate),('bootstrap',bootstrap),('exe',exe),('transfers',transfers)]:
            buf[key].append(val)
        for k,d in enumerate(dones):
            if d: envs[k].reset(source.next())
    return {k:np.asarray(v) for k,v in buf.items()},commands,branches


def coefficient(u,total):
    return SPEC['anchor']*max(0.,1.-u/(total*SPEC['release_fraction']))


def branches_by_action(b):
    out={}
    for a in range(6):
        idx=b['act']==a
        out[str(a)]={'count':int(idx.sum())}
        for name in ('immediate','bootstrap'):
            values=b[name][idx]
            out[str(a)][name]=dict(mean=float(values.mean()),mean_abs=float(abs(values).mean())) if len(values) else None
    return out


def start_actor(learners,fold,seed,rec,root):
    ck=checked_load(pair(fold,seed,root)/'actor.pt')
    if (ck['code'],ck['fold'],ck['seed'],ck['encoder'])!=(identity(),fold,seed,rec['checkpoint_sha256']):
        raise RuntimeError('Wrong BC actor')
    learners.actors.load_state_dict(ck['actor'])
    return copy.deepcopy(learners.actors[0]).eval().requires_grad_(False)


def update(learners,b,anchor,u,total):
    kl_weight=coefficient(u,total)
    train_actor=u>=SPEC['warmup']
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
    with torch.no_grad():
        ref=torch.distributions.Categorical(logits=logits(anchor,x)).logits
    actor.train();critic.train();stats=[]
    for _ in range(HP['ppo_epochs']):
        for ix in T.minibatches(torch.randperm(len(act),device=learners.device),HP['n_minibatch']):
            dist=torch.distributions.Categorical(logits=actor(x[ix,:LOCAL],x[ix,LOCAL:LOCAL+H],recent=x[ix,-1]))
            loss=M.clipped_policy_loss(dist.log_prob(act[ix]),logp[ix],ad[ix],dist.entropy(),HP['clip'],HP['entropy_coef'])
            kl=(ref[ix].exp()*(ref[ix]-dist.logits)).sum(-1).mean()
            loss=loss+kl_weight*kl
            ga=0.
            if train_actor:
                learners.oa[0].zero_grad(set_to_none=True);loss.backward()
                ga=nn.utils.clip_grad_norm_(actor.parameters(),HP['max_grad_norm']);learners.oa[0].step()
            value=critic(c[ix]);vc=old[ix]+(value-old[ix]).clamp(-HP['clip'],HP['clip'])
            lv=torch.maximum(torch.nn.functional.huber_loss(value,target[ix],delta=HP['huber_delta'],reduction='none'),
                torch.nn.functional.huber_loss(vc,target[ix],delta=HP['huber_delta'],reduction='none')).mean()
            learners.oc[0].zero_grad(set_to_none=True);lv.backward()
            gc=nn.utils.clip_grad_norm_(critic.parameters(),HP['max_grad_norm']);learners.oc[0].step()
            lp=dist.log_prob(act[ix]);ratio=(lp-logp[ix]).exp()
            row=[float(loss.detach()),float(lv.detach()),float(ga),float(gc),float(dist.entropy().mean().detach()),
                 float((logp[ix]-lp).mean().detach()),float(((ratio-1).abs()>HP['clip']).float().mean().detach()),float(kl.detach())]
            if not np.isfinite(row).all():raise FloatingPointError('Invalid PPO update')
            stats.append(row)
    result=dict(zip(('actor_loss','value_loss','actor_gradient','critic_gradient','entropy','approx_kl','clip_fraction','kl_start'),
                    np.mean(stats,axis=0).tolist()))
    var=float(np.var(ret));result['explained_variance']=float(1-np.var(ret-b['v'])/var) if var>1e-12 else None
    result.update(kl_weight=kl_weight,actor_trained=train_actor)
    if learners.cf:result['cf_by_response']=branches_by_action(b)
    return result

def cell_identity(arm,fold,seed,rec,device,root):
    return paths.fingerprint({'code':identity(),'clone':sha(pair(fold,seed,root)/'actor.pt'),'arm':arm,'fold':fold,'seed':seed,
        'encoder':rec['checkpoint_sha256'],'stack':stack(device)})


class Interrupted(RuntimeError):
    pass


def train_cell(arm,fold,seed,device,heartbeat=lambda **kw:None,root=OUT,stop_after_update=None):
    model,rec = encoder(fold,seed)
    bank = Bank(model)
    ident = cell_identity(arm,fold,seed,rec,device,root)
    dest = cell_path(arm,fold,seed,root);dest.mkdir(parents=True,exist_ok=True)
    if (dest/'result.json').exists():
        verify_cell(arm,fold,seed,device,root=root,rerun=False)
        return 'skip',f'{arm} {fold} s{seed} complete and valid'
    learners = Learners(arm,seed,device,model)
    anchor=start_actor(learners,fold,seed,rec,root)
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
        if choose(state['curve'])['update']==upd:
            state['best'] = dict(update=upd,summary=summary,networks=learners.state())
    if not state['curve']: checkpoint_selection(0)
    for u in range(state['update'],total):
        heartbeat(phase='rollout',update=u,total=total)
        b,nc,nb = collect(learners,envs,source,CFG['rollout'])
        diagnostics = update(learners,b,anchor,u,total)
        if u<SPEC['warmup'] and any(not torch.equal(v,anchor.state_dict()[k]) for k,v in learners.actors[0].state_dict().items()):
            raise RuntimeError('Frozen BC actor changed during critic warm-up')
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
    result = {'bc_sha256':sha(pair(fold,seed,root)/'actor.pt'),'controls':controls,'identity':ident,'code':identity(),'arm':arm,'fold':fold,'seed':seed,'stack':stack(device),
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
    if r['identity']!=cell_identity(arm,fold,seed,rec,device,root):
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
    total=CFG['ticks']//(CFG['n_envs']*CFG['rollout'])
    if (r['selected_update']!=choose(r['curve'])['update'] or r['curve'][-1]['update']!=total
            or len(r['diagnostics'])!=total or r['bc_sha256']!=sha(pair(fold,seed,root)/'actor.pt')):
        raise RuntimeError('BC selection, provenance or training length mismatch')
    for u,d in enumerate(r['diagnostics']):
        if d['actor_trained']!=(u>=SPEC['warmup']) or d['kl_weight']!=coefficient(u,total):
            raise RuntimeError('Warm-up/KL schedule mismatch')
        if arm.endswith('_CF') and sum(v['count'] for v in d['cf_by_response'].values())!=A*CFG['n_envs']*CFG['rollout']:
            raise RuntimeError('CF accounting mismatch')
    for label in ('initial','final'):
        ck=checked_load(dest/f'actor_{label}.pt')
        control=r['controls'][label];p=dest/f'rows_{label}.json.gz'
        if ck['identity']!=r['identity'] or sha(dest/f'actor_{label}.pt')!=control['actor_sha256'] or sha(p)!=control['rows_sha256']:
            raise RuntimeError('Control checkpoint/row integrity failure')
        saved=json.loads(gzip.decompress(p.read_bytes()))
        if label=='initial':
            bc=checked_load(pair(fold,seed,root)/'actor.pt')['actor']
            if any(not torch.equal(v,bc[k]) for k,v in ck['networks']['actors'].items()):
                raise RuntimeError('Arm did not start from matched BC weights')
        if aggregate(saved)!=control['summary']:raise RuntimeError('Control summary mismatch')
        if rerun:
            learners=Learners(arm,seed,device,model);learners.load(ck['networks'])
            assert_same(evaluate(learners,Bank(model),evaluation_bundles(fold,seed,CFG['report_repeats'],True)),
                        saved,f'{arm}/{fold}/s{seed}/{label}')
    if r['selected_update']<=SPEC['warmup'] and r['summary']!=r['controls']['initial']['summary']:
        raise RuntimeError('Actor changed before its first update')
    if len(r['curve'])<2 or sorted({c['update'] for c in r['curve']})!=[c['update'] for c in r['curve']]:
        raise RuntimeError('Invalid selection curve')
    if len(r['curve'])!=HP['n_evals']+1 or r['curve'][0]['update']!=0:
        raise RuntimeError('Evaluation schedule changed')
    if root==OUT:
        student=json.loads((root/'GATE.json').read_text())['pairs'][f'{fold}/s{seed}']['student']
        assert_same({k:v for k,v in r['curve'][0].items() if k!='update'},student,'clone start')
    if rerun:
        for filename,index in [('actor.pt',r['selected_update']),('actor_initial.pt',0),('actor_final.pt',total)]:
            net=Learners(arm,seed,device,model);net.load(checked_load(dest/filename)['networks'])
            actual=aggregate(evaluate(net,Bank(model),evaluation_bundles(fold,seed,CFG['select_repeats'])))
            assert_same(dict(update=index,**actual),next(q for q in r['curve'] if q['update']==index),filename)
    return r
