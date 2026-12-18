"""Partner tests for a trained policy (EEMARL v2 pilot, 2026-12-18). Evaluation-time interventions only.

In today's environment only one zone faces the attacker's command in a tick: the zone of the current command,
or the partner zone after a successful lure. The three other agents matter only as lure partners, through a
high response. Their responses also cost.

  Recorder       Changes nothing. It counts how often a non-zone agent gives a high response, both when the zone
                 agent gives a lure and when it does not (the coordination index), and per episode in how many
                 ticks a non-zone agent was high, and which agent.
  PartnerRemoved Every high response of a non-zone agent becomes ordinary.
  RandomTiming   Same number of partner-high ticks per episode as the Recorder saw for that episode, at random
                 ticks; all other non-zone high responses become ordinary. It keeps "how much" and breaks "when".

If normal > random timing >= partner removed, the partner's timing matters, not only its presence.
"""
import numpy as np

from eemarl.envs.env import E

HIGH = (2, 5)
LURE = (3, 4)
PARTNER_ACTION = 2


def zone_agent(env):
    z = env.pending if env.pending >= 0 else int(env.spec.positions[env.t])
    return E.ZONE_AGENT.get(z)


class Recorder:
    def __init__(self):
        self.lure_steps = self.lure_with_partner = 0
        self.other_steps = self.other_with_partner = 0
        self.ticks = {}                               # episode -> ticks with a non-zone high response
        self.agent_ticks = {}                         # episode -> agent-ticks (several non-zone agents high)
        self.agent_use = {}                           # episode -> per-agent count of non-zone high ticks

    def begin(self, k, env):
        self.ticks[k] = 0
        self.agent_ticks[k] = 0
        self.agent_use[k] = np.zeros(E.N_AGENTS, np.int64)

    def __call__(self, k, env, a):
        z = zone_agent(env)
        others = [i for i in range(E.N_AGENTS) if i != z and int(a[i]) in HIGH]
        if others:
            self.ticks[k] += 1
            self.agent_ticks[k] += len(others)
            for i in others:
                self.agent_use[k][i] += 1
        if z is not None and int(a[z]) in LURE:
            self.lure_steps += 1
            self.lure_with_partner += bool(others)
        elif z is not None:
            self.other_steps += 1
            self.other_with_partner += bool(others)
        return a

    def partner_of(self, k):
        u = self.agent_use.get(k)
        return int(np.argmax(u)) if u is not None and u.sum() > 0 else None

    def summary(self):
        f = lambda a, b: (a / b) if b else None
        return {"lure_steps": self.lure_steps, "partner_high_given_lure": f(self.lure_with_partner, self.lure_steps),
                "non_lure_steps": self.other_steps,
                "partner_high_given_no_lure": f(self.other_with_partner, self.other_steps),
                "partner_high_ticks_per_episode": float(np.mean(list(self.ticks.values()))) if self.ticks else None,
                "partner_high_agent_ticks_per_episode":
                    float(np.mean(list(self.agent_ticks.values()))) if self.agent_ticks else None}


def _strip_partners(env, a):
    z = zone_agent(env)
    a = np.array(a, copy=True)
    for i in range(E.N_AGENTS):
        if i != z and int(a[i]) in HIGH:
            a[i] = 0
    return a, z


class PartnerRemoved:
    def begin(self, k, env):
        pass

    def __call__(self, k, env, a):
        return _strip_partners(env, a)[0]


class RandomTiming:
    def __init__(self, recorder, seed):
        self.rec = recorder
        self.seed = int(seed)
        self.when = {}

    def begin(self, k, env):
        n = int(self.rec.ticks.get(k, 0))
        horizon = int(env.spec.horizon)
        rng = np.random.default_rng([self.seed, int(k)])
        self.when[k] = set(rng.choice(horizon, size=min(n, horizon), replace=False).tolist()) if n else set()

    def __call__(self, k, env, a):
        a, z = _strip_partners(env, a)
        if env.t in self.when[k]:
            q = self.rec.partner_of(k)
            if q is None or q == z:
                q = next(i for i in range(E.N_AGENTS) if i != z)
            a[q] = PARTNER_ACTION
        return a
