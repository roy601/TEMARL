# -*- coding: utf-8 -*-
"""SCRATCH PILOT (validation only). Nothing here edits the repository. Same loop as eemarl/marl/trainer.py with switches:
L       goal penalty added to the TRAINING reward only
ent     (start, end) entropy coefficient, linear over the first 60% of the updates
warm    teacher = exact planner on the TRAINING runs (dp.solve); DAgger imitation, then critic warm-up, then PPO
"""
import sys, os, json, time, copy, random
REPO="c:/Users/User/thesis_project_pev_V2/thesis_project_pev/thesis_project/EEMARL v.1"
os.chdir(REPO); sys.path.insert(0,REPO); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
torch.set_num_threads(int(os.environ.get("LAB_THREADS","2")))
from collections import deque
import dp
from eemarl import cells, arms, paths
from eemarl.marl import trainer as TRN, evaluate as EV
from eemarl.envs.env import E, EEMARLEnv
from eemarl.fusion.gmu import build_actor
from eemarl.fusion import reliability as REL
M=TRN.M; R=cells.R; P=cells.P; data=cells.data
LAB=os.path.dirname(os.path.abspath(__file__))
def encoder(fold,seed,arch="allpos"):
    root=os.path.join(LAB,"enc"); cell=os.path.join(root,"variants",arch,fold["fold"],f"s{seed}")
    d=data.fold_data(fold)
    if not os.path.exists(os.path.join(cell,"encoder.pt")):
        os.makedirs(cell,exist_ok=True)
        R.variants.train_variant(arch,data.W,seed,d["train"],d["val"],R.ENCODER_BUDGET[arch],device=torch.device("cpu"),
                                 checkpoint_dir=cell,patience_checks=16,progress=False)
    from pathlib import Path
    model,_=R.load_encoder(arch,fold,seed,Path(root),"cpu")
    model.eval(); [p.requires_grad_(False) for p in model.parameters()]
    REL.calibrate(model,d["val"],"cpu")
    return model
class Vec(TRN.VecEnv):
    L=0.0
    def step(self,actions):
        n=len(self.envs); rew,done,fin=np.zeros(n,np.float32),np.zeros(n,np.float32),[]
        for i,e in enumerate(self.envs):
            r,d,_=e.step(actions[i])
            if d and e.objective: r-=self.L
            rew[i]=r
            if d:
                done[i]=1.0; fin.append(e.episode_stats()); self._reset(i)
            else: self._obs(i)
        return rew,done,fin
def run(arm_name,fold_id,seed,variant,env_steps=1_000_000,final_repeats=200):
    t0=time.time(); arm=arms.get(arm_name); cfg,rules=cells.config(); fold=cells.fold_by_id(fold_id)
    hp=dict(TRN.HP); hp.update(variant.get("hp",{}))
    L=variant.get("L",0.0); ent=variant.get("ent",(hp["entropy_coef"],)*2); warm=variant.get("warm")
    enc=encoder(fold,seed,arm.encoder) if arm.encoder else None; t_enc=time.time()-t0
    torch.manual_seed(seed); np.random.seed(seed); random.seed(seed)
    train_runs=P.runs(fold,"train"); va,_=cells.eval_specs(fold,"val",seed,20,cfg)
    bank=M.HistoryBank(enc,data.W,"cpu",h_zero=(enc is None))
    pool=E.ReplayPool(train_runs,seed=900_000+seed,meta=E.scenario_metadata(cfg.goals))
    actor=build_actor(arm.fusion)
    if hasattr(actor,"configure_reliability"): actor.configure_reliability(enc)
    rf=REL.RecentError.from_actor(actor) if getattr(actor,"needs_recent",False) else None
    critic=M.Critic(M.critic_dim(arm.centralised))
    oa=torch.optim.Adam(actor.parameters(),lr=hp["lr"],eps=1e-5); oc=torch.optim.Adam(critic.parameters(),lr=hp["lr"],eps=1e-5)
    vn=M.ValueNorm(); T,NE,A=hp["rollout_len"],hp["n_envs"],E.N_AGENTS
    vec=Vec(NE,cfg,rules,TRN.EpisodeSource(pool,bank,borrow_share=0.2 if enc is not None else 0.0,seed=700_000+seed),64,rf); vec.L=L
    n_upd=env_steps//(T*NE); warm_upd=0
    def act(greedy=False):
        Lt=torch.as_tensor(vec.local.reshape(NE*A,E.LOCAL_DIM)); Ht=torch.as_tensor(np.repeat(vec.hcur,A,0)); Rt=torch.as_tensor(np.repeat(vec.rcur,A,0))
        with torch.no_grad(): lg=actor(Lt,Ht,recent=Rt)
        return torch.distributions.Categorical(logits=lg)
    curve=[]; best=None
    def check(u):
        nonlocal best
        rows,_=EV.evaluate(actor,va,bank.tables(va),cfg,64,rules,"cpu"); s=EV.summarise(rows)
        curve.append({"u":u,"E1":s["E1"],"P1":s["P1"],"reward":s["reward"]})
        k=(s["E1"],s["P1"])
        if best is None or k>best[0]: best=(k,copy.deepcopy(actor.state_dict()),u)
    used=0
    if warm:
        kw=dict(w_e=1,w_d=1,w_x=5,w_c=1,w_ch=1,g=0.99,L=L); pol={}
        for r in train_runs:
            sp=R.specs([r],1,1,cfg)[0]; pol[r["id"]]=dp.solve(sp,return_policy=True,**kw)[1]
        def teach():
            a=np.zeros((NE,A),np.int64)
            for i,e in enumerate(vec.envs):
                p=E.ZONE_AGENT[e.pending] if e.pending>=0 else -1
                d,q,ag=pol[e.spec.run_id][(e.t,int(e.burned),p)]
                if ag is not None: a[i,ag]=d
                if q is not None: a[i,q]=2
            return a
        buf=deque(maxlen=8); K=warm.get("iters",24); rng=np.random.default_rng(seed)
        for it in range(K):
            bl,bh,br,by=[],[],[],[]
            mix=max(0.0,1-it/(K*0.5))
            for t in range(T):
                y=teach(); bl.append(vec.local.copy()); bh.append(vec.hcur.copy()); br.append(vec.rcur.copy()); by.append(y)
                a=act().sample().numpy().reshape(NE,A); m=rng.random(NE)<mix; a[m]=y[m]; vec.step(a)
            buf.append((np.stack(bl).reshape(-1,E.LOCAL_DIM),np.repeat(np.stack(bh).reshape(-1,M.H_DIM),A,0),np.repeat(np.stack(br).reshape(-1),A,0),np.stack(by).reshape(-1)))
            used+=T*NE
            X=[torch.as_tensor(np.concatenate([b[j] for b in buf])) for j in range(4)]
            w=torch.ones(6); 
            for _ in range(warm.get("steps",40)):
                ix=torch.randint(0,len(X[3]),(4096,))
                lg=actor(X[0][ix],X[1][ix],recent=X[2][ix]); loss=F.cross_entropy(lg,X[3][ix])
                oa.zero_grad(); loss.backward(); oa.step()
        warm_upd=K; check(0)
        oa=torch.optim.Adam(actor.parameters(),lr=warm.get("lr",hp["lr"]),eps=1e-5)
        vec=Vec(NE,cfg,rules,TRN.EpisodeSource(pool,bank,borrow_share=0.2 if enc is not None else 0.0,seed=710_000+seed),64,rf); vec.L=L
    freeze=warm.get("critic_updates",10) if warm else 0
    total=n_upd-warm_upd
    ev=sorted({int(round(total*k/10)) for k in range(1,11)}); tr=deque(maxlen=400); trp=deque(maxlen=400); ents=[]; evs=[]
    from dataclasses import replace as _rep
    base_costs=vec.envs[0].costs.copy()
    for upd in range(1,total+1):
        frac=min(1.0,upd/(0.6*total)); ec=ent[0]+(ent[1]-ent[0])*frac
        if variant.get("curr"):
            c=min(1.0,(upd-1)/(0.5*total))
            for e in vec.envs: e.costs=base_costs*c; e.rules=_rep(rules,dead_end_exposure=rules.dead_end_exposure*c)
        bl=np.zeros((T,NE,A,E.LOCAL_DIM),np.float32); bh=np.zeros((T,NE,M.H_DIM),np.float32); brc=np.ones((T,NE),np.float32)
        bc=np.zeros((T,NE*A,M.critic_dim(arm.centralised)),np.float32); ba=np.zeros((T,NE,A),np.int64); blp=np.zeros((T,NE,A),np.float32)
        bv=np.zeros((T,NE,A),np.float32); br=np.zeros((T,NE),np.float32); bd=np.zeros((T,NE),np.float32)
        with torch.no_grad():
            for t in range(T):
                bl[t],bh[t],brc[t]=vec.local,vec.hcur,vec.rcur
                bc[t]=M.critic_input(arm.centralised,vec.local,vec.hcur,vec.glob); di=act(); a=di.sample()
                blp[t]=di.log_prob(a).numpy().reshape(NE,A); bv[t]=critic(torch.as_tensor(bc[t])).numpy().reshape(NE,A); ba[t]=a.numpy().reshape(NE,A)
                br[t],bd[t],fin=vec.step(ba[t])
                for s in fin:
                    tr.append(s["dwell"])
                    if s["p1"]>0: trp.append(s["protected"])
            vl=critic(torch.as_tensor(M.critic_input(arm.centralised,vec.local,vec.hcur,vec.glob))).numpy().reshape(NE,A)
        vals=np.asarray(vn.denormalize(bv),np.float32) if vn.debias>0 else bv; vlast=np.asarray(vn.denormalize(vl),np.float32) if vn.debias>0 else vl
        adv,ret=M.compute_gae(br,bd,vals,vlast,hp["gamma"],hp["gae_lambda"]); N=T*NE*A
        evs.append(1-np.var(ret-vals)/max(np.var(ret),1e-9))
        Lb=torch.as_tensor(bl.reshape(N,-1)); Hb=torch.as_tensor(np.repeat(bh.reshape(T*NE,-1),A,0)); RC=torch.as_tensor(np.repeat(brc.reshape(-1),A,0))
        Cb=torch.as_tensor(bc.reshape(N,-1)); Ab=torch.as_tensor(ba.reshape(N)); LP=torch.as_tensor(blp.reshape(N)); Rb=torch.as_tensor(ret.reshape(N))
        TRN.update_value_scale(critic,oc,vn,Rb)
        Vo=torch.as_tensor(np.asarray(vn.normalize(vals.reshape(N)),np.float32)); Rn=torch.as_tensor(np.asarray(vn.normalize(Rb.numpy()),np.float32))
        ad=torch.as_tensor(adv.reshape(N)); ad=(ad-ad.mean())/(ad.std()+1e-8); es=0.0
        for _ in range(hp["ppo_epochs"]):
            for ix in TRN.minibatches(torch.randperm(N),hp["n_minibatch"]):
                if upd>freeze:
                    di=torch.distributions.Categorical(logits=actor(Lb[ix],Hb[ix],recent=RC[ix])); en=di.entropy()
                    lo=M.clipped_policy_loss(di.log_prob(Ab[ix]),LP[ix],ad[ix],en,hp["clip"],ec); es=float(en.mean())
                    oa.zero_grad(set_to_none=True); lo.backward(); nn.utils.clip_grad_norm_(actor.parameters(),hp["max_grad_norm"]); oa.step()
                v=critic(Cb[ix]); vc=Vo[ix]+torch.clamp(v-Vo[ix],-hp["clip"],hp["clip"])
                lv=torch.max(F.huber_loss(v,Rn[ix],delta=10.,reduction="none"),F.huber_loss(vc,Rn[ix],delta=10.,reduction="none")).mean()
                oc.zero_grad(set_to_none=True); lv.backward(); nn.utils.clip_grad_norm_(critic.parameters(),hp["max_grad_norm"]); oc.step()
        ents.append(es)
        if upd in ev: check(upd)
    actor.load_state_dict(best[1])
    def final(split_runs,tag,n):
        sp=R.specs(split_runs,55_000_000+seed,n,cfg); rows,tc=EV.evaluate(actor,sp,bank.tables(sp),cfg,64,rules,"cpu",labels=[{"run":s.run_id,"repeat":0} for s in sp],header={},trace=True)
        s=EV.summarise(rows); s["lures"]=float(np.mean([r["lure_engagements"] for r in rows])); s["chains"]=float(np.mean([r["lure_chains"] for r in rows])); s["dead_ends"]=float(np.mean([r["dead_ends"] for r in rows])); s["denied"]=float(np.mean([r["denied_requests"] for r in rows]))
        s["actions"]=(np.bincount(tc["act"].astype(int).reshape(-1),minlength=6)/tc["act"].size).round(4).tolist(); return s
    out={"arm":arm_name,"fold":fold_id,"seed":seed,"variant":variant["name"],"steps":env_steps,"best_u":best[2],"curve":curve,"train_E1":float(np.mean(tr)),"train_P1":float(np.mean(trp)) if trp else None,
         "entropy_first_mid_last":[ents[0],ents[len(ents)//2],ents[-1]],"explained_var_last":float(np.mean(evs[-20:])),
         "val":final(P.runs(fold,"val"),"val",final_repeats),"train_greedy":final(train_runs,"train",max(20,400//len(train_runs))),"enc_seconds":t_enc,"seconds":time.time()-t0}
    return out
VARIANTS={
 "base":{"name":"base"},
 "pen10":{"name":"pen10","L":10.0},
 "pen20":{"name":"pen20","L":20.0},
 "ent":{"name":"ent","ent":(0.05,0.005)},
 "curr":{"name":"curr","curr":True},
 "curr_ent":{"name":"curr_ent","curr":True,"ent":(0.05,0.005)},
 "bc":{"name":"bc","warm":{"iters":24,"steps":40,"critic_updates":10**9}},
 "ent10":{"name":"ent10","ent":(0.10,0.005)},
 "warm":{"name":"warm","warm":{"iters":24,"steps":40,"critic_updates":10}},
 "warmL20":{"name":"warmL20","L":20.0,"warm":{"iters":24,"steps":40,"critic_updates":10}},
 "warmL50":{"name":"warmL50","L":50.0,"warm":{"iters":24,"steps":40,"critic_updates":10}},
 "warmL10":{"name":"warmL10","L":10.0,"warm":{"iters":24,"steps":40,"critic_updates":10}},
}
def job(j):
    arm,fold,seed,var,steps=j; fp=os.path.join(LAB,"out",f"{var}__{arm}__{fold}__s{seed}__{steps}.json")
    if os.path.exists(fp): return fp
    try: r=run(arm,fold,seed,VARIANTS[var],steps)
    except Exception as ex:
        import traceback; return "FAILED "+str(j)+"\n"+traceback.format_exc()
    os.makedirs(os.path.dirname(fp),exist_ok=True); json.dump(r,open(fp+".tmp","w")); os.replace(fp+".tmp",fp); return fp
if __name__=="__main__":
    import multiprocessing as mp
    jobs=json.load(open(sys.argv[1])); w=int(sys.argv[2])
    if w<=1:
        for j in jobs: print(job(j),flush=True)
    else:
        with mp.get_context("spawn").Pool(w,maxtasksperchild=4) as po:
            for x in po.imap_unordered(job,jobs): print(time.strftime("%H:%M:%S"),os.path.basename(x) if not x.startswith("FAILED") else x,flush=True)
