"""Rule policies for the Stage 3 no-training audit.

Information boundary (same as both learners' actors): each agent reads only its own local row from
`e.local()` (own zone id, labels observed last tick, last executed response, engagement, warning flag,
trap/collection occupancy, clock) and its own endpoint packets `e.endpoint(i)` (lease role/direction/TTL).
No rule reads a hidden target, another zone's state, the current or a future command, or a random draw.
`Bigram` additionally uses next-command statistics fitted on the fold's TRAINING runs only (what a learned
history model could know). test_world_v2.py checks the boundary by perturbing hidden state.
"""
from collections import Counter, defaultdict
import numpy as np
from world_v2 import NEED, TRAP, COLLECT, E
import run_ack                                     # parent ACK protocol, read-only import

A = 4
RESPONSES = (1, 2, 3, 4, 5)
_SCORE = {}


def score(scorer, lab, a):
    key = (lab, a)
    if key not in _SCORE:
        _SCORE[key] = float(scorer.response_score(lab, a))
    return _SCORE[key]


def labels_of(row):
    return tuple(int(j) for j in np.flatnonzero(row[E.O_TECH:E.O_TECH + E.NT]))


class Greedy:
    """Best response for the labels seen last tick (a repeat-last-command predictor). Default low_network."""
    name = 'greedy'

    def __init__(self, scorer):
        self.sc = scorer

    def expected(self, lab, a):
        return score(self.sc, lab, a)

    def best(self, lab, choices=RESPONSES, default=1):
        if not lab:
            return default
        return max(choices, key=lambda a: (self.expected(lab, a), -a))


class Bigram(Greedy):
    """Best response for the next command predicted from the last observed label set (training runs only)."""
    name = 'bigram'

    def __init__(self, scorer, sequences):
        super().__init__(scorer)
        nxt, marginal = defaultdict(Counter), Counter()
        for seq in sequences:
            seq = [tuple(sorted(int(j) for j in c)) for c in seq]
            for a, b in zip(seq, seq[1:]):
                nxt[a][b] += 1
            marginal.update(seq)
        norm = lambda c: tuple((k, v / sum(c.values())) for k, v in sorted(c.items()))
        self.next = {k: norm(v) for k, v in nxt.items()}
        self.marginal = norm(marginal)
        self.cache = {}

    def expected(self, lab, a):
        key = (lab, a)
        if key not in self.cache:
            dist = self.next.get(tuple(sorted(lab))) or self.marginal
            self.cache[key] = sum(p * score(self.sc, n, a) for n, p in dist)
        return self.cache[key]


class Fixed:
    def __init__(self, k):
        self.k = int(k); self.name = f'fixed_{k}'; self.local_only = True

    def __call__(self, e):
        return np.full(A, self.k, np.int64)


class Local:
    """Local control: every agent answers its own last labels with the predictor's best response."""
    def __init__(self, predictor):
        self.p = predictor; self.name = 'local_' + predictor.name; self.local_only = True

    def __call__(self, e):
        x = e.local()
        return np.asarray([self.p.best(labels_of(x[i])) for i in range(A)], np.int64)


class Protocol:
    """The parent's hand-written ACK protocol (role_network_ack/run_ack.py), unchanged."""
    name = 'protocol'; local_only = False

    def __call__(self, e):
        return np.asarray(run_ack.policy(e, 'protocol'), np.int64)


class Coordinated:
    """Corrected coordinated protocol. Production agents play `prod` and lure only while holding an ACK lease;
    receivers prepare the needed service when warned (or always, as a timing control); trap owners and
    collectors answer with the predictor's best response (or fixed high_persona for the collector control)."""
    local_only = False

    def __init__(self, predictor, prod='lure_file', trap='predict', collector='predict', prepare='warning',
                 direct=False):
        assert prod in ('lure_file', 'predict') and trap in ('predict', 'lure')
        assert collector in ('predict', 'persona') and prepare in ('warning', 'always')
        self.p, self.prod, self.trap, self.collector, self.prepare = predictor, prod, trap, collector, prepare
        # timing control: receivers keep their receiving service running without reading warnings
        self.always = {1: 5, 3: 5} if direct else {1: 2, 3: 5}
        base = 'lure_file' if prod == 'lure_file' else predictor.name
        self.name = 'coord:' + base + ('' if collector == 'predict' else '+persona_collector') + \
            ('' if trap == 'predict' else '+lure_trap') + ('' if prepare == 'warning' else '+always_ready')

    def __call__(self, e):
        x = e.local(); out = []
        for i in range(A):
            row = x[i]; lab = labels_of(row)
            best = self.p.best(lab)
            lure = self.p.best(lab, (3, 4), default=4)
            packets = e.endpoint(i)
            outgoing = [p for p in packets if p['source'] == i]
            incoming = [p for p in packets if p['dest'] == i]
            if row[E.O_LOAD] > 0:                                   # hosting a collection session
                op = 5 if self.collector == 'persona' else best
            elif incoming:                                          # reserved receiver (world enforces it too)
                op = NEED[int(incoming[0]['role'])]
            elif self.prepare == 'always' and i in self.always:
                op = self.always[i]
            elif row[E.O_WIRED] > .75 and i in COLLECT:              # collection warning -> prepare high_persona
                op = 5
            elif row[E.O_WIRED] > 0 and i in TRAP:                   # trap warning -> prepare high_environment
                op = 2
            elif row[E.O_MYCOMP] > 0:                                # owns a live trap
                op = lure if (self.trap == 'lure' or any(int(p['role']) == 2 for p in outgoing)) else best
            elif outgoing:                                           # production source holding an ACK lease
                op = lure
            else:
                op = 4 if self.prod == 'lure_file' else best
            out.append(op)
        return np.asarray(out, np.int64)


def build(name, scorer, sequences, direct=False):
    """Policy factory used by the audit and tests. `sequences`: training-run command label sequences."""
    greedy = Greedy(scorer)
    bigram = Bigram(scorer, sequences) if sequences is not None else None
    if name.startswith('fixed_'):
        return Fixed(name.split('_')[1])
    table = {
        'local_greedy': lambda: Local(greedy),
        'local_bigram': lambda: Local(bigram),
        'protocol': lambda: Protocol(),
        'coord:lure_file': lambda: Coordinated(greedy, 'lure_file', direct=direct),
        'coord:greedy': lambda: Coordinated(greedy, 'predict', direct=direct),
        'coord:bigram': lambda: Coordinated(bigram, 'predict', direct=direct),
        'coord:lure_file+persona_collector': lambda: Coordinated(greedy, 'lure_file', collector='persona', direct=direct),
        'coord:lure_file+lure_trap': lambda: Coordinated(greedy, 'lure_file', trap='lure', direct=direct),
        'coord:lure_file+always_ready': lambda: Coordinated(greedy, 'lure_file', prepare='always', direct=direct),
    }
    policy = table[name]()
    if policy.name != name:
        raise RuntimeError(f'policy name mismatch {policy.name} != {name}')
    return policy
