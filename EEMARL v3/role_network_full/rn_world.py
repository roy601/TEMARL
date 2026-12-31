"""Role-separated honeynet on recorded CAM-LDS commands (four fixed honeypots; only the responses adapt).

Forked from aarf_v1_pilot/world.py (Tushit Roy, v0.2/v0.3). REVIEW.md explains each change. The defaults
(WorldRules()) are the corrected world used for training and results:

  F1 bait='engaged'   v1's own lure rule (rules.py: "a successful engagement may initiate a handoff"): a handoff
                      needs a lure that ENGAGES the attacker's command (the attacker takes the bait). The attacker
                      arrives on its NEXT command at the role-graph destination. If that honeypot is not serving the
                      needed high response, ready and free at that moment, the bait was a dead end: exposure with
                      probability 0.4 (v1 PRIMARY.dead_end_exposure), drawn with that command's U_DEAD, and the
                      attacker stays where it was. A request is only the receiver's warning (its O_WIRED input).
  F2 collection='own' the collection server serves its own response class (high_persona) like every other honeypot;
                      before, it scored each command with the best of all five classes, chosen after the command.
  F3 failed_exposure  a command that runs inside a decoy (trap or collection) and is not engaged is exposed with
                      probability beta (v1's beta*(1-rho) at rho=0; AARF's identification probability rises as the
                      response gets worse), drawn with U_BURN. Before, a failed response inside a decoy was free.

Evaluation-only switches (CAGE 4 style robustness, never used in training): detect (production commands seen
by monitoring), beta_scale (attacker better at spotting decoys), prep (ticks a high response needs before it serves),
failed_scale. WorldRules.legacy() reproduces aarf_v1_pilot/world.py step for step (test_rn_world checks it).
No metric is incremented for an alert, request, preparation or handoff itself.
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
FOLLOW_DIM = 2 * (A + 2)                                            # per stream: bait taken, destination, role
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
    prep: int = 1                    # ticks a high response must already run before it serves (CAGE 4 durations)

    def __post_init__(self):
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

    def to_dict(self): return asdict(self)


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
        return e

    def reset(self, bundle):
        specs, offsets = bundle
        if len(specs) != 2 or len(offsets) != 2 or len({s.run_id for s in specs}) != 2 or min(offsets) != 0:
            raise ValueError('Two distinct streams and nonnegative offsets required')
        if any(o < 0 for o in offsets):
            raise ValueError('Negative offset')
        self.ss = [Session(s, int(o)) for s, o in zip(specs, offsets)]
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
            g.append(np.r_[float(s.follow is not None), to, s.follow['role'] / 2 if s.follow else 0.])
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

    def step(self, actions):
        if self.done:
            raise RuntimeError('Finished episode')
        R = self.rules
        proposed = validated_actions(actions); a = proposed.copy()
        wants = [i for i in [(self.tick + j) % A for j in range(A)] if a[i] in (2, 5)]
        for i in wants[CFG['k']:]:
            a[i] = 0
        self.denials += len(wants[CFG['k']:])
        # A high response serves only after `prep` earlier ticks of the same executed response (default one tick).
        run = np.where(a == self.last, self.run + 1, 1)
        ready = (run > R.prep) & np.isin(a, (2, 5))
        cost = float(self.costs[a].sum()); reward = -cost
        active = self.active(); by = {s.spec.run_id: s for s in active}; transfers = []; dead = set()
        for s in active:
            if (s.stage == 2 and not (a[s.owner] == 5 and ready[s.owner])) or (s.stage == 1 and s.trap_left <= 0):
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
                f, s.follow = s.follow, None
                if self.handoffs and a[f['dest']] == NEED[f['role']] and ready[f['dest']] and f['dest'] not in occupied:
                    s.stage = f['role']; s.owner = f['dest']; s.trap_left = CFG['trap_ticks']
                    s.path.append((f['source'], f['dest'], self.tick)); transfers.append(s.spec.run_id)
                    occupied.add(f['dest']); self.handoffs_done += 1; self.requests.pop(s.spec.run_id, None)
                else:
                    dead.add(s.spec.run_id)
        self.labels[:] = 0; self.eng[:] = 0; self.seen[:] = 0; events = []
        beta = self.cfg.beta * R.beta_scale
        for s in active:
            if s.stage == 2 and not (a[s.owner] == 5 and ready[s.owner]):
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
                          and u[E.U_BURN] < beta * R.failed_scale)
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
                if R.bait == 'engaged' and self.handoffs and d in (3, 4) and stage_before in (0, 1):
                    role = 1 if stage_before == 0 else 2
                    to = self.destination(key, ag, role)
                    if to is not None:
                        s.follow = dict(source=ag, dest=to, role=role); bait = True; self.counts['follows'] += 1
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
        self.last = a; self.run = run; self.tick += 1; self.ticks += 1; self.commands += len(events)
        self.cost += cost; self.reward += reward; self.events.extend(events)
        self.trace.append({'tick': self.tick - 1, 'proposed': proposed.tolist(), 'executed': a.tolist(),
            'ready': ready.tolist(), 'transfers': list(transfers), 'streams': events, 'reward': float(reward), 'cost': cost,
            'pending_after': [dict(run=k, **v) for k, v in sorted(self.requests.items())],
            'state_after': [{'stage': s.stage, 'owner': s.owner, 'trap_left': s.trap_left, 'burned': s.burned,
                'objective': s.objective, 'done': s.done, 'index': s.t} for s in self.ss],
            'follow_after': [dict(s.follow) if s.follow else None for s in self.ss]})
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
