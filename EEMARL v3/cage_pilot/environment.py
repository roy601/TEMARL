"""CAGE-inspired wrapper: private logs, delayed messages, preparation and mission services.

Not CybORG, a CAGE reproduction or real attack interaction. Recordings are replayed
and protection, engagement, workload overlap and service effects are simulated.
"""
import copy
import numpy as np
import torch
from cage_common import A, NT, H, CFG, C, S

OPS, MSGS = 7, 4  # responses 0..5; operation 6 = prepare high-interaction decoy
NA = OPS*MSGS
D = NT+H+38
NP = len(C.E.POSITIONS)
STREAM_DIM = 8+3*NP+2*NT
GLOBAL = A*D+3*STREAM_DIM+3
CRITICAL = ((0,1),(1,2),(1,3))


class History:
    """Frozen encoder on OWN past logs only. Shared cache contains no learned state."""
    def __init__(self, model):
        self.model, self.cache = model, {}

    @torch.no_grad()
    def encode(self, commands):
        key = tuple(tuple(x) for x in commands[-C.cells.data.W:])
        if not key:
            return np.zeros(H,np.float32)
        if key not in self.cache:
            W = C.cells.data.W
            x,m = np.zeros((1,W,NT),np.float32),np.zeros((1,W),np.float32)
            for j,lab in enumerate(key,W-len(key)):
                x[0,j,list(lab)],m[0,j] = 1,1
            h = self.model.history(torch.from_numpy(x),torch.from_numpy(m)).detach().cpu().numpy()[0]
            if h.shape != (H,) or not np.isfinite(h).all():
                raise ValueError('Invalid encoder history')
            if len(self.cache)>100000:
                self.cache.clear()
            self.cache[key] = h.astype(np.float32).copy()
        return self.cache[key]


class Mission:
    def __init__(self, bank, cfg=None):
        self.bank = bank
        self.cfg = C.cells.config()[0] if cfg is None else cfg
        self.env = S.ConcurrentEnv(self.cfg,S.ConcurrentRules(k=CFG['k'],
            dead_end_exposure=CFG['dead_end_exposure'],partner_capacity=1,
            name='CAGE-inspired prepared linked decoys K1'))

    def __getstate__(self):
        return dict(self.__dict__,bank=None)

    def clone(self):
        bank = self.bank
        other = copy.deepcopy(self)
        other.bank = bank
        return other

    def reset(self,bundle):
        self.env.reset(bundle.specs,bundle.offsets)
        self.ready = np.zeros(A,np.int64)
        self.inbox = np.zeros((A,A,MSGS),np.float32)
        self.own_messages = np.zeros(A,np.int64)
        self.last_op = np.zeros(A,np.int64)
        self.denied = np.zeros(A,np.float32)
        self.logs = [{} for _ in range(A)]
        self.labels = np.zeros((A,NT),np.float32)
        self.engaged = np.zeros(A,np.float32)
        self.count = np.zeros(A,np.float32)
        self.extra_cost = self.outages = self.message_count = self.prepares = self.unprepared = 0
        self.ticks = 0
        self.rows = []
        return self.local()

    @property
    def done(self):
        return self.env.done

    def local(self):
        phase = (self.env.T//CFG['phase_ticks'])%3
        rows = []
        for i in range(A):
            histories = [self.bank.encode(log) for log in self.logs[i].values() if log]
            h = np.mean(histories,axis=0) if histories else np.zeros(H,np.float32)
            rows.append(np.concatenate([np.eye(A,dtype=np.float32)[i],
                [self.ready[i]/CFG['ready_ticks']],np.eye(OPS)[self.last_op[i]],
                [self.engaged[i],self.count[i]/3,self.denied[i]],np.eye(3)[phase],
                self.labels[i],h,self.inbox[i].reshape(-1),np.eye(MSGS)[self.own_messages[i]]]))
        out = np.asarray(rows,np.float32)
        if out.shape != (A,D):
            raise ValueError('Local observation layout changed')
        return out

    def global_state(self, local=None):
        """Training only: current physical state plus all local observations.

        No random draws, unexecuted commands, future positions or playbook goals.
        Target zone is scenario metadata, visible only to central critics.
        """
        out = [self.local().ravel() if local is None else local.ravel()]
        for s in self.env.streams:
            z,p,t = (np.zeros(NP,np.float32) for _ in range(3))
            if s.zone>=0: z[s.zone]=1
            if s.pending>=0: p[s.pending]=1
            if s.spec.target>=0: t[s.spec.target]=1
            depth,last = np.zeros(NT,np.float32),np.zeros(NT,np.float32)
            depth[list(s.depth_set)]=1
            if s.last_labels is not None: last[list(s.last_labels)]=1
            out.append(np.concatenate([[s.t/s.spec.horizon,float(s.burned),s.progress/max(1,self.cfg.goal_steps),
                float(s.objective),float(s.done),max(0,s.offset-self.env.T)/8,
                float(s.offset<=self.env.T and not s.done),float(s.chain_open)],z,p,t,depth,last]))
        out.append([self.env.T/128,self.env.st['cost']/100,self.env.st['denied_requests']/100])
        state = np.concatenate(out).astype(np.float32)
        if state.shape != (GLOBAL,):
            raise ValueError('Central observation layout changed')
        return state

    def critic_inputs(self,central):
        local = self.local()
        if not central: return local
        state = self.global_state(local)
        return np.stack([np.concatenate([state,local[i],np.eye(A)[i]]) for i in range(A)]).astype(np.float32)

    def step(self,actions,mute=False):
        a = np.asarray(actions)
        if a.shape != (A,) or not np.issubdtype(a.dtype,np.integer) or (a<0).any() or (a>=NA).any():
            raise ValueError('Four valid sampled joint-action indices required')
        op,msg = a//MSGS,a%MSGS
        msg = np.zeros_like(msg) if mute else msg
        responses = np.where(op==6,0,op).copy()
        unavailable = np.isin(responses,list(S.HIGH)) & (self.ready==0)
        responses[unavailable]=0
        before = {s.key:s.objective for s in self.env.streams}
        phase = (self.env.T//CFG['phase_ticks'])%3
        reward,done,info = self.env.step(responses.tolist())
        new_losses = sum(s.spec.p1 and s.objective and not before[s.key] for s in self.env.streams)
        extra = CFG['prepare_cost']*int((op==6).sum()) + CFG['message_cost']*int((msg!=0).sum())
        # A preparation temporarily consumes more host capacity than an active decoy.
        availability = np.ones(A)
        availability[np.isin(info['executed'],list(S.HIGH))] = .75
        availability[op==6] = .5
        outage = 1-float(np.prod(availability[list(CRITICAL[phase])]))
        shaped = reward-extra-CFG['service_penalty']*outage-CFG['goal_loss_penalty']*new_losses
        self.ready = np.maximum(self.ready-1,0)
        self.ready[op==6] = CFG['ready_ticks']
        self.last_op,self.own_messages = op.copy(),msg.copy()
        self.denied = (unavailable | (responses!=np.asarray(info['executed']))).astype(np.float32)
        self.labels[:],self.engaged[:],self.count[:] = 0,0,0
        for r in info['streams']:
            i=r['ag']
            if i is None: continue
            self.logs[i].setdefault(r['s'],[]).append(tuple(r['labels']))
            self.labels[i,list(r['labels'])]=1
            self.engaged[i]+=float(r['engaged'])/3
            self.count[i]+=1
        self.inbox[:]=0
        for sender,receiver in S.LINKS:
            self.inbox[receiver,sender,msg[sender]]=1
        self.extra_cost+=extra
        self.outages+=outage
        self.message_count+=int((msg!=0).sum())
        self.prepares+=int((op==6).sum())
        self.unprepared+=int(unavailable.sum())
        self.ticks+=1
        self.rows.append({'tick':self.env.T,'proposed':a.tolist(),'executed':info['executed'],
                          'outage':outage,'goal_losses':int(new_losses),'extra_cost':extra})
        return float(shaped),done,info

    def summary(self):
        streams = self.env.stream_stats()
        eligible = [s for s in streams if s['p1']]
        return {'E1':sum(s['dwell'] for s in streams)/len(streams),
                'P1':sum(s['protected'] for s in eligible)/len(eligible),
                'depth':sum(s['depth'] for s in streams)/len(streams),
                'joint_protection':float(all(s['protected'] for s in eligible)),
                'eligible':len(eligible),'protected':int(sum(s['protected'] for s in eligible)),
                'cost':float(self.env.st['cost']+self.extra_cost),
                'service_availability':1-self.outages/max(1,self.ticks),
                'messages':self.message_count,'prepares':self.prepares,'unprepared':self.unprepared,
                'handoffs':sum(s['handoffs_reserved'] for s in streams),
                'denials':self.env.st['denied_requests'],'ticks':self.ticks,
                'streams':streams}
