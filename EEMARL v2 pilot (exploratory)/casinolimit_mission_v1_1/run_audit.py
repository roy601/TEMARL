"""Mission v1.1 rule audit (development data, no training). Standard library only."""
import argparse
from dataclasses import asdict
import gzip
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import random
import statistics
import sys
import unittest

from mission import Config, episode, MACHINES, MODES

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = REPO / 'casinolimit_real/out/steps.jsonl'
SPLIT = REPO / 'casinolimit_encoder/cl_split.py'
SETTINGS = {'primary': Config(), 'K2': Config(k=2), 'K4': Config(k=4), 'no_messages': Config(messages=False),
            'no_handoffs': Config(handoffs=False), 'end_at_containment': Config(post_containment=False),
            'response_5': Config(response_commands=5), 'response_20': Config(response_commands=20),
            'no_hardening': Config(response_commands=0), 'no_full_emulation': Config(decoy_full_emulation=False)}
FOLDS = ('CL1', 'CL2', 'CL3', 'CL4', 'CL5')


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False)


def corpus():
    rows = [json.loads(line) for line in DATA.read_text(encoding='utf-8').splitlines() if line.strip()]
    if not rows or any(s['machine'] not in MACHINES for s in rows):
        raise ValueError('missing data or unknown CasinoLimit machine')
    spec = importlib.util.spec_from_file_location('mission_split', SPLIT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    folds = module.folds(rows)
    by = {}
    for s in rows:
        by.setdefault(s['run'], []).append(s)
    runs = {}
    for rid, seq in by.items():
        seq = sorted(seq, key=lambda s: s['exec_index'])
        if len({s['exec_index'] for s in seq}) != len(seq):
            raise ValueError('duplicate command index')
        runs[rid] = dict(id=rid, commands=[dict(labels=tuple(s['techniques_parent']), machine=s['machine'])
                                           for s in seq])
    return runs, folds


def manifest():
    return dict(version='1.1', data_sha256=digest(DATA), split_sha256=digest(SPLIT),
                files={p.name: digest(p) for p in (HERE / 'mission.py', HERE / 'run_audit.py', HERE / 'payoff_cl.json')},
                modes=MODES, settings={k: asdict(v) for k, v in SETTINGS.items()},
                split='each legacy fold validation attackers; development audit')


def plan(bundles, repeats):
    runs, folds = corpus()
    jobs = []
    for fi, f in enumerate(folds):
        ids = sorted(r for r in f['val_runs'] if len(runs[r]['commands']) >= 8)
        rng = random.Random(479010 + fi)          # v1.0's bundle draws, so bundles match v1.0
        for b in range(bundles):
            picked = rng.sample(ids, 3)
            for repeat in range(repeats):
                jobs.append(dict(fold=FOLDS[fi], bundle=b, repeat=repeat, runs=picked, seed=fi * 1000000 + b * 100 + repeat))
    return runs, jobs


def aggregate(rows):
    m = [r['metrics'] for r in rows]
    out = {k: statistics.mean(x[k] for x in m) for k in ('E1', 'E1_decoy', 'depth', 'exposed', 'cost_per_bundle',
                                                           'handoffs', 'dead_ends', 'high_denials')}
    elig = sum(x['eligible'] for x in m)
    out['P1'] = sum(x['protected'] for x in m) / elig if elig else None
    out['contained'] = sum(x['contained'] for x in m) / elig if elig else None
    out['hardened'] = sum(x['hardened'] for x in m) / elig if elig else None
    out['eligible'] = elig
    eng = sum(x['engaged_total'] for x in m)
    out['cost_per_engaged'] = sum(x['cost_per_bundle'] for x in m) / eng if eng else None
    return out


def _f(x, nd=3):
    return 'N/A' if x is None else f'{x:.{nd}f}'


def report(rows, path):
    sel = lambda setting, mode, fold=None: [r for r in rows if r['setting'] == setting and r['mode'] == mode
                                            and (fold is None or r['job']['fold'] == fold)]
    t = ['# CasinoLimit mission v1.1: rule audit (development)', '',
         'DEVELOPMENT RESULT: validation attackers of the five legacy folds, hand-written rules, no training. '
         'Protection target = each attacker\'s deepest recorded machine (synthetic objective on recorded movement). '
         'Not comparable with the CasinoLimit transfer E1 (three concurrent attackers, mission rules).', '',
         '## Primary (K = 1)', '',
         '| Rule | P1 | contained | hardened | E1/stream | E1 in decoy | depth | exposed | cost/bundle | cost/engaged | handoffs | dead ends |',
         '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for mode in MODES:
        a = aggregate(sel('primary', mode))
        t.append(f"| {mode} | {_f(a['P1'])} | {_f(a['contained'])} | {_f(a['hardened'])} | {_f(a['E1'])} | {_f(a['E1_decoy'])} | {_f(a['depth'])} | "
                 f"{_f(a['exposed'])} | {_f(a['cost_per_bundle'])} | {_f(a['cost_per_engaged'])} | {_f(a['handoffs'])} | {_f(a['dead_ends'])} |")
    a = aggregate(sel('primary', MODES[0]))
    t += ['', f"Eligible streams (attacker reached a new machine): {a['eligible']} of {len(sel('primary', MODES[0])) * 3}.", '',
          '## All settings: P1 / E1 / cost per engaged', '', '| Setting | ' + ' | '.join(MODES) + ' |',
          '|---|' + '---:|' * len(MODES)]
    for setting in SETTINGS:
        cells = []
        for mode in MODES:
            a = aggregate(sel(setting, mode))
            cells.append(f"{_f(a['P1'], 2)} / {_f(a['E1'], 1)} / {_f(a['cost_per_engaged'], 2)}")
        t.append(f'| {setting} | ' + ' | '.join(cells) + ' |')
    pairs = [('coordinated_messages', 'independent_local'), ('coordinated_messages', 'independent_patrol'),
             ('coordinated_messages', 'best_fixed'), ('centralized_rule', 'coordinated_messages'),
             ('oracle_reference', 'centralized_rule')]
    for a_mode, b_mode in pairs:
        t += ['', f'## Primary, by fold: {a_mode} - {b_mode}', '', '| Fold | P1 | E1 | depth | cost/engaged |', '|---|---:|---:|---:|---:|']
        for fold in FOLDS:
            a, b = aggregate(sel('primary', a_mode, fold)), aggregate(sel('primary', b_mode, fold))
            d = [a[k] - b[k] if a[k] is not None and b[k] is not None else None for k in ('P1', 'E1', 'depth', 'cost_per_engaged')]
            t.append(f'| {fold} | ' + ' | '.join('N/A' if x is None else f'{x:+.3f}' for x in d) + ' |')
    t += ['', 'P1 = protected eligible streams / eligible streams, pooled over bundles. Breach = an unengaged production command '
          'on the attacker\'s target machine (CAM-LDS P1 rule, goal_steps 1); the stream ends there. Commands consumed inside a '
          'decoy never breach. After response_commands (primary 10) attacker commands spent in decoys the target is hardened '
          '(incident-response time bought by deception) and can no longer be breached. Cost/engaged = total cost / total engagements. oracle_reference knows which streams have not yet '
          'reached their target (future information): an upper reference, not a policy.']
    path.write_text('\n'.join(t) + '\n', encoding='utf-8', newline='\n')


def run_all(runs, jobs):
    rows = []
    for j, job in enumerate(jobs):
        selected = [runs[r] for r in job['runs']]
        for setting, cfg in SETTINGS.items():
            for mode in MODES:
                metrics, events = episode(selected, job['seed'], cfg, mode)
                rows.append(dict(job=job, setting=setting, mode=mode, metrics=metrics,
                                 events_sha256=hashlib.sha256(canonical(events).encode()).hexdigest()))
        if (j + 1) % 30 == 0:
            print(f'{j + 1}/{len(jobs)} bundles', flush=True)
    return rows


def execute(out, bundles, repeats):
    runs, jobs = plan(bundles, repeats)
    identity = dict(manifest=manifest(), bundles=bundles, repeats=repeats, jobs=jobs)
    out.mkdir(parents=True, exist_ok=True)
    ip = out / 'MANIFEST.json'
    if ip.exists() and canonical(json.loads(ip.read_text())) != canonical(identity):
        raise ValueError('existing output identity differs; choose another --output directory')
    rows = run_all(runs, jobs)
    ip.write_text(json.dumps(identity, indent=1), encoding='utf-8', newline='\n')
    with gzip.open(out / 'rows.json.gz', 'wt', encoding='utf-8') as f:
        json.dump(rows, f, allow_nan=False)
    report(rows, out / 'SUMMARY.md')
    print(f'RULE AUDIT COMPLETE: {len(rows)} evaluations; {out}', flush=True)


def verify(out):
    m = json.loads((out / 'MANIFEST.json').read_text())
    if canonical(m['manifest']) != canonical(manifest()):
        raise ValueError('code/data/config identity mismatch')
    runs, jobs = plan(m['bundles'], m['repeats'])
    if jobs != m['jobs']:
        raise ValueError('job plan mismatch')
    with gzip.open(out / 'rows.json.gz', 'rt', encoding='utf-8') as f:
        rows = json.load(f)
    expected = {(canonical(j), s, mode) for j in jobs for s in SETTINGS for mode in MODES}
    if expected != {(canonical(r['job']), r['setting'], r['mode']) for r in rows} or len(rows) != len(expected):
        raise ValueError('missing, duplicate or unexpected results')
    for r in rows:
        metrics, events = episode([runs[i] for i in r['job']['runs']], r['job']['seed'], SETTINGS[r['setting']], r['mode'])
        if metrics != r['metrics'] or hashlib.sha256(canonical(events).encode()).hexdigest() != r['events_sha256']:
            raise ValueError('full replay mismatch')
    tmp = out / 'SUMMARY.recomputed.md'
    report(rows, tmp)
    same = tmp.read_bytes() == (out / 'SUMMARY.md').read_bytes()
    tmp.unlink()
    if not same:
        raise ValueError('summary mismatch')
    print(f'VERIFY PASS: {len(rows)} full deterministic replays and summary match', flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('stage', choices=('selftest', 'preflight', 'run', 'verify'))
    p.add_argument('--output', type=Path, default=HERE / 'results')
    p.add_argument('--bundles', type=int, default=12)
    p.add_argument('--repeats', type=int, default=3)
    a = p.parse_args()
    if a.stage == 'selftest':
        suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_mission.py')
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    if a.stage == 'preflight':
        runs, jobs = plan(a.bundles, a.repeats)
        print(f'PREFLIGHT PASS: {len(runs)} recorded attackers; {len(jobs)} bundles; {len(jobs) * len(SETTINGS) * len(MODES)} evaluations')
    if a.stage == 'run':
        execute(a.output, a.bundles, a.repeats)
    if a.stage == 'verify':
        verify(a.output)
    return 0


if __name__ == '__main__':
    sys.exit(main())
