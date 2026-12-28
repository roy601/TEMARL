"""Role-separated, routed honeynet; CAM-LDS commands actually execute at decoy endpoints.

Collection is reachable ONLY through a successful cross-agent handoff from a trap.
No metric is incremented for an alert, request, preparation or handoff itself.
"""
import copy
from dataclasses import dataclass
import numpy as np
import torch
import topology as TOPO
from role_common import A,H,NT,CFG,E,M,RECENT_K,RECENT_M,set_f1_np,cells,action_costs,validated_actions

TRAP=frozenset((0,1,2))
COLLECT=frozenset((1,3))
TRAP_EDGES=frozenset(((0,1),(2,1),(1,2),(3,1)))
COLLECT_EDGES=frozenset(((0,1),(1,3),(2,1),(2,3)))
NP=E.N_POS
LOCAL=E.LOCAL_DIM
D=LOCAL+H+1
GDIM=A*LOCAL+A*H+2*(2*NP+NT+20)+A*2+1


class Bank:
    def __init__(self,model): self.model,self.cache=model,{}
    @torch.no_grad()
    def h(self,seq):
        key=tuple(tuple(c) for c in seq[-cells.data.W:])
        if not key:return np.zeros(H,np.float32)
        if key not in self.cache:
            W=cells.data.W;x=np.zeros((1,W,NT),np.float32);m=np.zeros((1,W),np.float32)
            for j,lab in enumerate(key,W-len(key)):x[0,j,list(lab)],m[0,j]=1,1
            v=self.model.history(torch.from_numpy(x),torch.from_numpy(m)).cpu().numpy()[0]
            if v.shape!=(H,) or not np.isfinite(v).all():raise RuntimeError('Invalid frozen history')
            if len(self.cache)>100000:self.cache.clear()
            self.cache[key]=v.astype(np.float32).copy()
        return self.cache[key]
    def features(self,logs):
        if not logs:return np.zeros(H,np.float32),1.
        hs=[];recent=[]
        prior=float(self.model.reliability_prior)
        for seq in logs.values():
            if not seq:continue
            hs.append(self.h(seq));qualities=[]
            for j in range(max(1,len(seq)-RECENT_M),len(seq)):
                before=self.h(seq[:j])
                z=before@self.model.head.weight.detach().cpu().numpy().T+self.model.head.bias.detach().cpu().numpy()
                qualities.append(set_f1_np(np.exp(-np.logaddexp(0.,-z)),seq[j]))
            recent.append((sum(qualities)+RECENT_K*prior)/(len(qualities)+RECENT_K))
        if not hs:return np.zeros(H,np.float32),prior
        return np.mean(hs,axis=0).astype(np.float32),float(np.mean(recent))


@dataclass
class Session:
    spec:object
    offset:int
    t:int=0
    stage:int=0  # 0 production, 1 temporary trap, 2 collection decoy
    owner:int=-1
    trap_left:int=0
    burned:bool=False
    objective:bool=False
    progress:int=0
    engaged:int=0
    done:bool=False
    def __post_init__(self):self.depth=set();self.path=[]


class Network:
    def __init__(self,bank,cfg=None,handoffs=True,messages=True,legacy_offers=False):
        if [E.POSITIONS[z] for z in E.AGENT_ZONE]!=['DMZ','LAN','User','Admin']:
            raise RuntimeError('Zone order differs from declared topology')
        self.bank=bank;self.cfg=cells.config()[0] if cfg is None else cfg
        self.handoffs,self.messages=handoffs,messages
        self.legacy_offers=legacy_offers  # audit-only reproduction of v0.1; never the training default
        self.scorer=__import__('eemarl.envs.env',fromlist=['EEMARLEnv']).EEMARLEnv(self.cfg)
        self.rules=cells.config()[1];self.costs=action_costs(self.rules)
    def __getstate__(self):return dict(self.__dict__,bank=None)
    def clone(self):
        # Historical trace rows/specifications are immutable during step(). Copy live
        # state only: CF must not repeatedly deep-copy every earlier command/trace.
        e=copy.copy(self);e.bank=self.bank;e.ss=[]
        for s in self.ss:
            other=copy.copy(s);other.depth=set(s.depth);other.path=list(s.path);e.ss.append(other)
        e.last=self.last.copy();e.labels=self.labels.copy();e.eng=self.eng.copy();e.seen=self.seen.copy()
        e.requests=copy.deepcopy(self.requests);e.logs=[{k:list(v) for k,v in log.items()} for log in self.logs]
        e.events=list(self.events);e.trace=list(self.trace);e.previous_node=dict(self.previous_node)
        return e
    def reset(self,bundle):
        specs,offsets=bundle
        if len(specs)!=2 or len(offsets)!=2 or len({s.run_id for s in specs})!=2 or min(offsets)!=0:
            raise ValueError('Two distinct streams and nonnegative offsets required')
        if any(o<0 for o in offsets):raise ValueError('Negative offset')
        self.ss=[Session(s,int(o)) for s,o in zip(specs,offsets)]
        self.tick=0;self.last=np.zeros(A,np.int64);self.requests={}
        self.logs=[{} for _ in range(A)];self.labels=np.zeros((A,NT),np.float32)
        self.eng=np.zeros(A,np.float32);self.seen=np.zeros(A,np.float32)
        self.cost=self.reward=0.;self.commands=self.handoffs_done=self.collection_commands=self.denials=0
        self.ticks=0;self.events=[];self.trace=[]
        self.previous_node={s.run_id:'gw_'+E.POSITIONS[s.entry] if s.entry>=0 else 'gw_Internet' for s in specs}
        return self.local()
    @property
    def done(self):return all(s.done for s in self.ss)
    def active(self):return [s for s in self.ss if not s.done and s.offset<=self.tick]
    def local(self):
        L=np.zeros((A,LOCAL),np.float32);hs=[];recent=[]
        for i in range(A):
            L[i,E.O_AGENT+i]=1;L[i,E.O_SIGHTED]=self.seen[i]
            L[i,E.O_TECH:E.O_TECH+NT]=self.labels[i]
            L[i,E.O_MYDECOY+int(self.last[i])]=1;L[i,E.O_MYENGAGED]=self.eng[i]
            # Endpoint-visible request type. No real current/future technique or goal is sent.
            incoming=[r for r in self.requests.values() if r['dest']==i and r['until']>=self.tick]
            if self.messages and incoming:L[i,E.O_WIRED]=1. if any(r['role']==2 for r in incoming) else .5
            L[i,E.O_MYCOMP]=float(any(s.stage==1 and s.trap_left>0 and s.owner==i and not s.done for s in self.ss))
            L[i,E.O_LOAD]=float(any(s.stage==2 and s.owner==i and not s.done for s in self.ss))
            L[i,E.O_STEP]=self.tick/128
            h,rc=self.bank.features(self.logs[i]);hs.append(h);recent.append(rc)
        return np.concatenate([L,np.asarray(hs),np.asarray(recent)[:,None]],axis=1).astype(np.float32)
    def global_state(self,x):
        g=[x[:,:LOCAL].ravel(),x[:,LOCAL:LOCAL+H].ravel()]
        for s in self.ss:
            zone=np.zeros(NP);target=np.zeros(NP);dep=np.zeros(NT)
            if s.stage and s.owner>=0:zone[E.AGENT_ZONE[s.owner]]=1
            elif s.t and int(s.spec.positions[s.t-1])>=0:zone[int(s.spec.positions[s.t-1])]=1
            if s.spec.target>=0:target[s.spec.target]=1
            dep[list(s.depth)]=1
            g.append(np.r_[zone,target,dep,s.t/s.spec.horizon,s.stage/2,s.trap_left/CFG['trap_ticks'],
                s.burned,s.objective,s.progress/max(1,self.cfg.goal_steps),s.done,
                max(0,s.offset-self.tick)/8,s.engaged/max(1,s.spec.horizon),s.owner/3])
            source=np.zeros(A);dest=np.zeros(A);request=self.requests.get(s.spec.run_id)
            if request:
                source[request['source']]=1;dest[request['dest']]=1
            g.append(np.r_[source,dest,request['role']/2 if request else 0,
                max(0,request['until']-self.tick)/CFG['request_ttl'] if request else 0])
        endpoints=np.zeros((A,2))
        for r in self.requests.values():endpoints[r['source'],0]+=1;endpoints[r['dest'],1]+=1
        g.extend([endpoints.ravel(),[self.tick/128]])
        result=np.concatenate(g).astype(np.float32)
        if result.shape!=(GDIM,):raise RuntimeError('Global layout mismatch')
        return result
    def critic_inputs(self,central):
        x=self.local();L=x[:,:LOCAL];h=x[:,LOCAL:LOCAL+H]
        if not central:return np.concatenate([L,h],axis=1)
        g=self.global_state(x)
        return np.stack([np.r_[g,h[i],np.eye(A)[i]] for i in range(A)]).astype(np.float32)
    def _native_agent(self,s):return E.ZONE_AGENT.get(int(s.spec.positions[s.t]))
    def _request(self,s,source,role):
        edges=COLLECT_EDGES if role==2 else TRAP_EDGES
        candidates=sorted(dest for sender,dest in edges if sender==source)
        if candidates:
            import hashlib
            idx=int(hashlib.sha256(s.spec.run_id.encode()).hexdigest()[:8],16)%len(candidates)
            self.requests[s.spec.run_id]={'source':source,'dest':candidates[idx],'role':role,
                                         'until':self.tick+CFG['request_ttl']}

    def step(self,actions):
        if self.done:raise RuntimeError('Finished episode')
        proposed=validated_actions(actions);a=proposed.copy()
        wants=[i for i in [(self.tick+j)%A for j in range(A)] if a[i] in (2,5)]
        for i in wants[CFG['k']:]:a[i]=0
        self.denials+=len(wants[CFG['k']:])
        # Receiver deployment lasts one tick; an unchanged high response is ready now.
        ready=(a==self.last)&np.isin(a,(2,5))
        cost=float(self.costs[a].sum());reward=-cost
        active=self.active();by={s.spec.run_id:s for s in active};transfers=[]
        for s in active:
            if (s.stage==2 and not (a[s.owner]==5 and ready[s.owner])) or (s.stage==1 and s.trap_left<=0):
                s.stage=0;s.owner=-1
        occupied={s.owner for s in active if s.stage>0}
        pending=sorted(list(self.requests.items()))
        shift=self.tick%len(pending) if pending else 0
        for key,r in pending[shift:]+pending[:shift]:
            s=by.get(key)
            if s is None or r['until']<self.tick or s.burned:
                self.requests.pop(key,None);continue
            source=r['source'];dest=r['dest'];need=2 if r['role']==1 else 5
            present=s.owner if s.stage else self._native_agent(s)
            valid=present==source and (r['role']==1 or s.stage==1)
            if self.handoffs and valid and a[source] in (3,4) and a[dest]==need and ready[dest] and dest not in occupied:
                s.stage=r['role'];s.owner=dest;s.trap_left=CFG['trap_ticks']
                s.path.append((source,dest,self.tick));transfers.append(key)
                occupied.add(dest);self.handoffs_done+=1;self.requests.pop(key,None)
        self.labels[:]=0;self.eng[:]=0;self.seen[:]=0;events=[]
        for s in active:
            if s.stage==2 and not (a[s.owner]==5 and ready[s.owner]):s.stage=0;s.owner=-1
            if s.stage==1 and s.trap_left<=0:s.stage=0;s.owner=-1
            t=s.t;lab=s.spec.commands[t];u=s.spec.u[:,t]
            ag=s.owner if s.stage else self._native_agent(s)
            virtual=bool(s.stage);stage_before=s.stage
            d=int(a[ag]) if ag is not None else 0
            if s.stage==2:
                # A collection server emulates the best available original response service.
                score=max(self.scorer.response_score(lab,j) for j in range(1,6))
                self.collection_commands+=1
            else:
                actual=1 if d in (2,5) and not ready[ag] else d
                score=self.scorer.response_score(lab,actual) if ag is not None else 0.
            rho=self.cfg.efficacy*score
            engaged=bool(ag is not None and not s.burned and u[E.U_ENGAGE]<rho)
            exposed=bool(engaged and u[E.U_BURN]<self.cfg.beta*(1-rho))
            new=engaged and bool(set(lab)-s.depth)
            if engaged:s.engaged+=1;s.depth.update(lab)
            lost=False
            if not engaged and not virtual and int(s.spec.positions[t])==s.spec.target and s.spec.goal_cmd[t]:
                s.progress+=1
                if s.progress>=self.cfg.goal_steps:s.objective=True;s.done=True;lost=bool(s.spec.p1)
            if exposed:s.burned=True;s.stage=0;s.owner=-1
            if engaged and not exposed and not s.done and t+1<s.spec.horizon and ag is not None:
                if stage_before==0 and d==2 and ready[ag] and ag in TRAP and ag not in occupied:
                    s.stage=1;s.owner=ag;s.trap_left=CFG['trap_ticks'];occupied.add(ag)
                    # A confirmed trap can request a receiver immediately. Notification
                    # is control-plane work, not another successful payload engagement.
                    if not self.legacy_offers:self._request(s,ag,2)
                if d in (1,3,4) and s.stage!=2:
                    if self.legacy_offers:self._request(s,ag,2 if s.stage==1 else 1)
                    elif s.stage==0:self._request(s,ag,1)
            # An accepted trap handoff is an observed capture too, even when its
            # current payload does not engage. Advertise only after this step.
            if not self.legacy_offers and s.stage==1 and s.spec.run_id in transfers and not s.burned and not s.done and t+1<s.spec.horizon:
                self._request(s,s.owner,2)
            # While an observed trap is live, a lure ATTEMPT can refresh its offer;
            # the next payload's compatibility/draw must not suppress communication.
            if (not self.legacy_offers and s.stage==1 and s.trap_left>0 and not s.burned and not s.done and
                    t+1<s.spec.horizon and ag==s.owner and d in (3,4)):
                self._request(s,ag,2)
            if stage_before==1 and s.stage==1:s.trap_left-=1
            r=float(engaged)
            if self.cfg.reward=='proposal':
                r+=self.cfg.depth_bonus*float(new)-self.cfg.exposure_penalty*float(exposed)
            r+=self.rules.chain_bonus*float(engaged and s.spec.run_id in transfers)
            r-=CFG['goal_loss_penalty']*float(lost);reward+=r
            if ag is not None:
                self.logs[ag].setdefault(s.spec.run_id,[]).append(tuple(lab))
                self.labels[ag,list(lab)]=1;self.eng[ag]+=float(engaged)/2;self.seen[ag]=1
            s.t+=1;s.done=s.done or s.t>=s.spec.horizon
            native=TOPO.host(s.spec.run_id,int(s.spec.positions[t]))
            node=TOPO.decoy(ag,stage_before) if virtual else (TOPO.decoy(ag,0 if d==1 else 1) if engaged else native)
            route=list(TOPO.route(self.previous_node[s.spec.run_id],node))
            self.previous_node[s.spec.run_id]=node
            events.append({'run':s.spec.run_id,'index':t,'agent':ag,'stage':stage_before,
                'virtual':virtual,'engaged':engaged,'exposed':exposed,'lost':lost,'transferred':s.spec.run_id in transfers,
                'native_node':native,'executed_node':node,'physical_route':route})
        # Withdraw offers for closed/expired virtual sessions before the next
        # observation. Never inspect next command/next recorded zone to do this.
        for s in self.ss:
            offer=self.requests.get(s.spec.run_id)
            if not self.legacy_offers and offer and (s.done or (offer['role']==2 and
                    (s.stage!=1 or s.owner!=offer['source'] or s.trap_left<=0))):
                self.requests.pop(s.spec.run_id,None)
        self.last=a;self.tick+=1;self.ticks+=1;self.commands+=len(events)
        self.cost+=cost;self.reward+=reward;self.events.extend(events)
        self.trace.append({'tick':self.tick-1,'proposed':proposed.tolist(),'executed':a.tolist(),
            'ready':ready.tolist(),'transfers':list(transfers),'streams':events,'reward':float(reward),'cost':cost,
            'pending_after':[dict(run=k,**v) for k,v in sorted(self.requests.items())],
            'state_after':[{'stage':s.stage,'owner':s.owner,'trap_left':s.trap_left,'burned':s.burned,
                'objective':s.objective,'done':s.done,'index':s.t} for s in self.ss]})
        return float(reward),self.done,{'streams':events,'executed':a.tolist(),'transfers':len(transfers)}
    def summary(self):
        import hashlib,json
        if not self.done:raise RuntimeError('Cannot score unfinished streams as protected')
        el=[s for s in self.ss if s.spec.p1]
        trace=hashlib.sha256(json.dumps(self.trace,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        return dict(trace_sha256=trace,trace_steps=self.trace,E1=sum(s.engaged for s in self.ss)/2,depth=sum(len(s.depth) for s in self.ss)/2,
            P1=sum(not s.objective for s in el)/len(el) if el else None,eligible=len(el),protected=sum(not s.objective for s in el),
            joint_protection=float(all(not s.objective for s in el)) if el else None,cost=self.cost,
            cost_per_engaged=self.cost/max(1,sum(s.engaged for s in self.ss)),
            handoffs=self.handoffs_done,collection_commands=self.collection_commands,denials=self.denials,
            commands=self.commands,ticks=self.ticks,exposure=sum(s.burned for s in self.ss)/2,
            streams=[{'run':s.spec.run_id,'engaged':s.engaged,'depth':len(s.depth),'protected':not s.objective,
                'eligible':bool(s.spec.p1),'burned':s.burned,'handoff_path':[list(p) for p in s.path]} for s in self.ss])
