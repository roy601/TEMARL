"""Version-2 CAM-LDS role-network world (exploratory development; not a thesis confirmation).

Parent: camlds_diagnostic/world.py (endpoint fields) -> role_network_ack/ack_world.py (physics), snapshot 7de818e22.
Neither parent file is edited. `step()` below is generated from ack_world.Network.step with five marked
`[v2]` edits; everything else (observation, critic state, endpoint packets, ACK rule, summary) is inherited.

With the default V2Rules() the world is bit-identical to the parent (test_world_v2.py checks every saved
PC 1 audit trace hash). Each flag is one declared change, switched on separately in the audit:

  lease_cleanup    CORRECTION. Release an ACK lease when its session can no longer use it: the session is
                   burned/done, its stage changed, or this tick's command was handled by another agent.
                   Only past/current information is used (never the next recorded position or command).
  auto_trap        MODEL CHOICE (default True = parent). If False, a production high_environment engagement
                   no longer silently starts a temporary trap; traps start only through a handoff.
  direct_redirect  MODEL ALTERNATIVE. A production lure leads straight to a collector (role 2, COLLECT_EDGES)
                   instead of a temporary trap (role 1). Used with auto_trap=False as the single-hop control
                   requested by the checklist ("show why a simpler direct redirect cannot do the same").
"""
import copy
from dataclasses import dataclass, asdict
import numpy as np
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE.parent / 'camlds_diagnostic', HERE.parent / 'role_network_full', HERE.parent / 'role_network_ack'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import world as diagnostic_world                      # camlds_diagnostic/world.py (read-only import)
from ack_world import (WorldRules, NEED, TRAP, COLLECT, TRAP_EDGES, COLLECT_EDGES, TOPO, CFG, E, A,  # noqa: F401
                       validated_actions)


@dataclass(frozen=True)
class V2Rules:
    lease_cleanup: bool = False
    auto_trap: bool = True
    direct_redirect: bool = False

    def to_dict(self):
        return asdict(self)


class Network(diagnostic_world.Network):
    """Same observation/critic layout as the diagnostic world; only step() physics differ by V2Rules flags."""

    def __init__(self, bank, cfg=None, handoffs=True, messages=True, rules=None, v2=None):
        super().__init__(bank, cfg=cfg, handoffs=handoffs, messages=messages, rules=rules)
        self.v2 = V2Rules() if v2 is None else v2
        if not isinstance(self.v2, V2Rules):
            raise TypeError('v2 must be V2Rules')
        self.stale_released = 0

    def reset(self, bundle):
        self.stale_released = 0
        return super().reset(bundle)

    def _production_role(self):
        return 2 if self.v2.direct_redirect else 1

    def _release_stale_leases(self, served):
        """Drop leases that cannot serve their session any more. Uses only state known after this tick."""
        for s in self.ss:
            key = s.spec.run_id
            lease = self.leases.get(key)
            if lease is None or s.follow is not None:
                continue
            if s.burned or s.done:
                stale = True
            elif lease['role'] == 1 or (self.v2.direct_redirect and s.stage == 0):
                # production-side lease: the session must still be in production and handled by the source
                stale = s.stage != 0 or served.get(key, lease['source']) != lease['source']
            else:
                # trap-side collection lease: the source must still own a live trap holding the session
                stale = s.stage != 1 or s.owner != lease['source'] or s.trap_left <= 0
            if stale:
                self.leases.pop(key)
                self.stale_released += 1

    def step(self, actions):
        if self.done:
            raise RuntimeError('Finished episode')
        R = self.rules; V = self.v2  # V: version-2 flags; defaults reproduce the parent world exactly
        self._clean_leases()
        proposed = validated_actions(actions); a = proposed.copy()
        reserved={r['dest']:NEED[r['role']] for r in self.leases.values()} if R.service_reservation else {}
        for dst,service in reserved.items():a[dst]=service
        resident = {s.owner for s in self.active() if R.collection_persistent and s.stage == 2 and not s.burned}
        order = [(self.tick + j) % A for j in range(A)]
        priority=resident|set(reserved)
        wants = [i for i in order if i in priority] + [i for i in order if i not in priority and a[i] in (2, 5)]
        for i in wants[CFG['k']:]:
            a[i] = 0
        self.denials += len(wants[CFG['k']:])
        # A high response serves only after `prep` earlier ticks of the same executed response (default one tick).
        run = np.where(a == self.last, self.run + 1, 1)
        ready = (run > R.prep) & np.isin(a, (2, 5))
        cost = float(self.costs[a].sum())
        # Hosting is independent of the chosen service: retain its K reservation and at least the high-host price.
        cost += sum(max(0., float(self.costs[5] - self.costs[a[i]])) for i in resident)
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
                if self.handoffs and (not R.acknowledgement or self._valid_lease(s.spec.run_id,f['source'],f['role'])) and a[f['dest']] == NEED[f['role']] and ready[f['dest']] and f['dest'] not in occupied:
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
                if V.auto_trap and stage_before == 0 and d == 2 and ready[ag] and ag in TRAP and ag not in occupied:  # [v2 flag]
                    s.stage = 1; s.owner = ag; s.trap_left = CFG['trap_ticks']; occupied.add(ag)
                    # A confirmed trap warns its collection receiver at once (control plane, no metric).
                    self._request(s, ag, 2)
                if R.bait == 'engaged' and self.handoffs and d in (3, 4) and stage_before in (0, 1) and s.follow is None and (not R.acknowledgement or self._valid_lease(key,ag,self._production_role() if stage_before==0 else 2)):
                    role = self._production_role() if stage_before == 0 else 2  # [v2 flag]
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
                    self._request(s, ag, self._production_role())  # [v2 flag]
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
            served[key] = ag  # [v2] agent that handled this tick's command (past information)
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
            direct = V.direct_redirect and offer is not None and s.stage == 0 and not s.burned  # [v2 flag]
            if offer and (s.done or (offer['role'] == 2 and s.follow is None and not direct and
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
            if V.lease_cleanup:
                self._release_stale_leases(served)  # [v2 flag]
            self._acknowledge(ready,a)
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
        return float(reward), self.done, {'streams': events, 'executed': a.tolist(), 'transfers': len(transfers)}

