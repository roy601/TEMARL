"""Mission v1.2 rule-only frontier (development; validation attackers of each fold).

  python frontier.py run        all settings x rule families x thresholds on the validation bundles
  python frontier.py report     results/FRONTIER.md from results/rows.jsonl
  python frontier.py verify     replays a sample of configurations and compares every per-episode summary
  python frontier.py open --confirm-open OPEN-CL-MISSION-V12   the same on the test attackers (separate instruction)

A configuration = (setting, structure, idle response, signal, threshold). Signals: random (control), tactic (the
session's last command moved hosts), bag / seq (anticipation predictors, anticipate.py), oracle (REFERENCE: uses the
future), oracle_ever (REFERENCE: knows whether the session will still reach a new machine). Budget B = best_fixed
cost per bundle in the same setting. Frontier values are read from the upper concave hull of (cost per bundle, P1)
over a family's thresholds plus the null policy: mixing two thresholds across bundles is itself a policy, so the hull
at budget b is achievable in expectation.
"""
import argparse
import hashlib
import json
import random
import sys
from dataclasses import asdict
from pathlib import Path

import mission as M
from common import DATA, FOLDS, SPLIT, bundles, corpus, digest

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
SCORES = HERE / 'scores'
SETTINGS = {'primary': M.Config(), 'K2': M.Config(k=2), 'K3': M.Config(k=3),
            'harden10': M.Config(harden_minutes=10.0), 'harden60': M.Config(harden_minutes=60.0),
            'beta0.4': M.Config(beta=0.4), 'release': M.Config(release_on_harden=True),
            'K3_release': M.Config(k=3, release_on_harden=True)}
THRESHOLDS = {'random': (0.0, 0.3, 0.5, 0.7, 0.8, 0.9, 0.95, 0.98, 0.99),
              'tactic': (0.5,), 'oracle': (0.5,), 'oracle_ever': (0.5,),
              'bag': (0.02, 0.03, 0.05, 0.07, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5),
              'seq': (0.02, 0.03, 0.05, 0.07, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5)}
RANDOM_SCORE_SEED = 917
CONFIRM = 'OPEN-CL-MISSION-V12'
RESULT_FILES = ('mission.py', 'common.py', 'frontier.py', 'anticipate.py', 'payoff_cl.json')   # files that decide the rows


def canon(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False)


def configs():
    out = []
    for setting in SETTINGS:
        out.append(dict(setting=setting, structure='null_policy', idle=None, signal=None, thr=None))
        out.append(dict(setting=setting, structure='best_fixed', idle=None, signal=None, thr=None))
        for structure in ('independent', 'centralized'):
            for idle in (0, 1):
                for signal, grid in THRESHOLDS.items():
                    for thr in grid:
                        out.append(dict(setting=setting, structure=structure, idle=idle, signal=signal, thr=thr))
    return out


def key(c):
    return f"{c['setting']}|{c['structure']}|{c['idle']}|{c['signal']}|{c['thr']}"


def scorer_for(signal, fold, runs_used, tables):
    if signal is None:
        return None
    if signal == 'random':
        return M.random_scorer(RANDOM_SCORE_SEED)
    if signal == 'tactic':
        return M.tactic_scorer(runs_used)
    if signal == 'oracle':
        return M.oracle_scorer(runs_used)
    if signal == 'oracle_ever':
        return M.ever_scorer(runs_used)
    return M.table_scorer(tables[(signal, fold)])


def load_tables():
    tables = {}
    for signal in ('bag', 'seq'):
        for fold in FOLDS:
            tables[(signal, fold)] = json.loads((SCORES / f'{signal}_{fold}.json').read_text(encoding='utf-8'))
    return tables


def evaluate(c, split, runs, tables):
    eps = []
    for fold in FOLDS:
        for job in bundles(fold, split):
            used = [runs[r] for r in job['runs']]
            sc = scorer_for(c['signal'], fold, used, tables)
            s, _ = M.episode(used, job['seed'], SETTINGS[c['setting']], c['structure'], c['thr'], sc,
                             0 if c['idle'] is None else c['idle'])
            eps.append(dict(fold=fold, bundle=job['bundle'], repeat=job['repeat'], **s))
    return eps


def aggregate(eps):
    n = len(eps)
    S = lambda k: sum(e[k] for e in eps)
    prod_cmds = S('processed_commands') - S('pool_commands')
    return dict(episodes=n, P1=S('protected') / S('eligible'), eligible=S('eligible'), protected=S('protected'),
                hardened=S('hardened') / S('eligible'), diverted=S('diverted') / S('eligible'),
                E1=S('E1') / n, E1_pool=S('E1_pool') / n, depth=S('depth') / n, exposed=S('exposed') / n,
                cost_per_bundle=S('cost_per_bundle') / n, cost_per_engaged=S('cost_per_bundle') / max(S('engaged_total'), 1),
                lure_rate=S('lure_attempts') / max(prod_cmds, 1), diverts=S('diverts') / n, dead_ends=S('dead_ends') / n,
                slot_conflicts=S('slot_conflicts') / n, escapes=S('escapes') / n, releases=S('releases') / n,
                pool_share=S('pool_commands') / max(S('processed_commands'), 1))


def per_bundle(eps):
    """Per (fold, bundle): protected, eligible, cost, engaged summed over repeats (for the paired bootstrap)."""
    out = {}
    for e in eps:
        k = f"{e['fold']}/{e['bundle']}"
        r = out.setdefault(k, [0, 0, 0.0, 0.0, 0])
        r[0] += e['protected']; r[1] += e['eligible']; r[2] += e['cost_per_bundle']; r[3] += e['E1']; r[4] += 1
    return out


def manifest(split):
    return dict(version='1.2', split=split, data_sha256=digest(DATA), split_sha256=digest(SPLIT),
                files={n: digest(HERE / n) for n in RESULT_FILES},
                scores={p.name: digest(p) for p in sorted(SCORES.glob('*.json'))},
                settings={k: asdict(v) for k, v in SETTINGS.items()}, thresholds=THRESHOLDS,
                random_score_seed=RANDOM_SCORE_SEED, configs=len(configs()),
                note='development frontier: thresholds and budget read on these attackers' if split == 'val'
                else 'held-out test attackers')


def run(split):
    runs, _ = corpus()
    tables = load_tables()
    OUT.mkdir(exist_ok=True)
    name = 'rows.jsonl' if split == 'val' else 'rows_test.jsonl'
    lines = []
    cs = configs()
    for n, c in enumerate(cs):
        eps = evaluate(c, split, runs, tables)
        digest_eps = hashlib.sha256(canon(eps).encode()).hexdigest()
        lines.append(canon(dict(config=c, key=key(c), metrics=aggregate(eps), bundles=per_bundle(eps),
                                episodes_sha256=digest_eps)))
        if (n + 1) % 100 == 0:
            print(f'{n + 1}/{len(cs)} configurations', flush=True)
    (OUT / name).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (OUT / ('MANIFEST.json' if split == 'val' else 'MANIFEST_test.json')).write_text(
        json.dumps(manifest(split), indent=1, sort_keys=True), encoding='utf-8')
    print(f'{len(cs)} configurations, {len(cs) * 180} episodes -> {OUT / name}')


def verify(split='val', sample=40):
    runs, _ = corpus()
    tables = load_tables()
    rows = [json.loads(l) for l in (OUT / ('rows.jsonl' if split == 'val' else 'rows_test.jsonl')).read_text(encoding='utf-8').splitlines()]
    man = json.loads((OUT / ('MANIFEST.json' if split == 'val' else 'MANIFEST_test.json')).read_text(encoding='utf-8'))
    now = json.loads(json.dumps(manifest(split)))          # same JSON form as the stored manifest
    bad = [k for k in ('data_sha256', 'split_sha256', 'files', 'scores', 'settings', 'thresholds') if man[k] != now[k]]
    if bad:
        print('VERIFY FAIL: changed since the run:', bad)
        return 1
    rng = random.Random(4242)
    pick = rng.sample(rows, min(sample, len(rows)))
    for r in pick:
        eps = evaluate(r['config'], split, runs, tables)
        if hashlib.sha256(canon(eps).encode()).hexdigest() != r['episodes_sha256']:
            print('VERIFY FAIL', r['key'])
            return 1
    print(f'VERIFY PASS: {len(pick)} configurations replayed, every episode identical; manifest unchanged')
    return 0


# ── analysis ─────────────────────────────────────────────────────────────────────────────────────────────────
def load_rows(split='val'):
    return [json.loads(l) for l in (OUT / ('rows.jsonl' if split == 'val' else 'rows_test.jsonl')).read_text(encoding='utf-8').splitlines()]


def family(rows, setting, structure, idle, signal):
    return sorted((r for r in rows if r['config']['setting'] == setting and r['config']['structure'] == structure
                   and r['config']['idle'] == idle and r['config']['signal'] == signal), key=lambda r: r['config']['thr'])


def single(rows, setting, structure):
    return next(r for r in rows if r['config']['setting'] == setting and r['config']['structure'] == structure)


SIGNALS = ('random', 'tactic', 'bag', 'seq', 'oracle', 'oracle_ever')
BUDGETS = (0.5, 0.75, 1.0)


def hull_at(points, b):
    """Upper concave hull of points [(cost, P1, row)] at budget b -> (P1, [(weight, row), ...]) or (None, [])."""
    best, arg = None, []
    for c, p, r in points:
        if c <= b and (best is None or p > best):
            best, arg = p, [(1.0, r)]
    for c1, p1, r1 in points:
        for c2, p2, r2 in points:
            if c1 <= b < c2:
                w = (c2 - b) / (c2 - c1)
                v = w * p1 + (1 - w) * p2
                if best is None or v > best + 1e-12:
                    best, arg = v, [(w, r1), (1 - w, r2)]
    return best, arg


def mix_metric(arg, k):
    return sum(w * r['metrics'][k] for w, r in arg)


def mix_p1(arg, keys):
    tot = 0.0
    for w, r in arg:
        pr = sum(r['bundles'][k][0] for k in keys)
        el = sum(r['bundles'][k][1] for k in keys)
        tot += w * (pr / el if el else 0.0)
    return tot


def boot_mix(arg_a, arg_b, reps=2000, seed=11):
    """Paired bootstrap over (fold, bundle) units of hull P1(a) - hull P1(b) with the mixture weights fixed."""
    keys = sorted(arg_a[0][1]['bundles'])
    rng = random.Random(seed)
    d0 = mix_p1(arg_a, keys) - mix_p1(arg_b, keys)
    ds = []
    for _ in range(reps):
        ks = [rng.choice(keys) for _ in keys]
        ds.append(mix_p1(arg_a, ks) - mix_p1(arg_b, ks))
    ds.sort()
    return d0, ds[int(0.025 * reps)], ds[int(0.975 * reps) - 1]


def fmt(x, d=3):
    return '—' if x is None else f'{x:.{d}f}'


def describe(arg):
    return ' + '.join(f"{w:.2f}x thr {r['config']['thr'] if r['config']['structure'] != 'null_policy' else 'null'}"
                      for w, r in arg if w > 1e-9)


def frontier_of(rows, setting, structure, idle, signal, nl):
    fam = family(rows, setting, structure, idle, signal)
    pts = [(r['metrics']['cost_per_bundle'], r['metrics']['P1'], r) for r in fam]
    pts.append((nl['metrics']['cost_per_bundle'], nl['metrics']['P1'], nl))
    return fam, pts


def report(split='val'):
    rows = load_rows(split)
    L = []
    L.append(f'# Mission v1.2 rule frontier ({"DEVELOPMENT — validation attackers" if split == "val" else "TEST attackers"})\n')
    L.append('B = best_fixed cost per bundle in the same setting. P1 at a budget = upper concave hull of (cost per bundle, P1) '
             'over the family\'s thresholds plus the null policy (mixing thresholds across bundles is a policy; budget met in '
             'expectation). Thresholds and budgets read on these same attackers: optimistic. oracle / oracle_ever = REFERENCES '
             '(use the future). random = control signal. Main table: idle response 0 (a zone with no observed session '
             'answers null). Intervals: paired bootstrap over the 60 (fold, bundle) units with the mixture weights fixed '
             '(threshold-selection noise not included).\n')
    summary = []
    for setting in SETTINGS:
        bf, nl = single(rows, setting, 'best_fixed'), single(rows, setting, 'null_policy')
        B = bf['metrics']['cost_per_bundle']
        L.append(f'\n## {setting}  ({canon(asdict(SETTINGS[setting]))})\n')
        L.append(f'best_fixed: P1 {fmt(bf["metrics"]["P1"])}, E1 {fmt(bf["metrics"]["E1"], 2)}, depth {fmt(bf["metrics"]["depth"], 2)}, '
                 f'cost/bundle {fmt(B, 1)} (= B), cost/engaged {fmt(bf["metrics"]["cost_per_engaged"])}; '
                 f'null: P1 {fmt(nl["metrics"]["P1"])}, E1 {fmt(nl["metrics"]["E1"], 2)}\n')
        L.append('| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |')
        L.append('|---|---|---|---|---|---|---|---|---|---|---|')
        H = {}
        for structure in ('independent', 'centralized'):
            for signal in SIGNALS:
                fam, pts = frontier_of(rows, setting, structure, 0, signal, nl)
                vals = [hull_at(pts, f * B) for f in BUDGETS]
                for f, v in zip(BUDGETS, vals):
                    H[(structure, signal, f)] = v
                v, arg = vals[-1]
                mx = max(fam, key=lambda x: x['metrics']['P1'])
                L.append(f'| {structure} | {signal} | {fmt(vals[0][0])} | {fmt(vals[1][0])} | {fmt(v)} | {describe(arg)} | '
                         f'{fmt(mix_metric(arg, "E1"), 2)} | {fmt(mix_metric(arg, "depth"), 2)} | '
                         f'{fmt(mix_metric(arg, "cost_per_bundle") / max(mix_metric(arg, "E1") * 3, 1e-9))} | '
                         f'{fmt(mix_metric(arg, "dead_ends"), 2)} | {fmt(mx["metrics"]["P1"])} ({fmt(mx["metrics"]["cost_per_bundle"], 1)}) |')
        idle1 = [max(family(rows, setting, s, 1, g), key=lambda x: x['metrics']['P1']) for s in ('independent', 'centralized') for g in ('random', 'seq')]
        L.append('\nidle 1 (zones with no observed session answer decoy 1): best P1 ' +
                 ', '.join(f"{r['config']['structure']} {r['config']['signal']} {fmt(r['metrics']['P1'])} at cost {fmt(r['metrics']['cost_per_bundle'], 1)}" for r in idle1) + '\n')
        L.append('Differences (95% interval):\n')
        for f in (0.75, 1.0):
            for structure in ('independent', 'centralized'):
                for signal in ('tactic', 'bag', 'seq', 'oracle', 'oracle_ever'):
                    a, b = H[(structure, signal, f)], H[(structure, 'random', f)]
                    if a[0] is not None and b[0] is not None:
                        d, lo, hi = boot_mix(a[1], b[1])
                        L.append(f'- @{f}B {structure}: {signal} − random {d:+.3f} [{lo:+.3f}, {hi:+.3f}]')
            for signal in SIGNALS:
                a, b = H[('centralized', signal, f)], H[('independent', signal, f)]
                if a[0] is not None and b[0] is not None:
                    d, lo, hi = boot_mix(a[1], b[1])
                    L.append(f'- @{f}B centralized − independent ({signal}) {d:+.3f} [{lo:+.3f}, {hi:+.3f}]')
            a, b = H[('independent', 'seq', f)], H[('independent', 'bag', f)]
            if a[0] is not None and b[0] is not None:
                d, lo, hi = boot_mix(a[1], b[1])
                L.append(f'- @{f}B independent: seq − bag {d:+.3f} [{lo:+.3f}, {hi:+.3f}]')
        a = H[('independent', 'random', 1.0)]
        d, lo, hi = boot_mix(a[1], [(1.0, bf)])
        L.append(f'- @B independent random (no information) − best_fixed {d:+.3f} [{lo:+.3f}, {hi:+.3f}]')
        summary.append((setting, B, bf['metrics']['P1'], {s: H[('independent', s, 1.0)][0] for s in SIGNALS},
                        {s: H[('independent', s, 0.75)][0] for s in SIGNALS},
                        max(abs((H[('centralized', s, f)][0] or 0) - (H[('independent', s, f)][0] or 0)) for s in SIGNALS for f in BUDGETS)))
    L.insert(2, '\n## Summary (independent structure; P1 from the hull)\n')
    tab = ['| setting | B | best_fixed P1 | random @B | seq @B | bag @B | oracle @B | oracle_ever @B | random @0.75B | seq @0.75B | bag @0.75B | oracle @0.75B | max abs(centralized − independent) |',
           '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for setting, B, p_bf, at_b, at_75, coord in summary:
        tab.append(f'| {setting} | {fmt(B, 1)} | {fmt(p_bf)} | {fmt(at_b["random"])} | {fmt(at_b["seq"])} | {fmt(at_b["bag"])} | '
                   f'{fmt(at_b["oracle"])} | {fmt(at_b["oracle_ever"])} | {fmt(at_75["random"])} | {fmt(at_75["seq"])} | '
                   f'{fmt(at_75["bag"])} | {fmt(at_75["oracle"])} | {fmt(coord)} |')
    for i, t in enumerate(tab + ['']):
        L.insert(3 + i, t)
    rep = json.loads((SCORES / 'REPORT.json').read_text(encoding='utf-8'))
    L.append('\n## Anticipation predictors (validation attackers; label = a machine the session has not used appears within its next 5 commands)\n')
    L.append('| model | fold | AUC | AP | base rate | BCE | epochs |')
    L.append('|---|---|---|---|---|---|---|')
    for k, v in rep.items():
        kind, fold = k.split('_')
        L.append(f'| {kind} | {fold} | {fmt(v["val_auc"])} | {fmt(v["val_ap"])} | {fmt(v["base_rate"])} | {fmt(v["val_bce"])} | {v["epochs"]} |')
    name = 'FRONTIER.md' if split == 'val' else 'FRONTIER_TEST.md'
    (OUT / name).write_text('\n'.join(L) + '\n', encoding='utf-8')
    print(f'wrote {OUT / name}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('command', choices=('run', 'report', 'verify', 'open'))
    ap.add_argument('--confirm-open', default='')
    a = ap.parse_args()
    if a.command == 'run':
        run('val')
    elif a.command == 'report':
        report('val')
    elif a.command == 'verify':
        return verify('val')
    elif a.command == 'open':
        if a.confirm_open != CONFIRM:
            print(f'refused: opening the test attackers needs --confirm-open {CONFIRM} (a separate instruction)')
            return 2
        run('test')
        report('test')
        return verify('test')
    return 0


if __name__ == '__main__':
    sys.exit(main())
