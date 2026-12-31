"""Paired statistics over (fold, seed) units, the same formulas as EEMARL v3's frozen confirmation
(v3_headroom.paired, v3_confirm.prob_better / holm / decide, revision 1), copied here so this folder is
self-contained; test_rn_pipeline checks them by hand calculation.

  difference   mean of fold means of the paired per-seed differences; 95% interval and two-sided p from a
               t distribution with Welch-Satterthwaite degrees of freedom over the fold variances
  P(better)    share of paired runs in which the arm is better (ties count 1/2; Bouthillier et al. 2021),
               95% percentile bootstrap that resamples seeds within each fold (Agarwal et al. 2021)
  Holm         step-down adjustment over the four endpoints of one contrast
"""
import numpy as np

METRICS = ('E1', 'P1', 'depth', 'cost_per_engaged')
BETTER = {'E1': 1, 'P1': 1, 'depth': 1, 'cost_per_engaged': -1, 'cost': -1, 'exposure': -1,
          'joint_protection': 1, 'handoffs': 1, 'collection_commands': 1}
GAMMA = 0.75
ALPHA = 0.05
GUARD_P1 = 0.02
GUARD_E1 = 0.05
BOOT_RESAMPLES = 2000
BOOT_SEED = 20261231


def paired(diffs):
    from scipy import stats
    folds = {f: float(np.mean(d)) for f, d in diffs.items()}
    F = len(folds)
    mean = float(np.mean(list(folds.values())))
    parts = [(np.var(d, ddof=1) / len(d), len(d) - 1) for d in diffs.values()] if all(len(d) > 1 for d in diffs.values()) else []
    v = sum(p for p, _ in parts)
    out = {'mean': mean, 'by_fold': folds, 'folds_positive': sum(m > 0 for m in folds.values()), 'folds': F,
           'pairs': sum(map(len, diffs.values())), 'low': None, 'high': None, 'p_two_sided': None}
    if parts and v > 0:
        se, df = float(np.sqrt(v)) / F, float(v ** 2 / sum(p * p / k for p, k in parts if p > 0))
        h = float(stats.t.ppf(0.975, df)) * se
        out.update(low=mean - h, high=mean + h, p_two_sided=float(2 * stats.t.sf(abs(mean) / se, df)), se=se, df=df)
    return out


def holm(pvals):
    idx = sorted((p, k) for k, p in enumerate(pvals) if p is not None)
    adj, run = [None] * len(pvals), 0.0
    m = len(idx)
    for r, (p, k) in enumerate(idx):
        run = max(run, min(1.0, (m - r) * p))
        adj[k] = run
    return adj


def diffs_of(x, a, m):
    """x, a: {fold: {seed: summary}} -> {fold: [x - a per common seed]}."""
    out = {}
    for f in x:
        if f not in a:
            continue
        common = sorted(set(x[f]) & set(a[f]))
        d = [x[f][s][m] - a[f][s][m] for s in common if x[f][s].get(m) is not None and a[f][s].get(m) is not None]
        if d:
            out[f] = d
    return out


def prob_better(x, a, m, resamples=BOOT_RESAMPLES, seed=BOOT_SEED):
    d = {f: np.asarray(v, float) * BETTER[m] for f, v in diffs_of(x, a, m).items()}
    if not d:
        return None

    def score(dd):
        return float(np.mean(np.concatenate([(v > 0) + 0.5 * (v == 0) for v in dd.values()])))
    rng = np.random.default_rng(seed)
    boots = [score({f: rng.choice(v, size=v.size, replace=True) for f, v in d.items()}) for _ in range(resamples)]
    allv = np.concatenate(list(d.values()))
    return {'p': score(d), 'low': float(np.percentile(boots, 2.5)), 'high': float(np.percentile(boots, 97.5)),
            'wins': int((allv > 0).sum()), 'ties': int((allv == 0).sum()), 'n': int(allv.size),
            'by_fold': {f: score({f: v}) for f, v in d.items()}}


def level(per, m):
    vals = []
    for f, seeds in per.items():
        xs = [v[m] for v in seeds.values()]
        if not xs or any(v is None for v in xs):
            return None
        vals.append(float(np.mean(xs)))
    return float(np.mean(vals)) if vals else None


def decide(x, a):
    """The draft rule (CRITERIA_DRAFT.md, the v3 revision 1 rule): each endpoint needs P(better) >= 0.75, a Holm
    p < 0.05 in the better direction, every fold better, and its guard. -> {metric: {...}}, passed_all."""
    c = {m: (paired(diffs_of(x, a, m)) if diffs_of(x, a, m) else None) for m in METRICS}
    adj = holm([None if c[m] is None else c[m].get('p_two_sided') for m in METRICS])
    lv_a = {m: level(a, m) for m in METRICS}
    out = {}
    for k, m in enumerate(METRICS):
        cm = c[m]
        if cm is None:
            out[m] = {'passed': False, 'why': 'no data'}; continue
        gain = BETTER[m] * cm['mean']
        pb = prob_better(x, a, m)
        folds_better = sum(BETTER[m] * v > 0 for v in cm['by_fold'].values())
        checks = {'meaningful': pb is not None and pb['p'] >= GAMMA,
                  'holm': adj[k] is not None and adj[k] < ALPHA and gain > 0,
                  'all_folds': folds_better == cm['folds']}
        if m == 'E1':
            checks['guard'] = c['P1'] is not None and c['P1']['mean'] >= -GUARD_P1
        elif m in ('P1', 'cost_per_engaged'):
            checks['guard'] = c['E1'] is not None and lv_a['E1'] is not None and c['E1']['mean'] >= -GUARD_E1 * abs(lv_a['E1'])
        else:
            checks['guard'] = True
        out[m] = {'passed': all(checks.values()), 'checks': checks, 'contrast': cm, 'gain': gain, 'prob_better': pb,
                  'holm_p': adj[k], 'folds_better': folds_better, 'level_comparator': lv_a[m]}
    return out, all(v['passed'] for v in out.values())


def mean_std(per, m):
    """Mean and sample standard deviation over every (fold, seed) unit, and per fold."""
    vals = [v[m] for seeds in per.values() for v in seeds.values() if v.get(m) is not None]
    by = {f: (float(np.mean([v[m] for v in s.values()])), float(np.std([v[m] for v in s.values()], ddof=1))
              if len(s) > 1 else 0.) for f, s in per.items()}
    return (float(np.mean(vals)), float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.), by
