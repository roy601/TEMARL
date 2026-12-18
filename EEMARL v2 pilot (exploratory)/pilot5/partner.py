"""Partner tests for a trained policy (EEMARL v2 pilot, version 2, 2026-12-18). Evaluation-time interventions only.

In today's environment only one zone faces the attacker's command in a tick: the zone of the current command,
or the partner zone after a successful lure. The three other agents matter only as lure partners, through a
high response. Their responses also cost.

Everything below counts EXECUTED actions, i.e. after the K budget (env.arbitrate, a pure function of the
proposed joint action and the tick). The first version counted proposals.

  Meter(inner)   Wraps an intervention (or none) and measures, per episode, the decision ticks and the
                 executed partner-high usage: ticks with a non-zone high response, which agent and which
                 high class. It also measures P(partner high | zone agent lures) and P(partner high | it does not).
  PartnerRemoved Every high response of a non-zone agent becomes ordinary.
  RateMatched    Breaks the timing and keeps the amount and kind of partner support.
                 - Each episode uses the per-tick rate of executed partner-high ticks from the normal run.
                 - The partner is high at random ticks with that rate, independent of what the zone agent does.
                 - It uses the agent and high class that the normal run used most in that episode.
                 - Matching the per-tick rate, not the count, keeps the match when episodes end earlier or later.
                 - The achieved usage and cost of both conditions are reported, so any remaining mismatch is visible.

Reading: partner removed shows what partner support is worth. Normal vs rate-matched shows what the TIMING is
worth at about the same usage. If usage or cost still differ, the gap is read as a combined effect.
"""
import numpy as np

from eemarl.envs.env import E

HIGH = (2, 5)
LURE = (3, 4)


def zone_agent(env):
    z = env.pending if env.pending >= 0 else int(env.spec.positions[env.t])
    return E.ZONE_AGENT.get(z)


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


class Meter:
    def __init__(self, inner=None):
        self.inner = inner
        self.steps, self.ticks, self.use = {}, {}, {}
        self.lure_steps = self.lure_with = self.other_steps = self.other_with = 0

    def begin(self, k, env):
        if self.inner is not None:
            self.inner.begin(k, env)
        self.steps[k] = self.ticks[k] = 0
        self.use[k] = {}

    def __call__(self, k, env, a):
        a2 = self.inner(k, env, a) if self.inner is not None else np.array(a, copy=True)
        ex = env.arbitrate(a2)                       # what the environment will execute
        z = zone_agent(env)
        others = [i for i in range(E.N_AGENTS) if i != z and int(ex[i]) in HIGH]
        self.steps[k] += 1
        if others:
            self.ticks[k] += 1
            for i in others:
                key = (i, int(ex[i]))
                self.use[k][key] = self.use[k].get(key, 0) + 1
        if z is not None and int(ex[z]) in LURE:
            self.lure_steps += 1
            self.lure_with += bool(others)
        elif z is not None:
            self.other_steps += 1
            self.other_with += bool(others)
        return a2

    def rate(self, k):
        return self.ticks[k] / self.steps[k] if self.steps.get(k) else 0.0

    def favourite(self, k):
        u = self.use.get(k) or {}
        return max(sorted(u), key=lambda key: u[key]) if u else None

    def summary(self):
        f = lambda a, b: (a / b) if b else None
        steps, ticks = sum(self.steps.values()), sum(self.ticks.values())
        return {"decision_ticks": steps, "partner_high_ticks": ticks,
                "partner_high_rate": f(ticks, steps),
                "partner_high_ticks_per_episode": float(np.mean(list(self.ticks.values()))) if self.ticks else None,
                "lure_steps": self.lure_steps, "partner_high_given_lure": f(self.lure_with, self.lure_steps),
                "non_lure_steps": self.other_steps, "partner_high_given_no_lure": f(self.other_with, self.other_steps)}


class RateMatched:
    def __init__(self, normal_meter, seed):
        self.ref = normal_meter
        self.seed = int(seed)
        self.rng, self.p, self.fav = {}, {}, {}

    def begin(self, k, env):
        self.rng[k] = np.random.default_rng([self.seed, int(k)])
        self.p[k] = self.ref.rate(k)
        self.fav[k] = self.ref.favourite(k)

    def __call__(self, k, env, a):
        a, z = _strip_partners(env, a)
        if self.p[k] > 0 and self.rng[k].random() < self.p[k]:
            q, cls = self.fav[k] if self.fav[k] is not None else (None, 2)
            if q is None or q == z:
                q = next(i for i in range(E.N_AGENTS) if i != z)
            a[q] = cls
        return a
