"""Partner interventions for a trained policy (EEMARL v2 pilot, version 4, 2026-12-18). Evaluation only.

In today's environment only one zone faces the attacker's command in a tick: the zone of the current command,
or the partner zone after a successful lure. The other three agents matter only as lure partners, through a
high response. Their responses also cost.

Everything below counts EXECUTED actions, i.e. after the K budget (env.arbitrate, a pure function of the
proposed joint action and the tick).

  Meter(inner)    Wraps an intervention (or none). It keeps ONE RECORD PER EPISODE (`records()`), and every
                  reported number is a pure function of those records (`usage_summary`), so a saved summary can
                  be recomputed and checked. Per episode:
                  - decision steps; partner-high ticks (at least one non-zone high response); partner-high
                    agent-ticks (two partners in one tick count two) and their response cost;
                  - counts per (agent, high class) and per joint partner set;
                  - per zone context (the zone agent of the tick): steps and partner-high ticks;
                  - lure steps and non-lure steps of the zone agent, with and without partner support;
                  - the inner intervention's own counts (injections, replacements, fallbacks, expected usage).
  PartnerRemoved  Every high response of a non-zone agent becomes ordinary.
  RateMatched     A ZONE-STRATIFIED PARTNER INTERVENTION. It is not a pure timing manipulation.
                  - For each zone agent z (where the attacker is), the normal episode gives the per-tick rate of
                    executed partner-high ticks while z was the zone agent, and the partner sets used then.
                  - On a tick with zone agent z, the partner is high with that rate, at random, independent of
                    the zone agent's own action, copying one recorded set of that context (drawn uniformly).
                  - This matches usage IN EXPECTATION per context, not in realised counts. The trajectory also
                    changes (fewer redirects), so contexts are visited in other proportions and realised usage
                    differs. `match_report` therefore compares the realised usage of the normal and the control
                    run with explicit two-sided tolerances. Extra support is not treated as harmless: it changes
                    the budget arbitration, the cost and the trajectory.
                  - If the normal episode never had zone agent z, the episode-wide rate and sets are used
                    (fallback ticks); a recorded partner that is the zone agent now is replaced by the
                    lowest-numbered free non-zone agent (replacements). Both are counted.
                  With stratify=False (reported as rate_matched_episode, descriptive only) the episode-wide rate
                  and sets are used at every tick.

Reading. Partner removed shows what partner support is worth. Normal vs the zone-stratified intervention, when
usage matches within the tolerances, shows the effect of decoupling partner support from the zone agent's own
actions within the same zone context, together with the trajectory changes that follow. Pure action timing is
not identified by this design.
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


def _set_key(st):
    return "|".join(f"{i}:{c}" for i, c in st)


class PartnerRemoved:
    def begin(self, k, env):
        pass

    def __call__(self, k, env, a):
        return _strip_partners(env, a)[0]


class Meter:
    def __init__(self, inner=None):
        self.inner = inner
        self.rec = {}                      # k -> per-episode record (JSON-able)
        self.sets, self.ctx_sets = {}, {}  # k -> partner sets in tick order (sampling source for RateMatched)

    def begin(self, k, env):
        if self.inner is not None:
            self.inner.begin(k, env)
        self.rec[k] = {"steps": 0, "ticks": 0, "agent_ticks": 0, "cost": 0.0, "use": {}, "set_use": {},
                       "ctx_steps": {}, "ctx_ticks": {}, "lure_steps": 0, "lure_with": 0, "other_steps": 0,
                       "other_with": 0}
        self.sets[k], self.ctx_sets[k] = [], {}

    def __call__(self, k, env, a):
        a2 = self.inner(k, env, a) if self.inner is not None else np.array(a, copy=True)
        ex = env.arbitrate(a2)                       # what the environment will execute
        z = zone_agent(env)
        R = self.rec[k]
        others = [i for i in range(E.N_AGENTS) if i != z and int(ex[i]) in HIGH]
        zk = str(z)
        R["steps"] += 1
        R["ctx_steps"][zk] = R["ctx_steps"].get(zk, 0) + 1
        if others:
            st = tuple((i, int(ex[i])) for i in others)
            R["ticks"] += 1
            R["ctx_ticks"][zk] = R["ctx_ticks"].get(zk, 0) + 1
            R["set_use"][_set_key(st)] = R["set_use"].get(_set_key(st), 0) + 1
            self.sets[k].append(st)
            self.ctx_sets[k].setdefault(z, []).append(st)
            for i, c in st:
                key = f"{i}:{c}"
                R["use"][key] = R["use"].get(key, 0) + 1
                R["agent_ticks"] += 1
                R["cost"] += COST[c]
        if z is not None and int(ex[z]) in LURE:
            R["lure_steps"] += 1
            R["lure_with"] += bool(others)
        elif z is not None:
            R["other_steps"] += 1
            R["other_with"] += bool(others)
        return a2

    def rate(self, k):
        R = self.rec.get(k)
        return R["ticks"] / R["steps"] if R and R["steps"] else 0.0

    def favourite(self, k):
        u = self.rec.get(k, {}).get("use") or {}
        if not u:
            return None
        key = max(sorted(u), key=lambda x: u[x])
        i, c = key.split(":")
        return int(i), int(c)

    def records(self, labels=None):
        """Per-episode records in episode order (k), with the inner intervention's per-episode counts."""
        out = []
        for k in sorted(self.rec):
            r = dict(self.rec[k], episode=int(k))
            if hasattr(self.inner, "episode_stats"):
                r["inner"] = self.inner.episode_stats(k)
            if labels is not None:
                r.update(labels[k])
            out.append(r)
        return out

    def summary(self):
        return usage_summary(self.records())


class RateMatched:
    def __init__(self, normal_meter, seed, stratify=True):
        self.ref = normal_meter
        self.seed = int(seed)
        self.stratify = bool(stratify)
        self.rng, self.p, self.sets, self.ep = {}, {}, {}, {}

    def begin(self, k, env):
        self.rng[k] = np.random.default_rng([self.seed, int(k)])
        R = self.ref.rec.get(k)
        if R is None:
            raise RuntimeError("the normal run must be evaluated first, on the same episodes")
        self.p[k] = {(None if z == "None" else int(z)): R["ctx_ticks"].get(z, 0) / n
                     for z, n in R["ctx_steps"].items() if n}
        self.sets[k] = {z: list(v) for z, v in self.ref.ctx_sets.get(k, {}).items()}
        self.p[k]["all"] = self.ref.rate(k)
        self.sets[k]["all"] = list(self.ref.sets.get(k, []))
        self.ep[k] = {"injected_agent_ticks": 0, "replaced_partner_agents": 0, "fallback_ticks": 0,
                      "expected_partner_high_ticks": 0.0, "expected_partner_agent_ticks": 0.0}

    def __call__(self, k, env, a):
        a, z = _strip_partners(env, a)
        S = self.ep[k]
        ctx = z if (self.stratify and z in self.p[k]) else "all"
        S["fallback_ticks"] += int(self.stratify and ctx == "all")
        p, sets = self.p[k][ctx], self.sets[k].get(ctx, [])
        if sets:
            S["expected_partner_high_ticks"] += p
            S["expected_partner_agent_ticks"] += p * float(np.mean([len(x) for x in sets]))
        if p > 0 and sets and self.rng[k].random() < p:
            chosen = sets[int(self.rng[k].integers(len(sets)))]
            used = {q for q, _ in chosen if q != z}
            for q, cls in chosen:
                if q == z:                                   # recorded partner is the zone agent now
                    q = next(i for i in range(E.N_AGENTS) if i != z and i not in used)
                    used.add(q)
                    S["replaced_partner_agents"] += 1
                a[q] = cls
                S["injected_agent_ticks"] += 1
        return a

    def episode_stats(self, k):
        return dict(self.ep[k], stratified=self.stratify)


# ── pure functions of saved per-episode records ─────────────────────────────────────────────────────────────

def _mix(counts):
    tot = sum(counts.values())
    return {k: v / tot for k, v in sorted(counts.items())} if tot else {}


def usage_summary(records):
    """Pooled usage of one evaluation, from per-episode records only."""
    f = lambda a, b: (a / b) if b else None
    tot = lambda key: sum(r[key] for r in records)
    steps, ticks, at, cost = tot("steps"), tot("ticks"), tot("agent_ticks"), tot("cost")
    use, sets, cs, ct = {}, {}, {}, {}
    for r in records:
        for d, src in ((use, r["use"]), (sets, r["set_use"]), (cs, r["ctx_steps"]), (ct, r["ctx_ticks"])):
            for k, v in src.items():
                d[k] = d.get(k, 0) + v
    agents, classes = {}, {}
    for key, n in use.items():
        i, c = key.split(":")
        agents[i] = agents.get(i, 0) + n
        classes[c] = classes.get(c, 0) + n
    out = {"episodes": len(records), "decision_ticks": steps, "partner_high_ticks": ticks,
           "partner_high_rate": f(ticks, steps), "partner_high_agent_ticks": at,
           "partner_agent_ticks_per_step": f(at, steps), "partner_cost_total": cost,
           "partner_cost_per_step": f(cost, steps),
           "steps_per_episode": f(steps, len(records)), "partner_agent_ticks_per_episode": f(at, len(records)),
           "agent_mix": _mix(agents), "class_mix": _mix(classes), "set_mix": _mix(sets),
           "context_steps": dict(sorted(cs.items())),
           "context_rate": {z: ct.get(z, 0) / n for z, n in sorted(cs.items()) if n},
           "partner_high_given_lure": f(tot("lure_with"), tot("lure_steps")),
           "partner_high_given_no_lure": f(tot("other_with"), tot("other_steps")),
           "lure_steps": tot("lure_steps"), "non_lure_steps": tot("other_steps")}
    inner = [r["inner"] for r in records if "inner" in r]
    if inner:
        for key in ("injected_agent_ticks", "replaced_partner_agents", "fallback_ticks"):
            out[key] = sum(x[key] for x in inner)
        out["expected_partner_high_rate"] = f(sum(x["expected_partner_high_ticks"] for x in inner), steps)
        out["expected_partner_agent_ticks_per_step"] = f(sum(x["expected_partner_agent_ticks"] for x in inner), steps)
        out["fallback_or_replacement_share"] = f(out["fallback_ticks"] + out["replaced_partner_agents"], steps)
    return out


def _tv(a, b):
    keys = set(a) | set(b)
    return 0.5 * sum(abs(a.get(k, 0.0) - b.get(k, 0.0)) for k in keys)


def _rel(x, y):
    """Two-sided relative difference of y against x; None if undefined (x = 0 and y > 0, or a missing value)."""
    if x is None or y is None:
        return None
    if x == 0:
        return 0.0 if y == 0 else None
    return (y - x) / x


TOLERANCE_KEYS = ("partner_high_rate_abs", "agent_ticks_per_step_rel", "partner_cost_per_step_rel", "agent_mix_tv",
                  "class_mix_tv", "set_mix_tv", "context_rate_abs", "fallback_or_replacement_share",
                  "achieved_vs_expected_rate_abs")


def match_report(normal, control, tol):
    """Realised partner usage of a control evaluation vs the normal evaluation, with two-sided tolerances.

    status:
      'not applicable' - the normal run gave no partner support (nothing to match; excluded from decisions);
      'matched'        - every check within its tolerance;
      'unmatched'      - at least one check outside its tolerance or undefined (reasons listed).
    Episode lengths and per-episode totals are reported, not matched: they are outcomes of the intervention."""
    missing = [k for k in TOLERANCE_KEYS if k not in tol]
    if missing:
        raise ValueError(f"tolerances missing: {missing}")
    rep = {"checks": {}, "reported": {}}
    if not normal["partner_high_ticks"]:
        rep["status"] = "not applicable"
        rep["reasons"] = ["the normal run has no executed partner-high tick"]
        return rep
    c = rep["checks"]
    c["partner_high_rate_abs"] = (control["partner_high_rate"] or 0.0) - normal["partner_high_rate"]
    c["agent_ticks_per_step_rel"] = _rel(normal["partner_agent_ticks_per_step"], control["partner_agent_ticks_per_step"])
    c["partner_cost_per_step_rel"] = _rel(normal["partner_cost_per_step"], control["partner_cost_per_step"])
    c["agent_mix_tv"] = _tv(normal["agent_mix"], control["agent_mix"]) if control["agent_mix"] else None
    c["class_mix_tv"] = _tv(normal["class_mix"], control["class_mix"]) if control["class_mix"] else None
    c["set_mix_tv"] = _tv(normal["set_mix"], control["set_mix"]) if control["set_mix"] else None
    shared = [z for z in control["context_rate"] if z in normal["context_rate"]]
    w = sum(control["context_steps"][z] for z in shared)
    c["context_rate_abs"] = (sum(control["context_steps"][z] * abs(control["context_rate"][z] - normal["context_rate"][z])
                                 for z in shared) / w) if w else None
    c["fallback_or_replacement_share"] = control.get("fallback_or_replacement_share")
    exp = control.get("expected_partner_high_rate")
    c["achieved_vs_expected_rate_abs"] = None if exp is None else (control["partner_high_rate"] or 0.0) - exp
    reasons = []
    for key in TOLERANCE_KEYS:
        val = c[key]
        if val is None:
            reasons.append(f"{key}: undefined")
        elif abs(val) > tol[key]:
            reasons.append(f"{key}: {val:+.3f} outside +/-{tol[key]}")
    rep["status"] = "matched" if not reasons else "unmatched"
    rep["reasons"] = reasons
    rep["reported"] = {k: {"normal": normal[k], "control": control[k]}
                       for k in ("steps_per_episode", "partner_agent_ticks_per_episode", "partner_cost_total",
                                 "decision_ticks", "partner_high_ticks")}
    return rep
