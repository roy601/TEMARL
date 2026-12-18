"""Partner tests for a trained policy (EEMARL v2 pilot, version 3, 2026-12-18). Evaluation-time interventions only.

In today's environment only one zone faces the attacker's command in a tick: the zone of the current command,
or the partner zone after a successful lure. The three other agents matter only as lure partners, through a
high response. Their responses also cost.

Everything below counts EXECUTED actions, i.e. after the K budget (env.arbitrate, a pure function of the
proposed joint action and the tick). The first version counted proposals.

  Meter(inner)   Wraps an intervention (or none) and measures, per episode, the decision ticks and the
                 executed partner-high usage:
                 - partner-high ticks (ticks with at least one non-zone high response);
                 - partner-high agent-ticks (one per non-zone agent on a high response; two partners in one tick
                   count two) and their response cost;
                 - the set of (agent, high class) pairs executed in each such tick;
                 - the agent mix and the class mix;
                 - P(partner high | zone agent lures) and P(partner high | it does not).
  PartnerRemoved Every high response of a non-zone agent becomes ordinary.
  RateMatched    Breaks the timing and keeps the amount and kind of partner support.
                 - It is stratified by the zone agent of the current tick (where the attacker is). For each
                   zone agent z, the normal episode gives a per-tick rate of executed partner-high ticks while z
                   was the zone agent, and the partner sets used then.
                 - On a tick with zone agent z, the partner is high with that rate, at random, independent of
                   what the zone agent does (lure or not). It copies one recorded set of that context, drawn
                   uniformly: the same agents and classes, and two partners when the normal run used two.
                   So rate, agent-ticks, agent mix, class mix and partner cost match per context in expectation.
                 - Matching the per-tick rate, not the count, keeps the match when episodes end earlier or later.
                 - If the normal episode never had zone agent z, the episode-wide rate and sets are used
                   (counted as fallback ticks). A recorded partner that is the zone agent now is then replaced by
                   the lowest-numbered free non-zone agent (counted as replacements).
                 - What is broken is the coupling to the zone agent's own action within the same zone context.
                 - Because the trajectory changes (fewer redirects), the zone contexts are visited in other
                   proportions, so the overall partner usage can differ from the normal run. Two checks are
                   reported: achieved vs expected usage (expected = the normal per-context rates applied to the
                   control's own ticks; checks the implementation and the budget), and the overall support
                   compared with the normal run.
                 With stratify=False (reported as rate_matched_episode, descriptive only) the episode-wide rate and
                 sets are used at every tick. That also breaks the zone-context timing, but a recorded partner is
                 often the zone agent of the chosen tick, so the agent mix changes (replacements are counted).
                 - The achieved usage of both conditions is reported. CRITERIA.json sets the allowed mismatch in
                   advance; a cell outside it is read as "partner intervention", not as a timing effect.

Reading: partner removed shows what partner support is worth. Normal vs rate-matched shows what the TIMING is
worth at matched usage. If usage still differs beyond the tolerance, the gap is a combined effect.
"""
import numpy as np

from eemarl.envs.env import E

HIGH = (2, 5)
LURE = (3, 4)
COST = {0: 0.0, 1: 0.1, 2: 0.5, 3: 0.1, 4: 0.1, 5: 0.5}       # v.1 response costs (env.costs at init)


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
        self.steps, self.ticks, self.agent_ticks, self.cost, self.use, self.sets = {}, {}, {}, {}, {}, {}
        self.ctx_steps, self.ctx_ticks, self.ctx_sets = {}, {}, {}     # per episode, per zone agent
        self.lure_steps = self.lure_with = self.other_steps = self.other_with = 0

    def begin(self, k, env):
        if self.inner is not None:
            self.inner.begin(k, env)
        self.steps[k] = self.ticks[k] = self.agent_ticks[k] = 0
        self.cost[k] = 0.0
        self.use[k] = {}
        self.sets[k] = []
        self.ctx_steps[k], self.ctx_ticks[k], self.ctx_sets[k] = {}, {}, {}

    def __call__(self, k, env, a):
        a2 = self.inner(k, env, a) if self.inner is not None else np.array(a, copy=True)
        ex = env.arbitrate(a2)                       # what the environment will execute
        z = zone_agent(env)
        others = [i for i in range(E.N_AGENTS) if i != z and int(ex[i]) in HIGH]
        self.steps[k] += 1
        self.ctx_steps[k][z] = self.ctx_steps[k].get(z, 0) + 1
        if others:
            self.ticks[k] += 1
            st = tuple((i, int(ex[i])) for i in others)
            self.sets[k].append(st)
            self.ctx_ticks[k][z] = self.ctx_ticks[k].get(z, 0) + 1
            self.ctx_sets[k].setdefault(z, []).append(st)
            for i in others:
                key = (i, int(ex[i]))
                self.use[k][key] = self.use[k].get(key, 0) + 1
                self.agent_ticks[k] += 1
                self.cost[k] += COST[int(ex[i])]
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
        steps, ticks, at = sum(self.steps.values()), sum(self.ticks.values()), sum(self.agent_ticks.values())
        agents, classes = {}, {}
        for u in self.use.values():
            for (i, c), n in u.items():
                agents[i] = agents.get(i, 0) + n
                classes[c] = classes.get(c, 0) + n
        out = {"decision_ticks": steps, "partner_high_ticks": ticks,
               "partner_high_rate": f(ticks, steps),
               "partner_high_agent_ticks": at, "partner_agent_ticks_per_step": f(at, steps),
               "partner_cost_per_step": f(sum(self.cost.values()), steps),
               "partner_high_ticks_per_episode": float(np.mean(list(self.ticks.values()))) if self.ticks else None,
               "agent_mix": {str(i): f(n, at) for i, n in sorted(agents.items())},
               "class_mix": {str(c): f(n, at) for c, n in sorted(classes.items())},
               "lure_steps": self.lure_steps, "partner_high_given_lure": f(self.lure_with, self.lure_steps),
               "non_lure_steps": self.other_steps, "partner_high_given_no_lure": f(self.other_with, self.other_steps)}
        if hasattr(self.inner, "stats"):
            st = self.inner.stats()
            out.update(st)
            out["expected_partner_high_rate"] = f(st["expected_partner_high_ticks"], steps)
            out["expected_partner_agent_ticks_per_step"] = f(st["expected_partner_agent_ticks"], steps)
        return out


class RateMatched:
    def __init__(self, normal_meter, seed, stratify=True):
        self.ref = normal_meter
        self.seed = int(seed)
        self.stratify = bool(stratify)
        self.rng, self.p, self.sets = {}, {}, {}
        self.injected = self.replaced = self.fallback = 0
        self.expected_ticks = self.expected_agent_ticks = 0.0

    def begin(self, k, env):
        self.rng[k] = np.random.default_rng([self.seed, int(k)])
        r = self.ref
        self.p[k] = {z: r.ctx_ticks[k].get(z, 0) / n for z, n in r.ctx_steps.get(k, {}).items()}
        self.sets[k] = {z: list(v) for z, v in r.ctx_sets.get(k, {}).items()}
        self.p[k]["all"] = r.rate(k)
        self.sets[k]["all"] = list(r.sets.get(k, []))

    def __call__(self, k, env, a):
        a, z = _strip_partners(env, a)
        ctx = z if (self.stratify and z in self.p[k]) else "all"
        self.fallback += self.stratify and ctx == "all"
        p, sets = self.p[k][ctx], self.sets[k].get(ctx, [])
        if sets:
            self.expected_ticks += p
            self.expected_agent_ticks += p * float(np.mean([len(x) for x in sets]))
        if p > 0 and sets and self.rng[k].random() < p:
            chosen = sets[int(self.rng[k].integers(len(sets)))]
            used = {q for q, _ in chosen if q != z}
            for q, cls in chosen:
                if q == z:                                   # recorded partner is the zone agent now
                    q = next(i for i in range(E.N_AGENTS) if i != z and i not in used)
                    used.add(q)
                    self.replaced += 1
                a[q] = cls
                self.injected += 1
        return a

    def stats(self):
        return {"stratified": self.stratify, "injected_agent_ticks": self.injected,
                "replaced_partner_agents": self.replaced, "fallback_ticks": self.fallback,
                "expected_partner_high_ticks": self.expected_ticks,
                "expected_partner_agent_ticks": self.expected_agent_ticks}
