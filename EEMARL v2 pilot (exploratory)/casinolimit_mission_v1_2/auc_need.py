"""How good must anticipation be? (development; validation attackers)

Replaces the predictor by a noisy oracle, score = y + sigma * N(0, 1) with y = "a new machine within the next 5
commands" (the predictors' label), so that AUC = Phi(1 / (sigma * sqrt 2)). Reads P1 from the concave hull at 0.75 B
and B against the random control, in one setting (default K3_release: elastic pool, budget-bound). The noise is
keyed by (run, command index): common across thresholds.

  python auc_need.py [setting]      -> results/AUC_NEED_<setting>.md
"""
import hashlib
import json
import random
import sys
from statistics import NormalDist

import mission as M
from common import FOLDS, bundles, corpus
from frontier import OUT, SETTINGS, hull_at

AUCS = (0.70, 0.77, 0.85, 0.90, 0.95, 0.99, 1.0)
NOISY_THR = (-1.0, -0.5, 0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0)
RANDOM_THR = (0.0, 0.3, 0.5, 0.7, 0.8, 0.9, 0.95, 0.98, 0.99)


def noisy(used, sigma):
    by = {r['id']: [c['machine'] for c in r['commands']] for r in used}

    def f(rid, i):
        if i == 0:
            return -9.0
        y = float(M.arrival_within(by[rid], i, 5))
        g = random.Random(int.from_bytes(hashlib.sha256(json.dumps([rid, i, 'noise']).encode()).digest()[:8], 'big')).gauss(0, 1)
        return y + sigma * g
    return f


def point(cfg, make, thr, runs):
    P = E = 0
    cost = 0.0
    n = 0
    for fold in FOLDS:
        for job in bundles(fold, 'val'):
            used = [runs[r] for r in job['runs']]
            s, _ = M.episode(used, job['seed'], cfg, 'independent', thr, make(used), 0)
            P += s['protected']; E += s['eligible']; cost += s['cost_per_bundle']; n += 1
    return cost / n, P / E


def main(setting='K3_release'):
    runs, _ = corpus()
    cfg = SETTINGS[setting]
    env_cost = []
    for fold in FOLDS:
        for job in bundles(fold, 'val'):
            used = [runs[r] for r in job['runs']]
            env_cost.append(M.episode(used, job['seed'], cfg, 'best_fixed')[0]['cost_per_bundle'])
    B = sum(env_cost) / len(env_cost)
    rand = [point(cfg, lambda u: M.random_scorer(917), t, runs) for t in RANDOM_THR] + [(0.0, 0.0)]
    rp = [(c, p, None) for c, p in rand]
    r75, r100 = hull_at(rp, 0.75 * B)[0], hull_at(rp, B)[0]
    L = [f'# How good must anticipation be? setting {setting} (DEVELOPMENT, validation attackers)\n',
         f'Noisy oracle score = y + sigma N(0,1), y = new machine within 5 commands; AUC = Phi(1/(sigma sqrt 2)). '
         f'Independent structure, idle 0, P1 from the concave hull. B = {B:.1f}. Random control: {r75:.3f} @0.75B, {r100:.3f} @B.\n',
         '| AUC | sigma | P1 @0.75B | vs random | P1 @B | vs random |', '|---|---|---|---|---|---|']
    for auc in AUCS:
        sigma = 0.0 if auc == 1.0 else 1 / (NormalDist().inv_cdf(auc) * 2 ** 0.5)
        pts = [point(cfg, lambda u, s=sigma: noisy(u, s), t, runs) for t in NOISY_THR] + [(0.0, 0.0)]
        pp = [(c, p, None) for c, p in pts]
        h75, h100 = hull_at(pp, 0.75 * B)[0], hull_at(pp, B)[0]
        L.append(f'| {auc:.2f} | {sigma:.2f} | {h75:.3f} | {h75 - r75:+.3f} | {h100:.3f} | {h100 - r100:+.3f} |')
        print(L[-1], flush=True)
    L.append('\nThe real predictors (anticipate.py) reach validation AUC 0.74–0.82; see FRONTIER.md for their measured values.')
    (OUT / f'AUC_NEED_{setting}.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('wrote', OUT / f'AUC_NEED_{setting}.md')


if __name__ == '__main__':
    main(*sys.argv[1:])
