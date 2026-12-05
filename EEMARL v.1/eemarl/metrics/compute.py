"""Response outcomes from traces; no deployment attribution or placement metrics."""
from collections import defaultdict
from typing import Dict, List
import numpy as np
from ..envs.env import E
from . import trace as TR
GATE_BINS = 100

def _longest_true_run(x):
    best = cur = 0
    for v in x:
        cur = cur + 1 if v else 0
        best = max(best,cur)
    return best

def episode_counts(tr):
    out=[]
    from ..envs.rules import Rules
    from ..envs.env import action_costs
    rules=Rules(**tr['header'].get('rules',{}))
    costs=action_costs(rules)
    k=int(tr['header'].get('k_capacity',2))
    # Maximum spend of four permanent hosts: K high plus remaining low responses.
    max_step = (min(k,4)*rules.cost_high + (4-min(k,4))*rules.cost_low) if rules.capacity=='hard' else 4*max(costs)
    for episode,sl in TR.episode_slices(tr):
        g={key: value[sl] for key,value in tr.items() if isinstance(value,np.ndarray) and key in ('engaged','eligible','objective','n_high','denied','act','r_cost','chain','gate_mean','gate_lo','gate_hi')}
        L=len(g['engaged']); eng=g['engaged'].astype(bool)
        labels=set()
        for i in range(sl.start,sl.stop):
            if tr['engaged'][i]: labels.update(tr['lab'][tr['lab_ptr'][i]:tr['lab_ptr'][i+1]].tolist())
        event=np.flatnonzero(g['objective']); horizon=int(tr['ep_horizon'][episode])
        c=dict(run=str(tr['ep_run'][episode]), scenario=str(tr['ep_scenario'][episode]), episode=episode,
            p1_eligible=bool(tr['ep_p1'][episode]), length=L, horizon=horizon, engaged=int(eng.sum()),
            eligible=int(g['eligible'].sum()), episode_hit=float(eng.any()), exposed=float(tr['ep_exposed'][episode]),
            protected=float(not len(event)), target_observed=bool(len(event)),
            target_time=int(event[0])+1 if len(event) else None, observation_end=L,
            time_to_objective_norm=(int(event[0])+1)/horizon if len(event) else 1.0,
            distinct_techniques=len(labels), lure_chains=int(g['chain'].sum()), longest_engagement=_longest_true_run(eng),
            high_steps=int(g['n_high'].sum()), budget_slots=k*L, denied=int(g['denied'].sum()), agent_steps=4*L,
            cost=float(-g['r_cost'].sum()), cost_max_horizon=max_step*horizon,
            response_changes=int(np.any(np.diff(g['act'],axis=0),axis=1).sum()), transitions=max(0,L-1))
        # gate (history arms): per-step, per-agent mean of the 64 gate units
        gm = g["gate_mean"].astype(np.float64)
        if np.isfinite(gm).all() and L:
            c["gate_sum"] = float(gm.sum())
            c["gate_sq"] = float((gm ** 2).sum())
            c["gate_n"] = int(gm.size)
            c["gate_agent_sum"] = gm.sum(0).tolist()
            c["gate_lo_units"] = int(g["gate_lo"].astype(np.int64).sum())
            c["gate_hi_units"] = int(g["gate_hi"].astype(np.int64).sum())
            c["gate_hist"] = np.histogram(gm.reshape(-1), bins=GATE_BINS, range=(0.0, 1.0))[0].tolist()
        out.append(c)
    return out

METRICS = {
 'E1': ('mean','engaged',None,False,'deception'),
 'P1': ('mean','protected',None,True,'protection'),
 'response_hit_rate': ('ratio','engaged','eligible',False,'deception'),
 'episode_hit_rate': ('mean','episode_hit',None,False,'deception'),
 'exposure_rate': ('mean','exposed',None,False,'deception'),
 'distinct_techniques': ('mean','distinct_techniques',None,False,'depth'),
 'lure_chains': ('mean','lure_chains',None,False,'depth'),
 'longest_engagement': ('mean','longest_engagement',None,False,'depth'),
 'horizon_capped_target_score': ('mean','time_to_objective_norm',None,True,'protection'),
 'response_cost': ('mean','cost',None,False,'resource'),
 'normalised_response_cost': ('ratio','cost','cost_max_horizon',False,'resource'),
 'high_response_budget_use': ('ratio','high_steps','budget_slots',False,'resource'),
 'denied_request_share': ('ratio','denied','agent_steps',False,'resource'),
 'response_change_rate': ('ratio','response_changes','transitions',False,'resource'),
}

def run_metrics(rows: List[dict], names=None) -> Dict[str, Dict[str, float]]:
    """{metric: {run: value}} from episode-count rows of any number of cells (seeds, repeats)."""
    by_run = defaultdict(list)
    for r in rows:
        by_run[r["run"]].append(r)
    out = {m: {} for m in (names or METRICS)}
    for m in out:
        kind, num, den, p1_only, _ = METRICS[m]
        for run, rs in by_run.items():
            if p1_only and not all(x["p1_eligible"] for x in rs):
                continue
            if kind == "mean":
                out[m][run] = float(np.mean([x[num] for x in rs]))
            else:
                d = float(sum(x[den] for x in rs))
                if d > 0:
                    out[m][run] = float(sum(x[num] for x in rs)) / d * (100.0 if kind == "ratio100" else 1.0)
    return out


GATE_BINS = 100


def gate_summary(rows: List[dict]) -> dict:
    """Gate statistics over every traced step and agent (g weights the current state; 1 - g weights h).
    Mean and std are exact; quantiles come from a 100-bin histogram of the per-step, per-agent mean gate
    (resolution 0.01); saturation = share of the 64 gate units below 0.05 / above 0.95."""
    rows = [r for r in rows if "gate_n" in r]
    if not rows:
        return {"available": False}
    n = sum(r["gate_n"] for r in rows)
    mean = sum(r["gate_sum"] for r in rows) / n
    std = float(np.sqrt(max(sum(r["gate_sq"] for r in rows) / n - mean ** 2, 0.0)))
    hist = np.sum([r["gate_hist"] for r in rows], 0)
    cdf = np.cumsum(hist) / hist.sum()
    centres = (np.arange(GATE_BINS) + 0.5) / GATE_BINS
    q = {f"p{p}": float(centres[min(int(np.searchsorted(cdf, p / 100.0)), GATE_BINS - 1)])
         for p in (5, 25, 50, 75, 95)}
    agent = np.sum([r["gate_agent_sum"] for r in rows], 0)
    steps = n / E.N_AGENTS
    return {"available": True, "mean_g": float(mean), "std_g": std, "quantiles_g": q,
            "per_zone_mean_g": dict(zip([E.POSITIONS[z] for z in E.AGENT_ZONE], map(float, agent / steps))),
            "saturated_below_0.05": sum(r["gate_lo_units"] for r in rows) / (64 * n),
            "saturated_above_0.95": sum(r["gate_hi_units"] for r in rows) / (64 * n),
            "history_weight_mean": float(1.0 - mean), "steps": int(steps)}
