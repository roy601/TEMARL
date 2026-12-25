"""CasinoLimit mission v1.2: pooled decoy redirect and time-based hardening (development, 2026-12-25).

Changes against v1.1 (kept unchanged in ../casinolimit_mission_v1_1/) are listed in CHANGES.md. In short:
  * no receiver handshake: an engaged lure diverts the attacker into a shared pool of K high-interaction decoy
    hosts (SDN / firewall redirection to a honeynet), if a slot is free; otherwise it is a dead end;
  * the pool serves every command (full emulation) and costs 0.5 per occupied slot per tick; an attacker stays
    in it until it detects the deception (exposure) or its recording ends;
  * the target is hardened after `harden_minutes` of RECORDED attacker time spent in the pool;
  * agents see the number of free pool slots (orchestrator status) and their own zone's past commands;
    no messages;
  * an optional `scorer(run_id, index)` adds a per-session anticipation score computed only from that
    session's past commands (a SIEM-side predictor); scorers that use the future are references only.
Production responses, engagement, exposure, costs, targets and breaches are v1.1's (CasinoLimit world).
Standard library only. Draws are keyed by (seed, run, command index, channel): common random numbers.
"""
from dataclasses import dataclass
import hashlib
import json
import math
import statistics
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAYOFF_PATH = HERE / 'payoff_cl.json'
MACHINES = ('start', 'bastion', 'meet', 'intranet')
RESPONSES = ('null_response', 'decoy_network_resource', 'decoy_environment', 'decoy_credential',
             'decoy_file', 'decoy_persona')
LURE = (3, 4)
COSTS = (0.0, 0.1, 0.5, 0.1, 0.1, 0.5)
ALERT_TACTICS = frozenset({'Lateral Movement', 'Initial Access'})
OBS_KEYS = frozenset({'zone', 'sessions', 'recent', 'history', 'last_executed', 'pool_free', 'tick'})


def _load_payoff():
    d = json.loads(PAYOFF_PATH.read_text(encoding='utf-8'))
    if d['actions'] != list(RESPONSES):
        raise ValueError('payoff_cl.json does not match the response list')
    return {t: tuple(r) for t, r in zip(d['labels'], d['payoff'])}, dict(d['tactics'])


PAYOFF, TACTIC = _load_payoff()


@lru_cache(maxsize=8192)
def _rho(labels,action):
    return max(PAYOFF[t][action] for t in labels) if labels else 0.0


def rho(labels, action):
    return _rho(tuple(labels),action)


@lru_cache(maxsize=8192)
def _rho_full(labels):
    """A high-interaction decoy host answers any command with its best decoy."""
    return max(rho(labels, a) for a in range(1, 6))


def rho_full(labels):
    return _rho_full(tuple(labels))


@lru_cache(maxsize=524288)
def keyed_draw(seed,run_id,index,channel):
    key=json.dumps([seed,run_id,index,channel])
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8],'big')/2**64


def target_of(machines):
    """(index, machine) of the attacker's last first-arrival at a machine, or (None, None)."""
    seen, last = set(), (None, None)
    for i, m in enumerate(machines):
        if m not in seen and i > 0:
            last = (i, m)
        seen.add(m)
    return last


def durations(times):
    """Elapsed seconds before each command. Missing intervals receive zero credit.

    A diversion after command j enters the pool at timestamp j. A session still pooled
    before command j+1 has earned time[j+1]-time[j]. No future interval is credited.
    """
    out = []
    for i, t in enumerate(times):
        prev = times[i-1] if i else None
        if t is not None and not math.isfinite(t):
            raise ValueError('nonfinite command timestamp')
        if prev is not None and t is not None and t < prev:
            raise ValueError('command timestamps must be nondecreasing')
        out.append(t-prev if prev is not None and t is not None else 0.0)
    return out


def arrival_within(machines, i, h):
    """True if one of commands i .. i+h-1 runs on a machine not used by commands 0 .. i-1 (the label the
    anticipation predictors learn; i >= 1)."""
    seen = set(machines[:i])
    return any(m not in seen for m in machines[i:i + h])


@dataclass(frozen=True)
class Config:
    k: int = 1                     # pooled high-interaction decoy slots
    beta: float = 0.2              # exposure: beta (1 - rho) per engaged command; beta per dead end; in the pool per command
    harden_minutes: float = 30.0   # recorded pool time that hardens the target; 0 = never
    pool_cost: float = 0.5         # per occupied slot per tick
    redirects: bool = True
    release_on_harden: bool = False   # sensitivity: free the slot once the target is hardened

    def __post_init__(self):
        if type(self.k) is not int or not 0 <= self.k <= 3:
            raise ValueError('k must be an integer in [0, 3]')
        if not (math.isfinite(self.beta) and 0 <= self.beta <= 1):
            raise ValueError('beta in [0, 1]')
        if not (math.isfinite(self.harden_minutes) and self.harden_minutes >= 0):
            raise ValueError('harden_minutes >= 0')
        if not (math.isfinite(self.pool_cost) and self.pool_cost >= 0):
            raise ValueError('pool_cost >= 0')


class Mission:
    def __init__(self, runs, seed=0, config=Config(), scorer=None):
        if not runs or len({r['id'] for r in runs}) != len(runs):
            raise ValueError('distinct nonempty runs required')
        for r in runs:
            if len(r['commands']) < 8:
                raise ValueError('missions need at least eight recorded commands')
            if any(c['machine'] not in MACHINES or not all(t in PAYOFF for t in c['labels']) for c in r['commands']):
                raise ValueError('unknown machine or technique')
        self.cfg, self.seed, self.tick, self.scorer = config, seed, 0, scorer
        self.runs = tuple(runs)
        self.targets = [target_of([c['machine'] for c in r['commands']]) for r in runs]
        self.dt = [durations([c.get('time') for c in r['commands']]) for r in runs]
        self.streams = [dict(index=0, active=True, pooled=False, burned=False, breached=False, hardened=False,
                             dwell=0.0, diverted=False, diverts=0, escapes=0, engaged=0, engaged_pool=0, depth=set(),
                             last_zone=None) for _ in runs]
        self.pool = []
        self.history = [[] for _ in MACHINES]
        self.recent = [() for _ in MACHINES]
        self.last = [0] * 4
        self.cost = 0.0
        self.counts = dict(diverts=0, dead_ends=0, slot_conflicts=0, lure_attempts=0, pool_commands=0,
                           processed_commands=0, exposures=0, releases=0)
        self.events = []

    @property
    def done(self):
        return not any(s['active'] for s in self.streams)

    def uniform(self, i, channel):
        return keyed_draw(self.seed,self.runs[i]['id'],self.streams[i]['index'],channel)

    def observe(self):
        free = self.cfg.k - len(self.pool)
        out = []
        for z in range(4):
            ses = []
            for i, s in enumerate(self.streams):
                if s['active'] and not s['pooled'] and s['last_zone'] == z:
                    score = self.scorer(self.runs[i]['id'], s['index']) if self.scorer else None
                    ses.append(dict(stream=i, score=score, last=self.runs[i]['commands'][s['index'] - 1]['labels']))
            out.append(dict(zone=z, sessions=tuple(ses), recent=self.recent[z], history=tuple(self.history[z][-16:]),
                            last_executed=self.last[z], pool_free=free, tick=self.tick))
        return tuple(out)

    def step(self, actions):
        if self.done:
            raise RuntimeError('episode finished')
        actions = tuple(actions)
        if len(actions) != 4 or any(type(a) is not int or not 0 <= a < 6 for a in actions):
            raise ValueError('four responses in 0..5 required')
        cfg = self.cfg
        # Advance per-session elapsed time before processing this command's events.
        # Hardening earned in the preceding interval remains valid on an exposure now.
        elapsed, hardened_now, released_now = {}, set(), set()
        for i, s in enumerate(self.streams):
            if not (s['active'] and s['pooled']):
                continue
            elapsed[i] = self.dt[i][s['index']]
            s['dwell'] += elapsed[i]
            if cfg.harden_minutes > 0 and not s['hardened'] and s['dwell'] >= 60.0*cfg.harden_minutes:
                s['hardened'] = True
                hardened_now.add(i)
                if cfg.release_on_harden:
                    s['pooled'] = False
                    self.pool.remove(i)
                    self.counts['releases'] += 1
                    released_now.add(i)
        tick_cost = sum(COSTS[a] for a in actions) + cfg.pool_cost * len(self.pool)
        self.cost += tick_cost
        free = cfg.k - len(self.pool)
        recent = [[] for _ in MACHINES]
        rows = []
        live = sorted((i for i, s in enumerate(self.streams) if s['active']), key=lambda i: self.runs[i]['id'])
        if live:
            n = self.tick % len(live)
            live = live[n:] + live[:n]
        for i in live:
            s, run = self.streams[i], self.runs[i]
            t = s['index']
            cmd = run['commands'][t]
            labels = cmd['labels']
            row = dict(tick=self.tick, run=run['id'], index=t, pooled=s['pooled'], engaged=False, exposed=False,
                       diverted=False, breach=False, escape=False, elapsed_pool_seconds=elapsed.get(i,0.0),
                       hardened_now=i in hardened_now, released=i in released_now)
            if s['pooled']:
                p = rho_full(labels)
                engaged = not s['burned'] and self.uniform(i, 'engage') < p
                exposed = not s['burned'] and self.uniform(i, 'burn') < cfg.beta * (1.0 - p)
                self.counts['pool_commands'] += 1
                if engaged:
                    s['engaged'] += 1
                    s['engaged_pool'] += 1
                    s['depth'].update(labels)
                if exposed:                                   # detected: back to its recorded path, burned
                    s['burned'], s['pooled'] = True, False
                    s['escapes'] += 1
                    self.pool.remove(i)
                    row['escape'] = True
                s['last_zone'] = None
                row.update(zone='pool', executed=None)
            else:
                z = MACHINES.index(cmd['machine'])
                d = actions[z]
                p = rho(labels, d)
                engaged = not s['burned'] and self.uniform(i, 'engage') < p
                exposed = engaged and self.uniform(i, 'burn') < cfg.beta * (1.0 - p)
                if engaged:
                    s['engaged'] += 1
                    s['depth'].update(labels)
                if d in LURE:
                    self.counts['lure_attempts'] += 1
                tm = self.targets[i][1]
                if tm is not None and cmd['machine'] == tm and not engaged and not s['hardened']:
                    s['breached'], s['active'], row['breach'] = True, False, True
                elif engaged and d in LURE and cfg.redirects and not exposed and t + 1 < len(run['commands']):
                    if free > 0:
                        free -= 1
                        self.pool.append(i)
                        s['pooled'] = s['diverted'] = True
                        s['diverts'] += 1
                        self.counts['diverts'] += 1
                        row['diverted'] = True
                    else:                                     # no free decoy host: dead end
                        self.counts['dead_ends'] += 1
                        self.counts['slot_conflicts'] += int(cfg.k > 0)
                        if self.uniform(i, 'dead') < cfg.beta:
                            exposed = True
                    if exposed:
                        s['burned'] = True
                elif exposed:
                    s['burned'] = True
                self.history[z].append(tuple(labels))
                recent[z].append(tuple(labels))
                s['last_zone'] = None if s['pooled'] else z
                row.update(zone=MACHINES[z], executed=d)
            row['engaged'], row['exposed'] = engaged, exposed
            self.counts['exposures'] += int(exposed)
            s['index'] += 1
            self.counts['processed_commands'] += 1
            if s['active'] and s['index'] == len(run['commands']):
                s['active'] = False
                if s['pooled']:
                    s['pooled'] = False
                    self.pool.remove(i)
            rows.append(row)
        self.recent = [tuple(x) for x in recent]
        self.last = list(actions)
        self.tick += 1
        self.events.extend(rows)
        return self.observe(), self.done, dict(rows=rows, cost=tick_cost)

    def summary(self):
        if not self.done:
            raise RuntimeError('finish all streams before reporting')
        S, n = self.streams, len(self.streams)
        elig = [i for i in range(n) if self.targets[i][1] is not None]
        engaged = sum(s['engaged'] for s in S)
        return dict(E1=engaged / n, E1_pool=sum(s['engaged_pool'] for s in S) / n,
                    depth=sum(len(s['depth']) for s in S) / n, eligible=len(elig),
                    protected=sum(not S[i]['breached'] for i in elig), hardened=sum(S[i]['hardened'] for i in elig),
                    diverted=sum(S[i]['diverted'] for i in elig), exposed=sum(s['burned'] for s in S) / n,
                    escapes=sum(s['escapes'] for s in S), cost_per_bundle=self.cost, engaged_total=engaged,
                      streams=n, ticks=self.tick,
                      attackers=[dict(run=r['id'],eligible=int(i in elig),
                                      protected=int(i in elig and not S[i]['breached'])) for i,r in enumerate(self.runs)],
                      **self.counts)


# ── reference policies: when to lure (divert), given a per-session score ───────────────────────────────────
def _best_lure(labels):
    return max(LURE, key=lambda a: (rho(labels, a), -a)) if labels else LURE[0]


def _top(obs):
    """(score, labels) of the zone's highest-scoring observed session, or None."""
    ses = [x for x in obs['sessions'] if x['score'] is not None]
    if not ses:
        return None
    best = max(ses, key=lambda x: (x['score'], -x['stream']))
    return best['score'], best['last']


def independent(obs_all, thr, idle=0):
    """Each zone alone: lure when one of its sessions scores >= thr and the orchestrator shows a free slot;
    otherwise the cheap decoy (1) if it has sessions, `idle` if it has none."""
    out = []
    for o in obs_all:
        top = _top(o)
        if not o['sessions']:
            out.append(idle)
        elif o['pool_free'] > 0 and top is not None and top[0] >= thr:
            out.append(_best_lure(top[1]))
        else:
            out.append(1)
    return out


def centralized(obs_all, thr, idle=0):
    """One controller: at most `pool_free` lures per tick, to the highest-scoring zones (ties: rotating zone order)."""
    out = [idle if not o['sessions'] else 1 for o in obs_all]
    free = obs_all[0]['pool_free']
    tick = obs_all[0]['tick']
    cand = []
    for o in obs_all:
        top = _top(o)
        if top is not None and top[0] >= thr:
            cand.append((top[0], -((o['zone'] - tick) % 4), o['zone'], top[1]))
    for _, _, z, labels in sorted(cand, reverse=True)[:max(free, 0)]:
        out[z] = _best_lure(labels)
    return out


def best_fixed(obs_all, thr=None, idle=None):
    return [1] * 4


def null_policy(obs_all, thr=None, idle=None):
    return [0] * 4


STRUCTURES = dict(independent=independent, centralized=centralized, best_fixed=best_fixed, null_policy=null_policy)


def episode(runs, seed, config, structure, thr=None, scorer=None, idle=0):
    env = Mission(runs, seed, config, scorer)
    fn = STRUCTURES[structure]
    while not env.done:
        env.step(fn(env.observe(), thr, idle))
    return env.summary(), env.events


# ── session scorers (past-only, except the oracle reference) ─────────────────────────────────────────────────
def tactic_scorer(runs):
    """1 if the session's previous command used a host-moving tactic, else 0."""
    by = {r['id']: r for r in runs}

    def f(run_id, index):
        if index == 0:
            return 0.0
        return float(any(TACTIC[t] in ALERT_TACTICS for t in by[run_id]['commands'][index - 1]['labels']))
    return f


def random_scorer(seed):
    def f(run_id, index):
        return keyed_draw(seed,run_id,index,'random_score')
    return f


def oracle_scorer(runs, h=5):
    """REFERENCE ONLY: uses the future (whether a new machine follows within h commands)."""
    by = {r['id']: [c['machine'] for c in r['commands']] for r in runs}

    def f(run_id, index):
        return float(index > 0 and arrival_within(by[run_id], index, h))
    return f


def ever_scorer(runs):
    """REFERENCE ONLY: uses the future (whether the session will ever reach a machine it has not used yet)."""
    by = {r['id']: [c['machine'] for c in r['commands']] for r in runs}

    def f(run_id, index):
        return float(index > 0 and arrival_within(by[run_id], index, len(by[run_id])))
    return f


def table_scorer(table):
    """Precomputed predictor scores: table[run_id][index] (index 0 .. L-1)."""
    def f(run_id, index):
        return table[run_id][index]
    return f
