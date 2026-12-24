"""Synthetic four-zone mission dynamics driven by unchanged CasinoLimit command sequences.

No parameters are estimated from attacker outcomes. See README.md for assumptions.
"""
from dataclasses import dataclass, asdict
import hashlib
import json
import math

ZONES = ('DMZ', 'LAN', 'User', 'Admin')
MACHINE_ZONE = {'start': 'DMZ', 'bastion': 'LAN', 'meet': 'User', 'intranet': 'Admin'}
RESPONSES = ('ordinary', 'low_network', 'high_environment', 'lure_credential', 'lure_file', 'high_persona')
HIGH = (2, 5)
LURE = (3, 4)


@dataclass(frozen=True)
class Config:
    safe_collection: bool = True
    k: int = 1
    high_cost: float = .5
    low_cost: float = .1
    message_cost: float = .01
    engage: tuple = (.05, .30, .75, .60, .60, .75)
    exposure: float = .02
    decoy_commands: int = 3
    containment_hits: int = 2
    handoffs: bool = True
    messages: bool = True

    def __post_init__(self):
        if type(self.safe_collection) is not bool:
            raise ValueError('safe_collection must be bool')
        if type(self.k) is not int or not 1 <= self.k <= 4:
            raise ValueError('k must be an integer in [1,4]')
        if len(self.engage) != 6 or any(not math.isfinite(p) or not 0 <= p <= 1 for p in self.engage):
            raise ValueError('six finite engagement probabilities required')
        if not math.isfinite(self.exposure) or not 0 <= self.exposure <= 1:
            raise ValueError('invalid exposure probability')
        if any(not math.isfinite(c) or c < 0 for c in (self.high_cost, self.low_cost, self.message_cost)):
            raise ValueError('invalid costs')
        if any(type(v) is not int or v < 1 for v in (self.decoy_commands, self.containment_hits)):
            raise ValueError('invalid containment parameters')
        if self.containment_hits > self.decoy_commands:
            raise ValueError('containment must be possible within the decoy horizon')


@dataclass(frozen=True)
class Action:
    response: int = 0
    send: tuple = ()  # stream IDs visible at this source, offered to next zone in ring


class Mission:
    def __init__(self, runs, seed=0, config=Config()):
        if not runs or len({r['id'] for r in runs}) != len(runs):
            raise ValueError('distinct nonempty runs required')
        for run in runs:
            if len(run['commands']) < 8:
                raise ValueError('missions need at least eight recorded commands')
        self.cfg, self.seed, self.tick = config, seed, 0
        self.runs = tuple(runs)
        self.streams = [dict(index=0, stage=0, status='active', decoy=None, ttl=0, hits=0,
                             exposed=False, engaged=0, depth=set(), handoffs=0, isolated=False,
                             post_commands=0, post_engaged=0, post_depth=set()) for _ in runs]
        self.inbox = [() for _ in ZONES]
        self.history = [[] for _ in ZONES]
        self.last = [0] * 4
        self.cost = 0.
        self.counts = dict(high_requests=0, high_denials=0, messages=0, handoffs=0,
                           capacity_blocks=0, unavailable_partners=0, processed_commands=0)
        self.events = []

    @property
    def done(self):
        return all(s['status'] not in ('active','collecting') for s in self.streams)

    def uniform(self, stream, channel):
        key = json.dumps([self.seed, self.runs[stream]['id'], self.streams[stream]['index'], channel])
        return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], 'big') / 2**64

    def location(self, s):
        return s['decoy'] if s['decoy'] is not None else s['stage']

    def ready(self, i):
        s = self.streams[i]
        # Mission prerequisites are synthetic command-budget checkpoints, not trace goal labels.
        threshold = (len(self.runs[i]['commands']) * (s['stage'] + 1)) // 5
        return not s['isolated'] and s['decoy'] is None and s['index'] >= threshold

    def observe(self):
        out = []
        for z in range(4):
            local = []
            for i, s in enumerate(self.streams):
                if s['status'] in ('active','collecting') and self.location(s) == z:
                    local.append(dict(stream=i, mission_attempt=self.ready(i),
                                      decoy=s['decoy'] is not None, isolated=s['isolated']))
            out.append(dict(zone=z, sessions=tuple(local), history=tuple(self.history[z][-16:]),
                            inbox=self.inbox[z], last_executed=self.last[z]))
        return tuple(out)

    def step(self, actions):
        if self.done:
            raise RuntimeError('episode finished')
        actions = tuple(actions)
        if len(actions) != 4 or any(not isinstance(a, Action) or type(a.response) is not int or
                                   not 0 <= a.response < 6 or not isinstance(a.send, tuple) for a in actions):
            raise ValueError('four valid actions required')
        before = self.observe()
        for z, a in enumerate(actions):
            allowed = {x['stream'] for x in before[z]['sessions']}
            if any(type(i) is not int or i not in allowed for i in a.send) or len(set(a.send)) != len(a.send):
                raise ValueError('messages may refer only to distinct local live sessions')
        requested = [a.response for a in actions]
        executed = list(requested)
        priority = [(self.tick + j) % 4 for j in range(4)]
        high = [z for z in priority if requested[z] in HIGH]
        for z in high[self.cfg.k:]:
            executed[z] = 0
        self.counts['high_requests'] += len(high)
        self.counts['high_denials'] += max(0, len(high) - self.cfg.k)
        next_inbox = [[] for _ in ZONES]
        sent = 0
        if self.cfg.messages:
            for z, a in enumerate(actions):
                for i in a.send:
                    next_inbox[(z + 1) % 4].append((i, z))
                    sent += 1
        tick_cost = sum(self.cfg.high_cost if a in HIGH else self.cfg.low_cost if a else 0 for a in executed)
        tick_cost += sent * self.cfg.message_cost
        self.cost += tick_cost
        self.counts['messages'] += sent
        used = set()
        rows = []
        # Rotating stable stream-ID ordering removes the input-list ordering advantage.
        live = sorted((i for i,s in enumerate(self.streams) if s['status'] in ('active','collecting')), key=lambda i:self.runs[i]['id'])
        if live:
            n = self.tick % len(live)
            live = live[n:] + live[:n]
        for i in live:
            s = self.streams[i]
            z, attempt = self.location(s), self.ready(i)
            collecting = s['status'] == 'collecting'
            command = self.runs[i]['commands'][s['index']]
            action = executed[z]
            engaged = not s['exposed'] and self.uniform(i,'engage') < self.cfg.engage[action]
            row = dict(tick=self.tick, run=self.runs[i]['id'], command_index=s['index'], zone=ZONES[z],
                       proposed=requested[z], executed=action, engaged=engaged, mission_attempt=attempt,
                       in_decoy=s['decoy'] is not None, redirect=None, goal_reached=False,
                       post_containment=collecting, isolated_before=s['isolated'])
            if engaged:
                s['engaged'] += 1
                s['depth'].update(command['labels'])
                if self.uniform(i,'exposure') < self.cfg.exposure:
                    s['exposed'] = True
            if collecting:
                s['post_commands'] += 1
                s['post_engaged'] += int(engaged)
                if engaged:
                    s['post_depth'].update(command['labels'])
                if s['exposed']:
                    s['status'] = 'contained'
            elif s['decoy'] is not None:
                s['hits'] += int(engaged)
                s['ttl'] -= 1
                if s['hits'] >= self.cfg.containment_hits:
                    s['isolated'] = True
                    s['status'] = 'collecting' if self.cfg.safe_collection and not s['exposed'] else 'contained'
                elif s['ttl'] == 0:
                    s['decoy'], s['hits'] = None, 0
            elif engaged and action in LURE and not s['exposed'] and self.cfg.handoffs and s['index']+1 < len(self.runs[i]['commands']):
                partner = (z+1) % 4
                if executed[partner] in HIGH and partner not in used:
                    used.add(partner)
                    s.update(decoy=partner, ttl=self.cfg.decoy_commands, hits=0)
                    s['handoffs'] += 1
                    self.counts['handoffs'] += 1
                    row['redirect'] = ZONES[partner]
                elif executed[partner] in HIGH:
                    self.counts['capacity_blocks'] += 1
                else:
                    self.counts['unavailable_partners'] += 1
            if not s['isolated'] and attempt and not engaged:
                s['stage'] += 1
                if s['stage'] == 4:
                    s['status'] = 'compromised'
                    row['goal_reached'] = True
            self.history[z].append(tuple(command['labels']))
            s['index'] += 1
            self.counts['processed_commands'] += 1
            if s['index'] == len(self.runs[i]['commands']):
                if s['isolated']:
                    s['status'] = 'contained'
                elif s['status'] == 'active':
                    s['status'] = 'unresolved'
            if s['isolated'] and (s['decoy'] is None or row['goal_reached'] or s['stage'] >= 4):
                raise AssertionError('isolated session escaped into production')
            row['status'] = s['status']
            rows.append(row)
        self.inbox = [tuple(x) for x in next_inbox]
        self.last = executed
        self.tick += 1
        reward = sum(r['engaged'] for r in rows) - tick_cost - 5*sum(r['goal_reached'] for r in rows)
        self.events.extend(rows)
        return self.observe(), reward, self.done, dict(rows=rows, executed=executed, cost=tick_cost)

    def summary(self):
        if not self.done:
            raise RuntimeError('finish all missions before reporting')
        n = len(self.streams)
        engaged = sum(s['engaged'] for s in self.streams)
        return dict(E1=engaged/n, depth=sum(len(s['depth']) for s in self.streams)/n,
                    pre_E1=sum(s['engaged']-s['post_engaged'] for s in self.streams)/n,
                    post_E1=sum(s['post_engaged'] for s in self.streams)/n,
                    post_commands=sum(s['post_commands'] for s in self.streams)/n,
                    post_unique_depth=sum(len(s['post_depth']) for s in self.streams)/n,
                    synthetic_P1=sum(s['status']=='contained' for s in self.streams)/n,
                    compromise=sum(s['status']=='compromised' for s in self.streams)/n,
                    unresolved=sum(s['status']=='unresolved' for s in self.streams)/n,
                    exposed=sum(s['exposed'] for s in self.streams)/n,
                    cost_per_bundle=self.cost, cost_per_engaged=self.cost/engaged if engaged else None,
                    engaged_total=engaged, streams=n, ticks=self.tick, **self.counts)


def rule(observation, mode, tick):
    """Past/current local alerts only. Peer requests have one-tick latency."""
    if mode not in ('independent_local', 'coordinated_messages', 'independent_patrol'):
        raise ValueError(mode)
    sessions = observation['sessions']
    send = tuple(s['stream'] for s in sessions if s['mission_attempt'] and not s['decoy'])
    if any(s['decoy'] and not s['isolated'] for s in sessions):
        response = 2
    elif mode == 'coordinated_messages' and observation['inbox']:
        response = 2
    elif any(s['mission_attempt'] for s in sessions):
        response = 4
    elif mode == 'independent_patrol' and observation['zone'] == tick % 4:
        response = 2
    else:
        response = 1 if sessions else 0
    return Action(response, send if mode == 'coordinated_messages' else ())


def episode(runs, seed, config, mode):
    env = Mission(runs,seed,config)
    while not env.done:
        obs = env.observe()
        env.step([rule(o,mode,env.tick) for o in obs])
    return env.summary(), env.events
