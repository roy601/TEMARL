"""Rule policies for the version-3 audit. All rules receive the same actions, including every service profile.

Information boundary (identical to the learners' actors): agent i reads only its own row of `e.local()` (own zone,
labels and request classes it handled LAST tick, its last executed action/profile, engagement, warning flag,
trap/collection occupancy, clock, endpoint lease fields), its own endpoint packets `e.endpoint(i)` and its own past
command log `e.logs[i]`. Bigram statistics come from the fold's TRAINING runs only. No rule reads a target, another
agent's state, the current or a future command, its request class, a payoff or a random draw.
"""
import numpy as np
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'camlds_coordination_v2'))
import world_v3 as W                                   # noqa: E402
import services as SV                                  # noqa: E402
import rules_v2 as R2                                  # noqa: E402  (v2 rules, read-only import)
from world_v2 import NEED, TRAP, COLLECT, E            # noqa: E402

A = 4
PX0 = W.D_DIAG                                         # start of the profile extension in a local row
DEFAULT_COLLECTOR = 'user'                             # declared: persona primary, as the parent collector


def classes_of(row):
    seen = row[PX0 + W.P:PX0 + W.P + W.NCLS]
    return [c for j, c in enumerate(SV.CLASSES) if seen[j] > 0 and c != 'unknown']


def current_profile(row):
    if len(row) <= PX0:
        return None
    hot = np.flatnonzero(row[PX0:PX0 + W.P])
    return SV.PROFILES[int(hot[0])] if len(hot) else None


def adaptive_profile(cat, row, default):
    """Profile that supports most request classes handled last tick; keep the current one on a tie."""
    seen = classes_of(row)
    if not seen:
        return current_profile(row) or default
    cover = {p: sum(SV.supports(cat, p, c) for c in seen) for p in SV.PROFILES}
    best = max(cover.values())
    cur = current_profile(row)
    if cur is not None and cover[cur] == best:
        return cur
    return next(p for p in SV.PROFILES if cover[p] == best)


def action_of(profile):
    return SV.BASE_ACTIONS + SV.PROFILES.index(profile)


class LocalProfile:
    """Local control with the bounded service: host a profile while an attacker is in my zone, else `fallback`.
    trigger 'seen': I handled a command last tick; 'visited': my own log is non-empty (sticky)."""
    local_only = True

    def __init__(self, choice, trigger='seen', fallback=4):
        assert choice in SV.PROFILES + ('adaptive',) and trigger in ('seen', 'visited')
        self.choice, self.trigger, self.fallback = choice, trigger, int(fallback)
        self.name = f'local_profile:{choice}' + (':visited' if trigger == 'visited' else '')

    def __call__(self, e):
        if not e.profiles:
            raise RuntimeError(self.name + ' needs a world with profiles')
        x = e.local(); out = []
        for i in range(A):
            row = x[i]
            on = row[E.O_SIGHTED] > 0 if self.trigger == 'seen' else bool(e.logs[i])
            if not on:
                out.append(self.fallback); continue
            p = adaptive_profile(e.v3.profiles, row, DEFAULT_COLLECTOR) if self.choice == 'adaptive' else self.choice
            out.append(action_of(p))
        return np.asarray(out, np.int64)


class Coordinated:
    """v2 corrected coordinated protocol with a choice of collector service.
    collector: 'predict' (v2 default: prepare high_persona, then answer with the predictor's best single response),
    'persona' (fixed high_persona), 'profile:<name>' or 'profile:adaptive' (bounded multi-service collector; adaptive
    switches only when its profile covers none of the hosted session's last request classes).
    Production: 'lure_file' or 'predict'; a source lures only while it holds an ACK lease. With collector 'predict' or
    'persona' the actions are exactly those of rules_v2.Coordinated (checked in test_v3)."""
    local_only = False

    def __init__(self, predictor, prod='lure_file', collector='predict', prepare='warning', direct=False):
        assert prod in ('lure_file', 'predict') and prepare in ('warning', 'always')
        assert collector in ('persona', 'predict') or collector.startswith('profile:')
        self.p, self.prod, self.collector, self.prepare, self.direct = predictor, prod, collector, prepare, direct
        base = 'lure_file' if prod == 'lure_file' else predictor.name
        tag = {'predict': '', 'persona': '+persona_collector'}.get(collector, '+' + collector)
        self.always = (1, 3) if direct else (3,)          # receivers kept ready by the timing control (v2 map)
        self.name = 'coord:' + base + tag + ('' if prepare == 'warning' else '+always_ready')

    def serve(self, e, row, best, hosting):
        if self.collector == 'persona':
            return 5
        if self.collector == 'predict':
            return best if hosting else 5
        choice = self.collector.split(':', 1)[1]
        if choice != 'adaptive':
            return action_of(choice)
        cur = current_profile(row)
        if not hosting or cur is None:
            return action_of(cur or DEFAULT_COLLECTOR)
        seen = classes_of(row)
        if seen and not any(SV.supports(e.v3.profiles, cur, c) for c in seen):
            return action_of(adaptive_profile(e.v3.profiles, row, DEFAULT_COLLECTOR))
        return action_of(cur)

    def __call__(self, e):
        if self.collector.startswith('profile:') and not e.profiles:
            raise RuntimeError(self.name + ' needs a world with profiles')
        x = e.local(); out = []
        for i in range(A):
            row = x[i]; lab = R2.labels_of(row)
            best = self.p.best(lab)
            lure = self.p.best(lab, (3, 4), default=4)
            packets = e.endpoint(i)
            outgoing = [p for p in packets if p['source'] == i]
            incoming = [p for p in packets if p['dest'] == i]
            if row[E.O_LOAD] > 0:                                   # hosting a collection session
                op = self.serve(e, row, best, True)
            elif incoming:                                          # reserved receiver (world enforces its service)
                role = int(incoming[0]['role'])
                op = self.serve(e, row, best, False) if role == 2 else NEED[role]
            elif self.prepare == 'always' and i in (1, 3):           # v2 map: direct {1,3: collector}, else {1: 2, 3: collector}
                op = self.serve(e, row, best, False) if i in self.always else 2
            elif row[E.O_WIRED] > .75 and i in COLLECT:              # collection warning -> prepare the collector
                op = self.serve(e, row, best, False)
            elif row[E.O_WIRED] > 0 and i in TRAP:                   # trap warning -> prepare high_environment
                op = 2
            elif row[E.O_MYCOMP] > 0:                                # owns a live trap: lure on to the collector
                op = lure if any(int(p['role']) == 2 for p in outgoing) else best
            elif outgoing:                                           # production source holding an ACK lease
                op = lure
            else:
                op = 4 if self.prod == 'lure_file' else best
            out.append(op)
        return np.asarray(out, np.int64)


def build(name, scorer, sequences, direct=False):
    """Policy factory. `sequences`: the fold's training-run command label sequences (bigram statistics)."""
    greedy = R2.Greedy(scorer)
    bigram = R2.Bigram(scorer, sequences) if sequences is not None else None
    if name.startswith('fixed_'):
        return R2.Fixed(name.split('_')[1])
    if name.startswith('local_profile:'):
        parts = name.split(':')
        return LocalProfile(parts[1], 'visited' if parts[-1] == 'visited' else 'seen')
    table = {
        'local_greedy': lambda: R2.Local(greedy),
        'local_bigram': lambda: R2.Local(bigram),
        'protocol': lambda: R2.Protocol(),
    }
    if name in table:
        policy = table[name]()
    elif name.startswith('coord:'):
        body = name[len('coord:'):].split('+')
        prod = 'lure_file' if body[0] == 'lure_file' else 'predict'
        pred = bigram if body[0] == 'bigram' else greedy
        collector, prepare = 'predict', 'warning'
        for part in body[1:]:
            if part == 'always_ready':
                prepare = 'always'
            elif part == 'persona_collector':
                collector = 'persona'
            elif part.startswith('profile:'):
                collector = part
            else:
                raise ValueError(name)
        policy = Coordinated(pred, prod, collector, prepare, direct)
    else:
        raise ValueError(name)
    if policy.name != name:
        raise RuntimeError(f'policy name mismatch {policy.name} != {name}')
    return policy
