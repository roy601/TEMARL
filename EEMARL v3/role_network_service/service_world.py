"""Role network ACK experiment, forked from role_network_full/rn_world.py v1.1. Collection persistence, quality-dependent detection, physical handoff transport.
See README.md for state, capacity, timing and exposure assumptions. Legacy rules retain v0.2 replay.
"""
import copy
import hashlib
from dataclasses import dataclass, asdict, replace
import numpy as np
import torch
import rn_topology as TOPO
from rn_common import A, H, NT, CFG, E, RECENT_K, RECENT_M, set_f1_np, cells, action_costs, validated_actions

TRAP = frozenset((0, 1, 2))          # DMZ, LAN, User can hold a temporary trap (ready high_environment)
COLLECT = frozenset((1, 3))          # LAN, Admin can host collection (ready high_persona)
TRAP_EDGES = frozenset(((0, 1), (2, 1), (1, 2), (3, 1)))
COLLECT_EDGES = frozenset(((0, 1), (1, 3), (2, 1), (2, 3)))
NEED = {1: 2, 2: 5}                  # role 1 -> trap (high_environment), role 2 -> collection (high_persona)
NP = E.N_POS
LOCAL = E.LOCAL_DIM
D = LOCAL + H + 1
GDIM_V02 = A * LOCAL + A * H + 2 * (2 * NP + NT + 20) + A * 2 + 1   # aarf v0.2 layout, unchanged prefix
FOLLOW_DIM = 2 * (A + 4)  # per stream: bait, destination, role, route progress and queue age
GDIM = GDIM_V02 + FOLLOW_DIM


@dataclass(frozen=True)
class WorldRules:
    bait: str = 'engaged'            # 'engaged' (F1) | 'free' (v0.2: the lure action alone moves the attacker)
    collection: str = 'own'          # 'own' (F2) | 'full_image' (v0.2: best of classes 1-5 per command)
    failed_exposure: bool = True     # F3
    failed_scale: float = 1.0        # F3 probability = beta * beta_scale * failed_scale
    dead_end_exposure: float = 0.4   # v1 PRIMARY.dead_end_exposure
    detect: float = 1.0              # P(a non-engaged production command is seen); decoy commands always are
    beta_scale: float = 1.0          # attacker's decoy detection (CAGE 4 "improved decoy detection")
    service_aware: bool = False
    acknowledgement: bool = True
    service_reservation: bool = True
    ack_ttl: int = 6
    collection_persistent: bool = True  # admitted sessions survive service changes
    quality_exposure: bool = True       # use rho also after stochastic engagement failure
    topology_active: bool = True
    edges_per_tick: int = 2             # synthetic command-tick latency, not wall-clock time
    link_capacity: int = 1              # per directed edge per tick, shared by transfers
    blocked_edges: tuple = ()
    prep: int = 1                    # ticks a high response must already run before it serves (CAGE 4 durations)

    def __post_init__(self):
        object.__setattr__(self, 'blocked_edges', tuple(tuple(e) for e in self.blocked_edges))
        if any(len(e) != 2 or any(n not in TOPO.NODES for n in e) for e in self.blocked_edges):
            raise ValueError('Unknown blocked endpoint')
        if any(int(v) != v or v < 1 for v in (self.edges_per_tick, self.link_capacity, self.ack_ttl)):
            raise ValueError('Positive integer network limits required')
        if self.bait not in ('engaged', 'free') or self.collection not in ('own', 'full_image'):
            raise ValueError('unknown world rule')
        if not (0 <= self.dead_end_exposure <= 1 and 0 < self.detect <= 1 and self.beta_scale > 0
                and self.failed_scale >= 0 and int(self.prep) == self.prep and self.prep >= 1):
            raise ValueError('invalid world parameter')

    @classmethod
    def legacy(cls):
        return cls(**CFG['legacy_world'])

    @classmethod
    def default(cls):
        return cls(**CFG['world'])

    def to_dict(self):
        out = asdict(self)
        out['blocked_edges'] = [list(e) for e in self.blocked_edges]
        return out


def stress_rules(name):
    if name == 'default':
        return WorldRules.default()
    if name == 'legacy':
        return WorldRules.legacy()
    return replace(WorldRules.default(), **CFG['stress'][name])


class Bank:
    def __init__(self, model): self.model, self.cache = model, {}

    @torch.no_grad()
    def h(self, seq):
        key = tuple(tuple(c) for c in seq[-cells.data.W:])
        if not key:
            return np.zeros(H, np.float32)
        if key not in self.cache:
            W = cells.data.W; x = np.zeros((1, W, NT), np.float32); m = np.zeros((1, W), np.float32)
            for j, lab in enumerate(key, W - len(key)):
                x[0, j, list(lab)], m[0, j] = 1, 1
            v = self.model.history(torch.from_numpy(x), torch.from_numpy(m)).cpu().numpy()[0]
            if v.shape != (H,) or not np.isfinite(v).all():
                raise RuntimeError('Invalid frozen history')
            if len(self.cache) > 100000:
                self.cache.clear()
            self.cache[key] = v.astype(np.float32).copy()
        return self.cache[key]

    def features(self, logs):
        if not logs:
            return np.zeros(H, np.float32), 1.
        hs = []; recent = []
        prior = float(self.model.reliability_prior)
        for seq in logs.values():
            if not seq:
                continue
            hs.append(self.h(seq)); qualities = []
            for j in range(max(1, len(seq) - RECENT_M), len(seq)):
                before = self.h(seq[:j])
                z = before @ self.model.head.weight.detach().cpu().numpy().T + self.model.head.bias.detach().cpu().numpy()
                qualities.append(set_f1_np(np.exp(-np.logaddexp(0., -z)), seq[j]))
            recent.append((sum(qualities) + RECENT_K * prior) / (len(qualities) + RECENT_K))
        if not hs:
            return np.zeros(H, np.float32), prior
        return np.mean(hs, axis=0).astype(np.float32), float(np.mean(recent))


@dataclass
class Session:
    spec: object
    offset: int
    t: int = 0
    stage: int = 0  # 0 production, 1 temporary trap, 2 collection decoy
    owner: int = -1
    trap_left: int = 0
    burned: bool = False
    objective: bool = False
    progress: int = 0
    engaged: int = 0
    done: bool = False
    collection_service: int = 5
    follow: object = None   # F1: bait taken on the last command -> dict(source, dest, role); replaced, never mutated

    def __post_init__(self): self.depth = set(); self.path = []


class Network:
    def __init__(self, bank, cfg=None, handoffs=True, messages=True, rules=None):
        if [E.POSITIONS[z] for z in E.AGENT_ZONE] != ['DMZ', 'LAN', 'User', 'Admin']:
            raise RuntimeError('Zone order differs from declared topology')
        self.bank = bank; self.cfg = cells.config()[0] if cfg is None else cfg
        self.handoffs, self.messages = handoffs, messages
        self.rules = WorldRules.default() if rules is None else rules
        self.scorer = __import__('eemarl.envs.env', fromlist=['EEMARLEnv']).EEMARLEnv(self.cfg)
        self.v1 = cells.config()[1]; self.costs = action_costs(self.v1)

    def __getstate__(self): return dict(self.__dict__, bank=None)

    def clone(self):
        # Historical trace rows/specifications are immutable during step(). Copy live state only.
        e = copy.copy(self); e.bank = self.bank; e.ss = []
        for s in self.ss:
            other = copy.copy(s); other.depth = set(s.depth); other.path = list(s.path); e.ss.append(other)
        e.last = self.last.copy(); e.run = self.run.copy(); e.labels = self.labels.copy()
        e.eng = self.eng.copy(); e.seen = self.seen.copy()
        e.requests = copy.deepcopy(self.requests); e.logs = [{k: list(v) for k, v in log.items()} for log in self.logs]
        e.events = list(self.events); e.trace = list(self.trace); e.previous_node = dict(self.previous_node)
        e.counts = dict(self.counts)
        e._prior_labels = self._prior_labels.copy()
        e._offer_keys = dict(self._offer_keys)
        e.leases = copy.deepcopy(self.leases); e.ack_events = list(self.ack_events)
        return e

    def reset(self, bundle):
        specs, offsets = bundle
        if len(specs) != 2 or len(offsets) != 2 or len({s.run_id for s in specs}) != 2 or min(offsets) != 0:
            raise ValueError('Two distinct streams and nonnegative offsets required')
        if any(o < 0 for o in offsets):
            raise ValueError('Negative offset')
        self.ss = [Session(s, int(o)) for s, o in zip(specs, offsets)]
        self._offer_keys={}
        self._prior_labels = np.zeros((A,NT),np.float32)
        self.leases = {}; self.ack_events = []
        self.tick = 0; self.last = np.zeros(A, np.int64); self.run = np.ones(A, np.int64); self.requests = {}
        self.logs = [{} for _ in range(A)]; self.labels = np.zeros((A, NT), np.float32)
        self.eng = np.zeros(A, np.float32); self.seen = np.zeros(A, np.float32)
        self.cost = self.reward = 0.; self.commands = self.handoffs_done = self.collection_commands = self.denials = 0
        self.counts = dict(follows=0, dead_ends=0, dead_end_exposures=0, failed_exposures=0, engaged_exposures=0,
                           unobserved=0)
        self.ticks = 0; self.events = []; self.trace = []
        self.previous_node = {s.run_id: 'gw_' + E.POSITIONS[s.entry] if s.entry >= 0 else 'gw_Internet' for s in specs}
        return self.local()

    @property
    def done(self): return all(s.done for s in self.ss)

    def active(self): return [s for s in self.ss if not s.done and s.offset <= self.tick]

    def local(self):
        L = np.zeros((A, LOCAL), np.float32); hs = []; recent = []
        for i in range(A):
            L[i, E.O_AGENT + i] = 1; L[i, E.O_SIGHTED] = self.seen[i]
            L[i, E.O_TECH:E.O_TECH + NT] = self.labels[i]
            L[i, E.O_MYDECOY + int(self.last[i])] = 1; L[i, E.O_MYENGAGED] = self.eng[i]
            # Endpoint-visible request type. No current/future technique, goal or bait outcome is sent.
            incoming = [r for r in self.requests.values() if r['dest'] == i and r['until'] >= self.tick]
            if self.messages and incoming:
                L[i, E.O_WIRED] = 1. if any(r['role'] == 2 for r in incoming) else .5
            L[i, E.O_MYCOMP] = float(any(s.stage == 1 and s.trap_left > 0 and s.owner == i and not s.done for s in self.ss))
            L[i, E.O_LOAD] = float(any(s.stage == 2 and s.owner == i and not s.done for s in self.ss))
            L[i, E.O_STEP] = self.tick / 128
            h, rc = self.bank.features(self.logs[i]); hs.append(h); recent.append(rc)
        return np.concatenate([L, np.asarray(hs), np.asarray(recent)[:, None]], axis=1).astype(np.float32)

    def global_state(self, x):
        """Privileged state for the central critic only (never an actor input)."""
        g = [x[:, :LOCAL].ravel(), x[:, LOCAL:LOCAL + H].ravel()]
        for s in self.ss:
            zone = np.zeros(NP); target = np.zeros(NP); dep = np.zeros(NT)
            if s.stage and s.owner >= 0:
                zone[E.AGENT_ZONE[s.owner]] = 1
            elif s.t and int(s.spec.positions[s.t - 1]) >= 0:
                zone[int(s.spec.positions[s.t - 1])] = 1
            if s.spec.target >= 0:
                target[s.spec.target] = 1
            dep[list(s.depth)] = 1
            g.append(np.r_[zone, target, dep, s.t / s.spec.horizon, s.stage / 2, s.trap_left / CFG['trap_ticks'],
                s.burned, s.objective, s.progress / max(1, self.cfg.goal_steps), s.done,
                max(0, s.offset - self.tick) / 8, s.engaged / max(1, s.spec.horizon), s.owner / 3])
            source = np.zeros(A); dest = np.zeros(A); request = self.requests.get(s.spec.run_id)
            if request:
                source[request['source']] = 1; dest[request['dest']] = 1
            g.append(np.r_[source, dest, request['role'] / 2 if request else 0,
                max(0, request['until'] - self.tick) / CFG['request_ttl'] if request else 0])
        endpoints = np.zeros((A, 2))
        for r in self.requests.values():
            endpoints[r['source'], 0] += 1; endpoints[r['dest'], 1] += 1
        g.extend([endpoints.ravel(), [self.tick / 128]])
        for s in self.ss:                     # appended after the v0.2 layout, so its prefix is unchanged
            to = np.zeros(A)
            if s.follow:
                to[s.follow['dest']] = 1
            g.append(np.r_[float(s.follow is not None), to, s.follow['role'] / 2 if s.follow else 0.,
                s.follow.get('position', 0) / 29 if s.follow else 0.,
                s.follow.get('wait', 0) / CFG['request_ttl'] if s.follow else 0.])
        result = np.concatenate(g).astype(np.float32)
        if result.shape != (GDIM,):
            raise RuntimeError('Global layout mismatch')
        return result

    def critic_inputs(self, central):
        x = self.local(); L = x[:, :LOCAL]; h = x[:, LOCAL:LOCAL + H]
        if not central:
            return np.concatenate([L, h], axis=1)
        g = self.global_state(x)
        return np.stack([np.r_[g, h[i], np.eye(A)[i]] for i in range(A)]).astype(np.float32)

    def _native_agent(self, s): return E.ZONE_AGENT.get(int(s.spec.positions[s.t]))

    @staticmethod
    def destination(run_id, source, role):
        """Role-graph neighbour the bait of `source` leads to (deterministic per attack, as v0.2's requests)."""
        edges = COLLECT_EDGES if role == 2 else TRAP_EDGES
        candidates = sorted(d for sender, d in edges if sender == source)
        if not candidates:
            return None
        return candidates[int(hashlib.sha256(run_id.encode()).hexdigest()[:8], 16) % len(candidates)]

    def _request(self, s, source, role):
        d = self.destination(s.spec.run_id, source, role)
        if d is not None:
            self.requests[s.spec.run_id] = {'source': source, 'dest': d, 'role': role,
                                            'until': self.tick + CFG['request_ttl']}
            self._request_context(s.spec.run_id,source)

    def collector_offer(self, agent):
        pending=sorted(self.requests.items())
        prior=self._offer_keys.get(agent)
        if prior in self.requests:
            r=self.requests[prior]
            if r['dest']==agent and r['role']==2 and r['until']>=self.tick and not (prior in self.leases and self.leases[prior]['until']>=self.tick):
                return prior,r
        shift=self.tick % len(pending) if pending else 0
        return next(((key,r) for key,r in pending[shift:]+pending[:shift]
                     if r['dest']==agent and r['role']==2 and r['until']>=self.tick
                     and not (key in self.leases and self.leases[key]['until']>=self.tick)),None)

    def receiver_profile(self, agent):
        return next((s.collection_service for s in self.active() if s.stage==2 and s.owner==agent),5)

    def _request_context(self, key, source):
        if self.rules.service_aware and key in self.requests:
            self.requests[key]['context']=tuple(int(j) for j in np.flatnonzero(self._prior_labels[source]))

    def endpoint(self, agent):
        """Control-plane packets visible only to the source and receiver; no command/goal/draw data."""
        if not self.messages:return []
        return [dict(run=k, **r) for k,r in sorted(self.leases.items())
                if agent in (r['source'],r['dest']) and r['until'] >= self.tick]

    def _valid_lease(self, key, source, role):
        r=self.leases.get(key)
        return bool(r and r['source']==source and r['role']==role and r['until']>=self.tick)

    def _clean_leases(self):
        # TTL and explicit transfer completion/abort are control-plane events, not future state prediction.
        for key,r in list(self.leases.items()):
            if r['until'] < self.tick:
                self.leases.pop(key)

    def _acknowledge(self, ready, actions):
        if not self.messages or not self.handoffs:return
        occupied={s.owner for s in self.active() if s.stage and (s.stage==2 or s.trap_left>0)}
        reserved={r['dest'] for r in self.leases.values()} if self.rules.service_reservation else set()
        candidates=sorted(self.requests.items())
        shift=self.tick % len(candidates) if candidates else 0
        for key,r in candidates[shift:]+candidates[:shift]:
            if key in self.leases or r['until'] < self.tick:continue
            dst=r['dest']
            if self.rules.service_aware and r['role']==2 and self._offer_keys.get(dst)!=key:continue
            need=int(actions[dst]) if self.rules.service_aware and r['role']==2 else NEED[r['role']]
            if need not in range(1,6):continue
            # This is an acceptance of the receiver's ALREADY EXECUTED action, never a future-ready oracle.
            if dst in occupied or dst in reserved or actions[dst]!=need or not ready[dst]:continue
            resident={s.owner for s in self.active() if s.stage==2}
            if self.rules.service_reservation and len(reserved|resident|{dst})>CFG['k']:continue
            self.leases[key]=dict(source=r['source'],dest=dst,role=r['role'],until=self.tick+self.rules.ack_ttl)
            if self.rules.service_aware:self.leases[key]['service']=need
            self.ack_events.append(dict(tick=self.tick,run=key,source=r['source'],dest=dst,role=r['role']))
            if self.rules.service_reservation:reserved.add(dst)

    def step(self, actions):
        if self.done:
            raise RuntimeError('Finished episode')
        R = self.rules
        self._offer_keys={i:offer[0] for i in range(A) if (offer:=self.collector_offer(i)) is not None} if R.service_aware else {}
        self._prior_labels=self.labels.copy()
        self._clean_leases()
        proposed = validated_actions(actions); a = proposed.copy()
        reserved={r['dest']:r.get('service',NEED[r['role']]) for r in self.leases.values()} if R.service_reservation else {}
        for dst,service in reserved.items():a[dst]=service
        resident = {s.owner for s in self.active() if R.collection_persistent and s.stage == 2 and not s.burned}
        offers={r['dest'] for r in self.requests.values() if r['role']==2 and r['until']>=self.tick} if R.service_aware else set()
        order = [(self.tick + j) % A for j in range(A)]
        priority=resident|set(reserved)
        wants = [i for i in order if i in priority] + [i for i in order if i not in priority and (a[i] in (2,5) or (i in offers and a[i]>0))]
        for i in wants[CFG['k']:]:
            a[i] = 0
        self.denials += len(wants[CFG['k']:])
        # A high response serves only after `prep` earlier ticks of the same executed response (default one tick).
        run = np.where(a == self.last, self.run + 1, 1)
        ready = (run > R.prep) & (np.isin(a,(2,5)) | np.array([R.service_aware and i in (offers|resident|set(reserved)) and a[i]>0 for i in range(A)]))
        cost = float(self.costs[a].sum())
        # Hosting is independent of the chosen service: retain its K reservation and at least the high-host price.
        cost += sum(max(0., float(self.costs[5] - self.costs[a[i]])) for i in resident)
        if R.service_aware:
            cost += sum(max(0.,float(self.costs[5]-self.costs[a[i]])) for i in (offers|set(reserved))-resident if a[i]>0)
        reward = -cost
        link_load = {}; network_events = []
        active = self.active(); by = {s.spec.run_id: s for s in active}; transfers = []; dead = set()
        for s in active:
            if (s.stage == 2 and not R.collection_persistent and not (a[s.owner] == 5 and ready[s.owner])) or (s.stage == 1 and s.trap_left <= 0):
                s.stage = 0; s.owner = -1
        occupied = {s.owner for s in active if s.stage > 0}
        if R.bait == 'free':
            # aarf v0.2 (legacy only): the source's lure ACTION moves the attacker in the same tick.
            pending = sorted(list(self.requests.items()))
            shift = self.tick % len(pending) if pending else 0
            for key, r in pending[shift:] + pending[:shift]:
                s = by.get(key)
                if s is None or r['until'] < self.tick or s.burned:
                    self.requests.pop(key, None); continue
                source = r['source']; dst = r['dest']; need = NEED[r['role']]
                present = s.owner if s.stage else self._native_agent(s)
                valid = present == source and (r['role'] == 1 or s.stage == 1)
                if self.handoffs and valid and a[source] in (3, 4) and a[dst] == need and ready[dst] and dst not in occupied:
                    s.stage = r['role']; s.owner = dst; s.trap_left = CFG['trap_ticks']
                    s.path.append((source, dst, self.tick)); transfers.append(key)
                    occupied.add(dst); self.handoffs_done += 1; self.requests.pop(key, None)
        else:
            # F1: the bait was taken on the previous command; the attacker arrives now.
            for key in sorted(self.requests):
                r = self.requests[key]
                if key not in by or r['until'] < self.tick or by[key].burned:
                    self.requests.pop(key, None)      # expired warnings disappear, as in v0.2
            followers = [s for s in active if s.follow is not None]
            shift = self.tick % len(followers) if followers else 0
            for s in followers[shift:] + followers[:shift]:
                f = dict(s.follow); s.follow = None
                if R.topology_active:
                    path = f.get('path', ())
                    pos = f.get('position', 0)
                    blocked = not path or any(tuple(edge) in R.blocked_edges or edge[1] not in TOPO.ADJ.get(edge[0], ())
                                               for edge in zip(path[pos:], path[pos + 1:]))
                    moved = 0
                    if not blocked:
                        while pos + 1 < len(path) and moved < R.edges_per_tick:
                            edge = (path[pos], path[pos + 1])
                            if link_load.get(edge, 0) >= R.link_capacity:
                                break
                            link_load[edge] = link_load.get(edge, 0) + 1
                            pos += 1; moved += 1
                    f['position'] = pos
                    f['wait'] = 0 if moved else f.get('wait', 0) + 1
                    network_events.append(dict(run=s.spec.run_id, path=list(path), position=pos,
                                               moved=moved, blocked=blocked, wait=f['wait']))
                    if blocked or f['wait'] >= CFG['request_ttl']:
                        dead.add(s.spec.run_id); continue
                    if pos + 1 < len(path):
                        s.follow = f
                        if s.spec.run_id in self.requests:
                            self.requests[s.spec.run_id]['until'] = self.tick + CFG['request_ttl']
                        continue
                if self.handoffs and (not R.acknowledgement or self._valid_lease(s.spec.run_id,f['source'],f['role'])) and a[f['dest']] == self.leases.get(s.spec.run_id,{}).get('service',NEED[f['role']]) and ready[f['dest']] and f['dest'] not in occupied:
                    s.collection_service=self.leases.get(s.spec.run_id,{}).get('service',5)
                    s.stage = f['role']; s.owner = f['dest']; s.trap_left = CFG['trap_ticks']
                    s.path.append((f['source'], f['dest'], self.tick)); transfers.append(s.spec.run_id)
                    occupied.add(f['dest']); self.handoffs_done += 1; self.requests.pop(s.spec.run_id, None)
                else:
                    dead.add(s.spec.run_id)
        if R.acknowledgement:
            for s in active:
                if s.spec.run_id in transfers or s.spec.run_id in dead:
                    self.leases.pop(s.spec.run_id,None)
        self.labels[:] = 0; self.eng[:] = 0; self.seen[:] = 0; events = []
        beta = self.cfg.beta * R.beta_scale
        for s in active:
            if s.stage == 2 and not R.collection_persistent and not (a[s.owner] == 5 and ready[s.owner]):
                s.stage = 0; s.owner = -1
            if s.stage == 1 and s.trap_left <= 0:
                s.stage = 0; s.owner = -1
            t = s.t; lab = s.spec.commands[t]; u = s.spec.u[:, t]; key = s.spec.run_id
            dead_end = key in dead; dead_exposed = False
            if dead_end:
                self.counts['dead_ends'] += 1
                if not s.burned and u[E.U_DEAD] < R.dead_end_exposure:
                    s.burned = True; s.stage = 0; s.owner = -1; dead_exposed = True
                    self.counts['dead_end_exposures'] += 1
            ag = s.owner if s.stage else self._native_agent(s)
            virtual = bool(s.stage); stage_before = s.stage
            d = int(a[ag]) if ag is not None else 0
            if s.stage == 2 and R.collection == 'full_image':
                score = max(self.scorer.response_score(lab, j) for j in range(1, 6))
            else:
                actual = 1 if d in (2, 5) and not ready[ag] else d
                score = self.scorer.response_score(lab, actual) if ag is not None else 0.
            if s.stage == 2:
                self.collection_commands += 1
            rho = self.cfg.efficacy * score
            engaged = bool(ag is not None and not s.burned and u[E.U_ENGAGE] < rho)
            exposed = bool(engaged and u[E.U_BURN] < beta * (1 - rho))
            failed = bool(R.failed_exposure and virtual and not engaged and not s.burned
                          and u[E.U_BURN] < min(1., beta * R.failed_scale * ((1 - rho) if R.quality_exposure else 1.)))
            self.counts['engaged_exposures'] += int(exposed); self.counts['failed_exposures'] += int(failed)
            new = engaged and bool(set(lab) - s.depth)
            if engaged:
                s.engaged += 1; s.depth.update(lab)
            lost = False
            if not engaged and not virtual and int(s.spec.positions[t]) == s.spec.target and s.spec.goal_cmd[t]:
                s.progress += 1
                if s.progress >= self.cfg.goal_steps:
                    s.objective = True; s.done = True; lost = bool(s.spec.p1)
            if exposed or failed:
                s.burned = True; s.stage = 0; s.owner = -1
            bait = False
            if engaged and not exposed and not s.done and t + 1 < s.spec.horizon and ag is not None:
                if stage_before == 0 and d == 2 and ready[ag] and ag in TRAP and ag not in occupied:
                    s.stage = 1; s.owner = ag; s.trap_left = CFG['trap_ticks']; occupied.add(ag)
                    # A confirmed trap warns its collection receiver at once (control plane, no metric).
                    self._request(s, ag, 2)
                if R.bait == 'engaged' and self.handoffs and d in (3, 4) and stage_before in (0, 1) and s.follow is None and (not R.acknowledgement or self._valid_lease(key,ag,1 if stage_before==0 else 2)):
                    role = 1 if stage_before == 0 else 2
                    to = self.destination(key, ag, role)
                    if to is not None:
                        s.follow = dict(source=ag, dest=to, role=role)
                        if R.topology_active:
                            src = TOPO.decoy(ag, stage_before) if stage_before else TOPO.host(key, int(s.spec.positions[t]))
                            dst = TOPO.decoy(to, role)
                            s.follow.update(path=TOPO.transfer_route(src, dst, R.blocked_edges), position=0, wait=0)
                        if R.acknowledgement:
                            self.leases[key]['until']=self.tick+R.ack_ttl
                        bait = True; self.counts['follows'] += 1
                if d in (1, 3, 4) and s.stage == 0:
                    self._request(s, ag, 1)
            # An accepted trap handoff is an observed capture too: advertise collection after this step.
            if s.stage == 1 and key in transfers and not s.burned and not s.done and t + 1 < s.spec.horizon:
                self._request(s, s.owner, 2)
            # While a trap is live, a lure ATTEMPT refreshes its warning to the collection receiver.
            if (s.stage == 1 and s.trap_left > 0 and not s.burned and not s.done and
                    t + 1 < s.spec.horizon and ag == s.owner and d in (3, 4)):
                self._request(s, ag, 2)
            if stage_before == 1 and s.stage == 1:
                s.trap_left -= 1
            exposed_any = exposed or failed or dead_exposed
            r = float(engaged)
            if self.cfg.reward == 'proposal':
                r += self.cfg.depth_bonus * float(new) - self.cfg.exposure_penalty * float(exposed_any)
            r += self.v1.chain_bonus * float(engaged and key in transfers)
            r -= CFG['goal_loss_penalty'] * float(lost); reward += r
            # The decoy sees every command it hosts; production commands are seen by monitoring (detect).
            observed = bool(engaged or virtual or u[E.U_MOVE] < R.detect)
            if ag is not None and observed:
                self.logs[ag].setdefault(key, []).append(tuple(lab))
                self.labels[ag, list(lab)] = 1; self.eng[ag] += float(engaged) / 2; self.seen[ag] = 1
            elif ag is not None:
                self.counts['unobserved'] += 1
            s.t += 1; s.done = s.done or s.t >= s.spec.horizon
            native = TOPO.host(key, int(s.spec.positions[t]))
            node = TOPO.decoy(ag, stage_before) if virtual else (TOPO.decoy(ag, 0 if d == 1 else 1) if engaged else native)
            route = list(TOPO.route(self.previous_node[key], node))
            self.previous_node[key] = node
            events.append({'run': key, 'index': t, 'agent': ag, 'stage': stage_before,
                'virtual': virtual, 'engaged': engaged, 'exposed': exposed, 'lost': lost, 'transferred': key in transfers,
                'native_node': native, 'executed_node': node, 'physical_route': route,
                'rn': {'response': d, 'ready': bool(ag is not None and ready[ag]), 'bait_taken': bait,
                       'dead_end': dead_end, 'dead_end_exposed': dead_exposed, 'failed_exposed': failed,
                       'observed': observed, 'goal_command': bool(s.spec.goal_cmd[t]),
                       'at_target': int(s.spec.positions[t]) == s.spec.target, 'burned_before': bool(s.burned and not exposed_any)}})
        # Withdraw warnings for closed/expired decoy sessions before the next observation; a warning stays while the
        # attacker is following its bait. Never inspect the next command or recorded zone to do this.
        for s in self.ss:
            offer = self.requests.get(s.spec.run_id)
            if offer and (s.done or (offer['role'] == 2 and s.follow is None and
                    (s.stage != 1 or s.owner != offer['source'] or s.trap_left <= 0))):
                self.requests.pop(s.spec.run_id, None)
            if s.done or s.burned:
                s.follow = None
        if R.acknowledgement:
            # Keep committed leases while transport progresses; release on explicit close.
            for session in self.ss:
                key=session.spec.run_id
                if key in self.leases and session.follow is not None:
                    self.leases[key]['until']=self.tick+R.ack_ttl
                if key in self.leases and session.done:
                    self.leases.pop(key,None)
            self._acknowledge(ready,a)
        self.last = a; self.run = run; self.tick += 1; self.ticks += 1; self.commands += len(events)
        self.cost += cost; self.reward += reward; self.events.extend(events)
        self.trace.append({'tick': self.tick - 1, 'proposed': proposed.tolist(), 'executed': a.tolist(),
            'ready': ready.tolist(), 'transfers': list(transfers), 'streams': events, 'reward': float(reward), 'cost': cost,
            'pending_after': [dict(run=k, **v) for k, v in sorted(self.requests.items())],
            'state_after': [{'stage': s.stage, 'owner': s.owner, 'trap_left': s.trap_left, 'burned': s.burned,
                'objective': s.objective, 'done': s.done, 'index': s.t} for s in self.ss],
            'follow_after': [dict(s.follow) if s.follow else None for s in self.ss]})
        if R.service_aware:
            self.trace[-1]['collection_profiles']=[dict(run=s.spec.run_id,owner=s.owner,service=s.collection_service) for s in self.active() if s.stage==2]
        if R.acknowledgement:
            self.trace[-1]['acknowledgements']=[dict(x) for x in self.ack_events if x['tick']==self.tick-1]
            self.trace[-1]['leases_after']=copy.deepcopy(self.leases)
        if R.topology_active:
            self.trace[-1]['network'] = network_events
        return float(reward), self.done, {'streams': events, 'executed': a.tolist(), 'transfers': len(transfers)}

    def summary(self):
        import json
        if not self.done:
            raise RuntimeError('Cannot score unfinished streams as protected')
        el = [s for s in self.ss if s.spec.p1]
        trace = hashlib.sha256(json.dumps(self.trace, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        return dict(trace_sha256=trace, trace_steps=self.trace, E1=sum(s.engaged for s in self.ss) / 2,
            depth=sum(len(s.depth) for s in self.ss) / 2,
            P1=sum(not s.objective for s in el) / len(el) if el else None, eligible=len(el),
            protected=sum(not s.objective for s in el),
            joint_protection=float(all(not s.objective for s in el)) if el else None, cost=self.cost,
            cost_per_engaged=self.cost / max(1, sum(s.engaged for s in self.ss)),
            handoffs=self.handoffs_done, collection_commands=self.collection_commands, denials=self.denials,
            commands=self.commands, ticks=self.ticks, exposure=sum(s.burned for s in self.ss) / 2,
            world=dict(self.counts),
            streams=[{'run': s.spec.run_id, 'engaged': s.engaged, 'depth': len(s.depth), 'protected': not s.objective,
                'eligible': bool(s.spec.p1), 'burned': s.burned, 'handoff_path': [list(p) for p in s.path]}
                for s in self.ss])
