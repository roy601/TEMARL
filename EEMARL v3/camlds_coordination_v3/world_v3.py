"""Version-3 CAM-LDS role-network world (exploratory development; not a thesis confirmation).

Parents (read-only): camlds_coordination_v2/world_v2.py -> camlds_diagnostic/world.py -> role_network_ack/ack_world.py.
`step()` is the v2 step with the `[v3]`-marked edits. With V3Rules() (all flags off) the world is bit-identical to
the parent world, and with the v2 flags alone it is bit-identical to v2 (test_v3.py checks both against saved hashes).

  lease_cleanup, auto_trap, direct_redirect   as in v2 (see world_v2.py)
  ack_fresh      CORRECTION (v2 finding F2). At the end of every tick, before acknowledgements, a request that its
                 session can no longer use is CANCELLED (removed and logged with a reason):
                   session_done / session_burned;
                   production-side request: the session left production (stage != 0) or this tick's command was
                     handled by an agent other than the request's source (it moved away);
                   trap-side request: the session no longer sits in the source's live trap.
                 Sessions that are following a bait keep their request (it is the transport warning). Only this tick's
                 handling and the session's current stage/burned/done flags are used; never a future position or command.
                 A cancelled request can never be acknowledged, so no lease is stale at birth.
  profiles       CAPABILITY. '' = off (compatibility). Otherwise the catalogue name in services.CATALOGUES; adds one
                 action per profile (index 6, 7, 8 = user, server, admin) available to EVERY agent and every policy.
                 A profile is a high deployment: K=2 arbitration, high-host price costs[5] per tick, ready only after
                 `profile_prep` earlier ticks of the same profile (switching restarts preparation), unready ticks
                 answer as low_network (the parent rule for an unready high response). A ready profile answers each
                 arriving command with services.handle(request class of that command). Profiles serve collection
                 (role 2) at COLLECT nodes; the trap role still needs high_environment. A reservation keeps the
                 service that was acknowledged, so a reserved receiver cannot switch profile.
"""
import copy
from dataclasses import dataclass, asdict
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'camlds_coordination_v2'))
import world_v2 as V2                                  # noqa: E402  (puts the parent folders on sys.path)
from world_v2 import NEED, TRAP, COLLECT, TOPO, CFG, E, A  # noqa: E402,F401
import services as SV                                  # noqa: E402

P = len(SV.PROFILES)
NCLS = len(SV.CLASSES)
PX = P + NCLS                                          # observation extension when profiles are on
import world as _diag                                  # noqa: E402  camlds_diagnostic/world.py
BASE_D, EXTRA, D_DIAG, GDIM = _diag.BASE_D, _diag.EXTRA, _diag.D, _diag.GDIM
LOCAL = _diag.LOCAL


def dims(profiles):
    """(actions, actor input D, central critic input) for a world with or without profiles."""
    px = PX if profiles else 0
    d = D_DIAG + px
    return 6 + (P if profiles else 0), d, GDIM + A * (EXTRA + px) + d


@dataclass(frozen=True)
class V3Rules:
    lease_cleanup: bool = False
    auto_trap: bool = True
    direct_redirect: bool = False
    ack_fresh: bool = False
    profiles: str = ''
    profile_prep: int = 1

    def __post_init__(self):
        if self.profiles:
            SV.catalogue(self.profiles)
        if int(self.profile_prep) != self.profile_prep or self.profile_prep < 1:
            raise ValueError('profile_prep must be a positive integer')

    def to_dict(self):
        return asdict(self)


class Network(V2.Network):
    def __init__(self, bank, cfg=None, handoffs=True, messages=True, rules=None, v3=None):
        v3 = V3Rules() if v3 is None else v3
        if not isinstance(v3, V3Rules):
            raise TypeError('v3 must be V3Rules')
        super().__init__(bank, cfg=cfg, handoffs=handoffs, messages=messages, rules=rules,
                         v2=V2.V2Rules(lease_cleanup=v3.lease_cleanup, auto_trap=v3.auto_trap,
                                       direct_redirect=v3.direct_redirect))
        self.v3 = v3
        self.profiles = bool(v3.profiles)
        self.n_actions, self.D, self.CENTRAL = dims(self.profiles)
        self.acost = np.concatenate([self.costs, np.full(P, self.costs[5])]) if self.profiles else self.costs
        self.requests_of = SV.request_table() if self.profiles else None
        self._v3_state()

    def _v3_state(self):
        self.lease_service = {}; self.last_class = np.zeros((A, NCLS), np.float32)
        self.cancel_events = []; self.cancelled = 0

    def reset(self, bundle):
        self._v3_state()
        return super().reset(bundle)

    def clone(self):
        e = super().clone()
        e.lease_service = dict(self.lease_service); e.last_class = self.last_class.copy()
        e.cancel_events = list(self.cancel_events)
        return e

    # ---- capability helpers ----------------------------------------------------------------------------------
    def validate(self, actions):
        raw = np.asarray(actions)
        if raw.shape != (A,) or raw.dtype.kind not in 'iu' or (raw < 0).any() or (raw >= self.n_actions).any():
            raise ValueError(f'joint action must contain four integer actions in [0, {self.n_actions - 1}]')
        return raw.astype(np.int64, copy=True)

    @staticmethod
    def high(x):
        return x in (2, 5) or x >= 6

    def serves(self, action, role):
        """Executed action that can receive a role-`role` transfer (parent: exactly NEED[role])."""
        if role == 2 and self.profiles and action >= 6:
            return True
        return action == NEED[role]

    def request_class(self, s, t):
        return self.requests_of[s.spec.run_id][t]

    def local(self):
        if not self.profiles:
            return super().local()
        saved = self.last
        self.last = np.where(saved >= 6, 5, saved)      # base one-hot: a profile is a high-host service
        try:
            base = super().local()
        finally:
            self.last = saved
        px = np.zeros((A, PX), np.float32)
        for i in range(A):
            if saved[i] >= 6:
                px[i, saved[i] - 6] = 1.
        px[:, P:] = self.last_class                      # request classes this agent handled last tick (past)
        return np.concatenate([base, px], axis=1).astype(np.float32)

    # ---- control plane ---------------------------------------------------------------------------------------
    def _acknowledge(self, ready, actions):
        if not self.messages or not self.handoffs:return
        occupied={s.owner for s in self.active() if s.stage and (s.stage==2 or s.trap_left>0)}
        reserved={r['dest'] for r in self.leases.values()} if self.rules.service_reservation else set()
        candidates=sorted(self.requests.items())
        shift=self.tick % len(candidates) if candidates else 0
        for key,r in candidates[shift:]+candidates[:shift]:
            if key in self.leases or r['until'] < self.tick:continue
            dst=r['dest']
            # Acceptance of the receiver's ALREADY EXECUTED and ready service, never a future-ready oracle.
            if dst in occupied or dst in reserved or not self.serves(int(actions[dst]), r['role']) or not ready[dst]:continue  # [v3]
            resident={s.owner for s in self.active() if s.stage==2}
            if self.rules.service_reservation and len(reserved|resident|{dst})>CFG['k']:continue
            self.leases[key]=dict(source=r['source'],dest=dst,role=r['role'],until=self.tick+self.rules.ack_ttl)
            if self.profiles:
                self.lease_service[key] = int(actions[dst])  # [v3] the acknowledged service is what is reserved
            self.ack_events.append(dict(tick=self.tick,run=key,source=r['source'],dest=dst,role=r['role']))
            if self.rules.service_reservation:reserved.add(dst)

    def _cancel_stale_requests(self, served):
        """[v3 ack_fresh] Cancel requests their session can no longer use. Past/current information only."""
        for s in self.ss:
            key = s.spec.run_id; r = self.requests.get(key)
            if r is None or s.follow is not None or key in self.leases:
                continue
            if s.done:
                reason = 'session_done'
            elif s.burned:
                reason = 'session_burned'
            else:
                trap_side = r['role'] == 2 and s.stage == 1 and s.owner == r['source']
                if trap_side or (r['role'] == 2 and not self.v2.direct_redirect):
                    reason = 'left_trap' if (s.stage != 1 or s.owner != r['source'] or s.trap_left <= 0) else None
                elif s.stage != 0:
                    reason = 'left_production'
                elif key in served and served[key] != r['source']:
                    reason = 'moved_away'
                else:
                    reason = None
            if reason:
                self.requests.pop(key)
                self.cancelled += 1
                self.cancel_events.append(dict(tick=self.tick, run=key, source=r['source'], dest=r['dest'],
                                               role=r['role'], reason=reason))

    # ---- physics ---------------------------------------------------------------------------------------------
    def step(self, actions):
        if self.done:
            raise RuntimeError('Finished episode')
        R = self.rules; V = self.v2; X = self.v3
        self._clean_leases()
        proposed = self.validate(actions); a = proposed.copy()  # [v3] profile actions are valid when enabled
        reserved={r['dest']:self.lease_service.get(k, NEED[r['role']]) for k,r in self.leases.items()} if R.service_reservation else {}  # [v3]
        for dst,service in reserved.items():a[dst]=service
        resident = {s.owner for s in self.active() if R.collection_persistent and s.stage == 2 and not s.burned}
        order = [(self.tick + j) % A for j in range(A)]
        priority=resident|set(reserved)
        wants = [i for i in order if i in priority] + [i for i in order if i not in priority and self.high(a[i])]  # [v3]
        for i in wants[CFG['k']:]:
            a[i] = 0
        self.denials += len(wants[CFG['k']:])
        # A high response serves only after `prep` earlier ticks of the same executed response (default one tick).
        run = np.where(a == self.last, self.run + 1, 1)
        prep = np.where(a >= 6, X.profile_prep, R.prep)                                          # [v3]
        ready = (run > prep) & (np.isin(a, (2, 5)) | (a >= 6))                                    # [v3]
        cost = float(self.acost[a].sum())                                                         # [v3]
        # Hosting is independent of the chosen service: retain its K reservation and at least the high-host price.
        cost += sum(max(0., float(self.costs[5] - self.acost[a[i]])) for i in resident)          # [v3]
        reward = -cost
        link_load = {}; network_events = []
        active = self.active(); by = {s.spec.run_id: s for s in active}; transfers = []; dead = set()
        for s in active:
            if (s.stage == 2 and not R.collection_persistent and not (self.serves(a[s.owner], 2) and ready[s.owner])) or (s.stage == 1 and s.trap_left <= 0):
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
                source = r['source']; dst = r['dest']
                present = s.owner if s.stage else self._native_agent(s)
                valid = present == source and (r['role'] == 1 or s.stage == 1)
                if self.handoffs and valid and a[source] in (3, 4) and self.serves(a[dst], r['role']) and ready[dst] and dst not in occupied:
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
                if self.handoffs and (not R.acknowledgement or self._valid_lease(s.spec.run_id,f['source'],f['role'])) and self.serves(a[f['dest']], f['role']) and ready[f['dest']] and f['dest'] not in occupied:  # [v3]
                    s.stage = f['role']; s.owner = f['dest']; s.trap_left = CFG['trap_ticks']
                    s.path.append((f['source'], f['dest'], self.tick)); transfers.append(s.spec.run_id)
                    occupied.add(f['dest']); self.handoffs_done += 1; self.requests.pop(s.spec.run_id, None)
                else:
                    dead.add(s.spec.run_id)
        if R.acknowledgement:
            for s in active:
                if s.spec.run_id in transfers or s.spec.run_id in dead:
                    self.leases.pop(s.spec.run_id,None)
        self.labels[:] = 0; self.eng[:] = 0; self.seen[:] = 0; events = []; served = {}
        self.last_class[:] = 0                                                                    # [v3]
        beta = self.cfg.beta * R.beta_scale
        for s in active:
            if s.stage == 2 and not R.collection_persistent and not (self.serves(a[s.owner], 2) and ready[s.owner]):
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
            module = None
            if s.stage == 2 and R.collection == 'full_image':
                score = max(self.scorer.response_score(lab, j) for j in range(1, 6))
            elif d >= 6:                                                                          # [v3] handler
                klass = self.request_class(s, t)
                module = SV.handle(X.profiles, SV.profile_of(d), klass) if ready[ag] else 1
                score = self.scorer.response_score(lab, module)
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
                if V.auto_trap and stage_before == 0 and d == 2 and ready[ag] and ag in TRAP and ag not in occupied:
                    s.stage = 1; s.owner = ag; s.trap_left = CFG['trap_ticks']; occupied.add(ag)
                    # A confirmed trap warns its collection receiver at once (control plane, no metric).
                    self._request(s, ag, 2)
                if R.bait == 'engaged' and self.handoffs and d in (3, 4) and stage_before in (0, 1) and s.follow is None and (not R.acknowledgement or self._valid_lease(key,ag,self._production_role() if stage_before==0 else 2)):
                    role = self._production_role() if stage_before == 0 else 2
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
                    self._request(s, ag, self._production_role())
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
                if self.profiles:
                    self.last_class[ag, SV.CLASSES.index(self.request_class(s, t))] = 1.        # [v3] past, own
            elif ag is not None:
                self.counts['unobserved'] += 1
            s.t += 1; s.done = s.done or s.t >= s.spec.horizon
            native = TOPO.host(key, int(s.spec.positions[t]))
            node = TOPO.decoy(ag, stage_before) if virtual else (TOPO.decoy(ag, 0 if d == 1 else 1) if engaged else native)
            route = list(TOPO.route(self.previous_node[key], node))
            self.previous_node[key] = node
            served[key] = ag
            rn = {'response': d, 'ready': bool(ag is not None and ready[ag]), 'bait_taken': bait,
                  'dead_end': dead_end, 'dead_end_exposed': dead_exposed, 'failed_exposed': failed,
                  'observed': observed, 'goal_command': bool(s.spec.goal_cmd[t]),
                  'at_target': int(s.spec.positions[t]) == s.spec.target, 'burned_before': bool(s.burned and not exposed_any)}
            if self.profiles:
                rn['module'] = module                                                             # [v3]
            events.append({'run': key, 'index': t, 'agent': ag, 'stage': stage_before,
                'virtual': virtual, 'engaged': engaged, 'exposed': exposed, 'lost': lost, 'transferred': key in transfers,
                'native_node': native, 'executed_node': node, 'physical_route': route, 'rn': rn})
        # Withdraw warnings for closed/expired decoy sessions before the next observation; a warning stays while the
        # attacker is following its bait. Never inspect the next command or recorded zone to do this.
        for s in self.ss:
            offer = self.requests.get(s.spec.run_id)
            direct = V.direct_redirect and offer is not None and s.stage == 0 and not s.burned
            if offer and (s.done or (offer['role'] == 2 and s.follow is None and not direct and
                    (s.stage != 1 or s.owner != offer['source'] or s.trap_left <= 0))):
                self.requests.pop(s.spec.run_id, None)
            if s.done or s.burned:
                s.follow = None
        tick_cancels = []
        if R.acknowledgement:
            # Keep committed leases while transport progresses; release on explicit close.
            for session in self.ss:
                key=session.spec.run_id
                if key in self.leases and session.follow is not None:
                    self.leases[key]['until']=self.tick+R.ack_ttl
                if key in self.leases and session.done:
                    self.leases.pop(key,None)
            if V.lease_cleanup:
                self._release_stale_leases(served)
            if X.ack_fresh:                                                                       # [v3]
                before = len(self.cancel_events)
                self._cancel_stale_requests(served)
                tick_cancels = self.cancel_events[before:]
            self._acknowledge(ready,a)
        if self.profiles:
            self.lease_service = {k: v for k, v in self.lease_service.items() if k in self.leases}
        self.last = a; self.run = run; self.tick += 1; self.ticks += 1; self.commands += len(events)
        self.cost += cost; self.reward += reward; self.events.extend(events)
        self.trace.append({'tick': self.tick - 1, 'proposed': proposed.tolist(), 'executed': a.tolist(),
            'ready': ready.tolist(), 'transfers': list(transfers), 'streams': events, 'reward': float(reward), 'cost': cost,
            'pending_after': [dict(run=k, **v) for k, v in sorted(self.requests.items())],
            'state_after': [{'stage': s.stage, 'owner': s.owner, 'trap_left': s.trap_left, 'burned': s.burned,
                'objective': s.objective, 'done': s.done, 'index': s.t} for s in self.ss],
            'follow_after': [dict(s.follow) if s.follow else None for s in self.ss]})
        if R.acknowledgement:
            self.trace[-1]['acknowledgements']=[dict(x) for x in self.ack_events if x['tick']==self.tick-1]
            self.trace[-1]['leases_after']=copy.deepcopy(self.leases)
        if R.topology_active:
            self.trace[-1]['network'] = network_events
        if X.ack_fresh:
            self.trace[-1]['cancellations'] = [dict(c) for c in tick_cancels]                      # [v3]
        if self.profiles:
            self.trace[-1]['lease_services'] = dict(sorted(self.lease_service.items()))             # [v3]
        return float(reward), self.done, {'streams': events, 'executed': a.tolist(), 'transfers': len(transfers)}


def make(spec, bank, handoffs=True, messages=True):
    """World from a frozen-spec entry {'rules': {...WorldRules overrides}, 'v3': {...V3Rules}}."""
    from dataclasses import replace
    rules = replace(V2.WorldRules.default(), **spec.get('rules', {}))
    return Network(bank, rules=rules, handoffs=handoffs, messages=messages, v3=V3Rules(**spec.get('v3', {})))
