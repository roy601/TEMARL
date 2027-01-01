"""ACK world adapter. Same local inputs for both learners, including endpoint feedback.

No sender technique payload; no arbitrary cross-zone observation or learned message channel.
The v1 GMU receives its original local vector. A zero-initialized head adds seven explicit
local operational fields. IPPO is independent learning with endpoint control-plane feedback.
"""
from dataclasses import replace
import numpy as np
from common import C, A, H, E, RuleBank
from ack_world import Network as Parent, WorldRules, Bank, LOCAL, D as BASE_D, GDIM

EXTRA = 7
D = BASE_D + EXTRA
CENTRAL = GDIM + A * EXTRA + D


class Network(Parent):
    def local(self):
        base = super().local()
        extra = np.zeros((A, EXTRA), np.float32)
        for i in range(A):
            for p in self.endpoint(i):
                role = int(p['role']) - 1
                ttl = min(1., max(0., (p['until'] - self.tick) / self.rules.ack_ttl))
                if p['source'] == i:
                    extra[i, role] = 1
                    extra[i, 4] = max(extra[i, 4], ttl)
                if p['dest'] == i:
                    extra[i, 2 + role] = 1
                    extra[i, 5] = max(extra[i, 5], ttl)
            extra[i, 6] = min(float(self.run[i]), 8.) / 8.
        return np.concatenate([base, extra], -1)

    def critic_inputs(self, central):
        x = self.local()
        if not central:
            return x.copy()
        g = np.r_[super().global_state(x[:, :BASE_D]), x[:, BASE_D:].ravel()]
        return np.stack([np.r_[g, row] for row in x]).astype(np.float32)


def environment(bank, condition='primary'):
    rules = WorldRules.default()
    if condition == 'failed_exposure_half':
        rules = replace(rules, failed_scale=.5)
    elif condition == 'slow_network':
        rules = replace(rules, edges_per_tick=1)
    elif condition not in ('primary', 'no_handoffs', 'no_packets'):
        raise ValueError(condition)
    return Network(bank, rules=rules, handoffs=condition != 'no_handoffs', messages=condition != 'no_packets')


def bank_of(model):
    return Bank(model) if model is not None else RuleBank()
