"""CasinoLimit mission v1.1: synthetic protection task on RECORDED machine movement.

Changes against v1.0 (casinolimit_mission/, kept unchanged) are listed in CHANGES.md. In short:
  * each command runs on its recorded CasinoLimit machine (start, bastion, meet, intranet);
  * each attacker's protected target is the deepest machine it actually reached in the recording
    (the machine of its last first-arrival); a breach is an unengaged production command there
    (the CAM-LDS P1 rule with goal_steps = 1);
  * no oracle mission sensor: agents see only past local commands, local decoy sessions, messages
    and their own last action;
  * engagement, exposure and action costs are the CasinoLimit world's (casinolimit_d1 payoff, beta 0.2,
    costs 0 / 0.1 / 0.5 / 0.1 / 0.1 / 0.5);
  * a contained attacker stays in the decoy (post-containment phase) until it detects the deception or
    its recording ends, so containment no longer removes engagement by construction.
Standard library only. Every random draw is keyed by (seed, run, command index, channel): common random
numbers across policies.
"""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAYOFF_PATH = HERE / 'payoff_cl.json'
MACHINES = ('start', 'bastion', 'meet', 'intranet')
ZONE_LABEL = {'start': 'DMZ', 'bastion': 'LAN', 'meet': 'User', 'intranet': 'Admin'}   # naming only
RESPONSES = ('null_response', 'decoy_network_resource', 'decoy_environment', 'decoy_credential',
             'decoy_file', 'decoy_persona')
HIGH = (2, 5)
LURE = (3, 4)
COSTS = (0.0, 0.1, 0.5, 0.1, 0.1, 0.5)          # the CasinoLimit world's action costs
ALERT_TACTICS = frozenset({'Lateral Movement', 'Initial Access'})   # tactics of moving to another host
OBS_KEYS = frozenset({'zone', 'sessions', 'recent', 'history', 'inbox', 'last_executed', 'sent_last'})


def _load_payoff():
    d = json.loads(PAYOFF_PATH.read_text(encoding='utf-8'))
    if d['actions'] != list(RESPONSES) or len(d['payoff']) != len(d['labels']):
        raise ValueError('payoff_cl.json does not match the response list')
    for row in d['payoff']:
        if len(row) != 6 or any(not 0 <= p <= 1 for p in row):
            raise ValueError('invalid payoff row')
    return {t: tuple(r) for t, r in zip(d['labels'], d['payoff'])}, dict(d['tactics'])


PAYOFF, TACTIC = _load_payoff()


def rho(labels, action):
    """Engagement probability of one command: max over its techniques (the CL world's primary rule)."""
    return max(PAYOFF[t][action] for t in labels) if labels else 0.0


def target_of(machines):
    """(index, machine) of the attacker's last first-arrival at a machine, or (None, None)."""
    seen, last = set(), (None, None)
    for i, m in enumerate(machines):
        if m not in seen and i > 0:
            last = (i, m)
        seen.add(m)
    return last


@dataclass(frozen=True)
class Config:
    k: int = 1                     # executed high responses per tick (2 and 5)
    beta: float = 0.2              # CL world: exposure on engagement with probability beta * (1 - rho)
    message_cost: float = 0.01
    decoy_commands: int = 3        # length of a decoy visit
    containment_hits: int = 2      # engagements during a visit that contain the attacker
    partner_capacity: int = 1      # new handoffs a receiving zone accepts per tick
    handoffs: bool = True
    messages: bool = True
    post_containment: bool = True  # False: containment ends the stream (v1.0 behaviour)
    decoy_idle_exposure: bool = True   # in a decoy, every command (engaged or not) risks exposure
    decoy_full_emulation: bool = True  # a high-interaction decoy host serves any command: best decoy's rho
    response_commands: int = 10        # attacker commands spent in decoys that give the defenders time to harden
                                       # the target (incident response); 0 = never hardened

    def __post_init__(self):
        if type(self.k) is not int or not 1 <= self.k <= 4:
            raise ValueError('k must be an integer in [1, 4]')
        for v in (self.beta, self.message_cost):
            if not math.isfinite(v) or v < 0:
                raise ValueError('invalid beta or message cost')
        if self.beta > 1:
            raise ValueError('beta must be at most 1')
        for v in (self.decoy_commands, self.containment_hits, self.partner_capacity):
            if type(v) is not int or v < 1:
                raise ValueError('invalid integer parameter')
        if type(self.response_commands) is not int or self.response_commands < 0:
            raise ValueError('invalid response_commands')
        if self.containment_hits > self.decoy_commands:
            raise ValueError('containment must be possible within one visit')


@dataclass(frozen=True)
class Action:
    response: int = 0
    send: tuple = ()               # zones (0-3) asked to prepare a high response next tick


class Mission:
    def __init__(self, runs, seed=0, config=Config()):
        if not runs or len({r['id'] for r in runs}) != len(runs):
            raise ValueError('distinct nonempty runs required')
        for r in runs:
            if len(r['commands']) < 8:
                raise ValueError('missions need at least eight recorded commands')
            if any(c['machine'] not in MACHINES or not all(t in PAYOFF for t in c['labels']) for c in r['commands']):
                raise ValueError('unknown machine or technique')
        self.cfg, self.seed, self.tick = config, seed, 0
        self.runs = tuple(runs)
        self.targets = [target_of([c['machine'] for c in r['commands']]) for r in runs]
        self.streams = [dict(index=0, active=True, decoy=None, mode=None, ttl=0, hits=0, burned=False,
                             breached=False, contained_ever=False, escaped=0, engaged=0, engaged_decoy=0,
                             depth=set(), handoffs=0, last_zone=None, decoy_time=0,
                             hardened=False) for _ in runs]
        self.inbox = [() for _ in MACHINES]
        self.history = [[] for _ in MACHINES]
        self.recent = [() for _ in MACHINES]
        self.last = [0] * 4
        self.sent_last = [False] * 4
        self.cost = 0.
        self.counts = dict(high_requests=0, high_denials=0, messages=0, handoffs=0, dead_ends=0,
                           partner_blocks=0, processed_commands=0, decoy_commands=0)
        self.events = []

    # ── observation: strictly past and local ────────────────────────────────────────────────────────
    @property
    def done(self):
        return not any(s['active'] for s in self.streams)

    def uniform(self, i, channel):
        key = json.dumps([self.seed, self.runs[i]['id'], self.streams[i]['index'], channel])
        return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], 'big') / 2 ** 64

    def observe(self):
        out = []
        for z in range(4):
            sessions = []
            for i, s in enumerate(self.streams):
                if not s['active']:
                    continue
                if s['decoy'] == z:      # the defenders put it there: known
                    sessions.append(dict(stream=i, decoy=True, contained=s['mode'] == 'contained'))
                elif s['decoy'] is None and s['last_zone'] == z:   # where its last command ran
                    sessions.append(dict(stream=i, decoy=False, contained=False))
            out.append(dict(zone=z, sessions=tuple(sessions), recent=self.recent[z],
                            history=tuple(self.history[z][-16:]), inbox=self.inbox[z],
                            last_executed=self.last[z], sent_last=self.sent_last[z]))
        return tuple(out)

    # ── one tick: every live stream runs its next recorded command ──────────────────────────────────
    def step(self, actions):
        if self.done:
            raise RuntimeError('episode finished')
        actions = tuple(actions)
        if len(actions) != 4 or any(not isinstance(a, Action) or type(a.response) is not int
                                    or not 0 <= a.response < 6 or not isinstance(a.send, tuple) for a in actions):
            raise ValueError('four valid actions required')
        for z, a in enumerate(actions):
            if any(type(t) is not int or not 0 <= t < 4 or t == z for t in a.send) or len(set(a.send)) != len(a.send):
                raise ValueError('messages go to distinct other zones')
        cfg = self.cfg
        requested = [a.response for a in actions]
        executed = list(requested)
        order = [(self.tick + j) % 4 for j in range(4)]
        high = [z for z in order if requested[z] in HIGH]
        for z in high[cfg.k:]:
            executed[z] = 0
        self.counts['high_requests'] += len(high)
        self.counts['high_denials'] += max(0, len(high) - cfg.k)
        next_inbox = [[] for _ in MACHINES]
        sent = 0
        if cfg.messages:
            for z, a in enumerate(actions):
                for t in a.send:
                    next_inbox[t].append(z)
                    sent += 1
        tick_cost = sum(COSTS[a] for a in executed) + sent * cfg.message_cost
        self.cost += tick_cost
        self.counts['messages'] += sent
        recent = [[] for _ in MACHINES]
        used = {}
        rows = []
        live = sorted((i for i, s in enumerate(self.streams) if s['active']), key=lambda i: self.runs[i]['id'])
        if live:
            n = self.tick % len(live)
            live = live[n:] + live[:n]
        for i in live:
            s, run = self.streams[i], self.runs[i]
            t = s['index']
            cmd = run['commands'][t]
            in_decoy = s['decoy'] is not None
            z = s['decoy'] if in_decoy else MACHINES.index(cmd['machine'])
            d = executed[z]
            if in_decoy and d in HIGH and cfg.decoy_full_emulation:
                p = max(rho(cmd['labels'], a) for a in range(1, 6))
            else:
                p = rho(cmd['labels'], d)
            engaged = (not s['burned']) and self.uniform(i, 'engage') < p
            exposed = False
            if not s['burned'] and (engaged or (in_decoy and cfg.decoy_idle_exposure)):
                exposed = self.uniform(i, 'burn') < cfg.beta * (1.0 - p)
            row = dict(tick=self.tick, run=run['id'], index=t, zone=MACHINES[z], in_decoy=in_decoy,
                       mode=s['mode'], executed=d, engaged=engaged, exposed=exposed, redirect=None, breach=False)
            if engaged:
                s['engaged'] += 1
                s['engaged_decoy'] += int(in_decoy)
                s['depth'].update(cmd['labels'])
            if in_decoy:
                self.counts['decoy_commands'] += 1
                s['decoy_time'] += 1
                if cfg.response_commands and s['decoy_time'] >= cfg.response_commands and not s['breached']:
                    s['hardened'] = True
                if exposed:                                  # detected the decoy: back to its recorded path
                    s['escaped'] += int(s['mode'] == 'contained')
                    s.update(decoy=None, mode=None, ttl=0, hits=0)
                    row['escape'] = True
                elif s['mode'] == 'visit':
                    s['hits'] += int(engaged)
                    s['ttl'] -= 1
                    if s['hits'] >= cfg.containment_hits:
                        s['mode'], s['contained_ever'] = 'contained', True
                        if not cfg.post_containment:
                            s['active'] = False
                    elif s['ttl'] == 0:
                        s.update(decoy=None, mode=None, hits=0)
            else:
                tgt_index, tgt_machine = self.targets[i]
                if tgt_machine is not None and cmd['machine'] == tgt_machine and not engaged and not s['hardened']:
                    s['breached'], s['active'], row['breach'] = True, False, True
                elif engaged and d in LURE and cfg.handoffs and not exposed and t + 1 < len(run['commands']):
                    partners = [w for w in range(4) if w != z and executed[w] in HIGH]
                    free = [w for w in partners if used.get(w, 0) < cfg.partner_capacity]
                    if free:
                        w = free[min(int(self.uniform(i, 'wire') * len(free)), len(free) - 1)]
                        used[w] = used.get(w, 0) + 1
                        s.update(decoy=w, mode='visit', ttl=cfg.decoy_commands, hits=0)
                        s['handoffs'] += 1
                        self.counts['handoffs'] += 1
                        row['redirect'] = MACHINES[w]
                    else:                                    # CL world dead end: exposure with probability beta
                        self.counts['dead_ends'] += 1
                        self.counts['partner_blocks'] += int(bool(partners))
                        if self.uniform(i, 'dead') < cfg.beta:
                            exposed = row['exposed'] = True
            if exposed:
                s['burned'] = True
            recent[z].append((tuple(cmd['labels']), in_decoy))
            self.history[z].append(tuple(cmd['labels']))
            s['last_zone'] = None if row.get('escape') else z      # after an escape its location is unknown
            s['index'] += 1
            self.counts['processed_commands'] += 1
            if s['active'] and s['index'] == len(run['commands']):
                s['active'] = False
            rows.append(row)
        self.inbox = [tuple(x) for x in next_inbox]
        self.recent = [tuple(x) for x in recent]
        self.last = executed
        self.sent_last = [bool(a.send) and cfg.messages for a in actions]
        self.tick += 1
        reward = sum(r['engaged'] for r in rows) - tick_cost - 5 * sum(r['breach'] for r in rows)
        self.events.extend(rows)
        return self.observe(), reward, self.done, dict(rows=rows, executed=executed, cost=tick_cost)

    def summary(self):
        if not self.done:
            raise RuntimeError('finish all streams before reporting')
        S, n = self.streams, len(self.streams)
        elig = [i for i in range(n) if self.targets[i][1] is not None]
        engaged = sum(s['engaged'] for s in S)
        return dict(E1=engaged / n, E1_decoy=sum(s['engaged_decoy'] for s in S) / n,
                    depth=sum(len(s['depth']) for s in S) / n,
                    eligible=len(elig), protected=sum(not S[i]['breached'] for i in elig),
                    contained=sum(S[i]['contained_ever'] for i in elig),
                    hardened=sum(S[i]['hardened'] for i in elig),
                    exposed=sum(s['burned'] for s in S) / n, escaped=sum(s['escaped'] for s in S),
                    cost_per_bundle=self.cost, engaged_total=engaged, streams=n, ticks=self.tick, **self.counts)


# ── reference rules (hand-written; no learning) ─────────────────────────────────────────────────────
def _best(labels, choices):
    return max(choices, key=lambda a: (rho(labels, a), -a)) if labels else choices[0]


def _alert(obs):
    """A production command here last tick used a host-moving tactic (observable, past only)."""
    return any(not dec and any(TACTIC[t] in ALERT_TACTICS for t in labels) for labels, dec in obs['recent'])


def _last_labels(obs, decoy=None):
    for labels, dec in reversed(obs['recent']):
        if decoy is None or dec == decoy:
            return labels
    return obs['history'][-1] if obs['history'] else ()


MODES = ('null_policy', 'best_fixed', 'independent_local', 'independent_patrol', 'coordinated_messages',
         'centralized_rule', 'oracle_reference')
PARTNER = (2, 2, 1, 1)     # convention for messages: start -> meet, bastion -> meet, meet -> bastion, intranet -> bastion


def _local(obs, tick, mode):
    """Decentralised rules: own zone's past observations (+ received requests for coordinated_messages)."""
    dec = [x for x in obs['sessions'] if x['decoy']]
    prod = [x for x in obs['sessions'] if not x['decoy']]
    z = obs['zone']
    if mode == 'null_policy':
        return Action(0)
    if mode == 'best_fixed':
        return Action(1)
    if dec:                                               # keep a lured / contained attacker engaged
        return Action(_best(_last_labels(obs, True), HIGH))
    if mode == 'independent_local':                       # no partner exists: never lure (dead end)
        if prod and _alert(obs):
            return Action(_best(_last_labels(obs, False), HIGH))
        return Action(1 if prod else 0)
    if mode == 'independent_patrol':                      # public schedule: zone tick % 4 prepares when idle
        if not prod and z == tick % 4:
            return Action(2)
        if prod and _alert(obs) and z != tick % 4:
            return Action(_best(_last_labels(obs, False), LURE))
        return Action(1 if prod else 0)
    # coordinated_messages: announce-then-act with a one-tick delayed request
    if obs['inbox'] and not prod:
        return Action(2)
    if prod and obs['sent_last']:
        return Action(_best(_last_labels(obs, False), LURE))
    if prod and _alert(obs):
        return Action(1, (PARTNER[z],))
    if obs['inbox']:
        return Action(2)
    return Action(1 if prod else 0)


def _central(obs_all, env, oracle):
    """One controller seeing all four local observations (past only), or, for the oracle reference,
    also whether each stream has yet to reach its target (future information: reference only)."""
    k = env.cfg.k
    acts = [0] * 4
    decoy_z = [z for z in range(4) if any(x['decoy'] for x in obs_all[z]['sessions'])]
    for z in decoy_z[:k]:
        acts[z] = _best(_last_labels(obs_all[z], True), HIGH)
    slots = k - min(len(decoy_z), k)
    for z in range(4):
        if z in decoy_z:
            continue
        prod = [x for x in obs_all[z]['sessions'] if not x['decoy']]
        if not prod:
            continue
        if oracle:                # future: the stream has a target it has not reached yet
            warn = any(env.targets[x['stream']][0] is not None and env.streams[x['stream']]['index'] < env.targets[x['stream']][0]
                       for x in prod)
        else:
            warn = _alert(obs_all[z])
        acts[z] = _best(_last_labels(obs_all[z], False), LURE) if warn else 1
    lurers = [z for z in range(4) if acts[z] in LURE]
    if lurers and slots > 0:
        idle = [z for z in range(4) if acts[z] == 0] or [z for z in range(4) if z not in lurers and z not in decoy_z]
        for z in idle[:min(slots, len(lurers))]:
            acts[z] = 2
    elif lurers:
        for z in lurers:          # no partner can be prepared: avoid the dead end
            acts[z] = 1
    return [Action(a) for a in acts]


def policy(env, obs_all, mode):
    if mode not in MODES:
        raise ValueError(mode)
    if mode in ('centralized_rule', 'oracle_reference'):
        return _central(obs_all, env, mode == 'oracle_reference')
    return [_local(o, env.tick, mode) for o in obs_all]


def episode(runs, seed, config, mode):
    env = Mission(runs, seed, config)
    while not env.done:
        env.step(policy(env, env.observe(), mode))
    return env.summary(), env.events
