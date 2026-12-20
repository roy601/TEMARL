"""No-training heuristic probe on S3. Uses the completed exploration pilot as paired controls."""
from __future__ import annotations
import argparse
import json
import sys
import zlib
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
INVOCATION_DIR = Path.cwd()
sys.path.insert(0, str(HERE.parent / 'exploration_pilot'))
import run_exploration as EP
import arbitration as AR
import stage0_cell as SC
import evaluate as EV
import common as C
import pool as PL
from eemarl import device as DEV
from heuristic import PredictedResponseHeuristic

RESULTS = HERE / 'results'
PROTOCOL = HERE / 'PROTOCOL.json'
SEEDS = tuple(range(5))
SETTING = 'primary_K1_dead0'
FILES = (Path(__file__), HERE / 'heuristic.py', PROTOCOL, Path(AR.__file__), Path(SC.__file__))
_LOADED = {p.name: C.paths.sha_lf(p) for p in FILES}
METRICS = ('E1', 'P1', 'depth', 'exposed', 'cost_per_bundle', 'joint_protection')


def source_guard():
    if {p.name: C.paths.sha_lf(p) for p in FILES} != _LOADED:
        raise RuntimeError('Heuristic code or protocol changed during execution')
    return {'probe': _LOADED, 'exploration': EP.T.exploration_identity(),
            'environment': C.code_identity()}


def inputs(require_encoders=False, device='cpu'):
    records = EP.checked(EP.RESULTS, require_actor=False)
    stack = C.paths.read_json(EP.RESULTS / 'RUN_STACK.json')['stack']
    if require_encoders:
        DEV.configure(device, 1)
        DEV.preflight(device)
        if EP.CL.run_stack(device) != stack:
            raise RuntimeError('Use the same device/software stack as the exploration pilot')
        EP.encoder_stack(device)
        for seed in SEEDS:
            _, rec = EP.fresh_encoder(seed, device)
            if any(records[c, a, seed]['encoder_checkpoint_sha256'] != rec['checkpoint_sha256']
                   for c in EP.CONDITIONS for a in EP.ARMS):
                raise RuntimeError(f'S3 s{seed}: encoder differs from the learned controls')
    return records, stack


def identity(seed, records):
    sources = {}
    for c in EP.CONDITIONS:
        for a in EP.ARMS:
            r = records[c, a, seed]
            p = EP.dest(EP.RESULTS, c, a, seed)
            current = C.paths.read_json(p / 'result.json')
            if current != r or C.paths.sha_file(p / ('rows_' + SETTING + '.json.gz')) != r['hashes']['rows_' + SETTING]:
                raise RuntimeError('Learned control changed during the probe')
            sources[f'{c}/{a}'] = {'identity': r['identity_sha256'],
                'row': r['hashes']['rows_' + SETTING],
                'encoder': r['encoder_checkpoint_sha256']}
    encoders = {v['encoder'] for v in sources.values()}
    if len(encoders) != 1:
        raise RuntimeError('Learned controls did not use the same encoder for this seed')
    return C.paths.fingerprint({'code': source_guard(), 'seed': seed, 'controls': sources})


def folder(root, seed):
    return Path(root) / f's{seed}'


def validate(seed, root, records, stack):
    p = folder(root, seed)
    try:
        r = C.paths.read_json(p / 'result.json')
        if r['seed'] != seed or r['identity'] != identity(seed, records) or r['stack'] != stack:
            return 'identity or stack differs'
        for name in ('rows', 'trace'):
            if C.paths.sha_file(p / (name + '.json.gz')) != r['hashes'][name]:
                return name + ' changed'
        rows, traces = [EP.CL.read_rows(p / (name + '.json.gz')) for name in ('rows', 'trace')]
        cfg, _ = C.cells.config()
        bundles = EP.CL.final_bundles(EP.CL.pilot_fold('S3'), seed, EP.CL.FINAL_REPEATS)
        why = EP.CL.check_rows(rows, [b.key for b in bundles], SETTING, bundles, cfg.goal_steps)
        why = why or SC.check_traces(traces, rows, bundles, cfg)
        if why:
            return why
        if not EP.CL.close(r['summary'], EV.summarise(rows)):
            return 'summary differs from rows'
        if r['goal_counts'] != EP.goal_counts(traces):
            return 'goal counts differ from trace'
        return None
    except (OSError, EOFError, zlib.error, KeyError, ValueError, TypeError, IndexError) as ex:
        return str(ex)


def run_one(seed, root, device, records, stack):
    why = validate(seed, root, records, stack)
    if why is None:
        print(f'skip heuristic S3 s{seed}: complete and verified', flush=True)
        return
    cfg, _ = C.cells.config()
    model, rec = EP.fresh_encoder(seed, device)
    if rec['checkpoint_sha256'] != records['baseline', 'allpos_MAPPO', seed]['encoder_checkpoint_sha256']:
        raise RuntimeError('Encoder checkpoint differs from the learned control')
    policy = PredictedResponseHeuristic(model, cfg).to(device).eval()
    bank = C.M.HistoryBank(model, C.cells.data.W, device)
    bundles = EP.CL.final_bundles(EP.CL.pilot_fold('S3'), seed, EP.CL.FINAL_REPEATS)
    ident = identity(seed, records)
    checkpoint = C.paths.REPO / rec['checkpoint']
    print(f'evaluating heuristic S3 s{seed}: {len(bundles)} paired bundles, no training', flush=True)
    rows, traces = AR.diag_evaluate(policy, bundles, bank, cfg, device=device, setting=SETTING)
    saved = EP.CL.read_rows(EP.dest(EP.RESULTS, 'baseline', 'allpos_MAPPO', seed) / ('rows_' + SETTING + '.json.gz'))
    if [tuple(r[k] if not isinstance(r[k], list) else tuple(r[k]) for k in EP.CL.KEY_FIELDS) for r in rows] != [
            tuple(r[k] if not isinstance(r[k], list) else tuple(r[k]) for k in EP.CL.KEY_FIELDS) for r in saved]:
        raise RuntimeError('Heuristic and trained policy bundles do not match')
    why = EP.CL.check_rows(rows, [b.key for b in bundles], SETTING, bundles, cfg.goal_steps)
    why = why or SC.check_traces(traces, rows, bundles, cfg)
    if why:
        raise RuntimeError(why)
    if identity(seed, records) != ident:
        raise RuntimeError('Inputs changed during evaluation')
    if C.paths.sha_file(checkpoint) != rec['checkpoint_sha256']:
        raise RuntimeError('Encoder checkpoint changed during evaluation')
    p = folder(root, seed)
    hashes = {name: EP.CL.write_rows(p / (name + '.json.gz'), data)
              for name, data in (('rows', rows), ('trace', traces))}
    summary = EV.summarise(rows)
    C.paths.write_json(p / 'result.json', {'identity': ident, 'seed': seed, 'stack': stack,
        'hashes': hashes, 'summary': summary, 'goal_counts': EP.goal_counts(traces)})
    print(f"done heuristic S3 s{seed}: E1 {summary['E1']['value']:.3f}, P1 {summary['P1']['value']:.3f}", flush=True)


def build_report(root, records, stack):
    hs = {}
    for seed in SEEDS:
        why = validate(seed, root, records, stack)
        if why is not None:
            raise RuntimeError(f'heuristic s{seed}: {why}')
        hs[seed] = C.paths.read_json(folder(root, seed) / 'result.json')
    def mean(values):
        return float(np.mean(values))
    out = {'protocol': C.paths.read_json(PROTOCOL), 'code': source_guard(), 'stack': stack,
           'heuristic': {}, 'comparisons': {}, 'goal_counts': {s: r['goal_counts'] for s, r in hs.items()},
           'identities': {s: r['identity'] for s, r in hs.items()}}
    lines = ['# S3 prediction-informed heuristic probe', '',
        'Exploratory validation evaluation, no training. Five frozen encoders, reused S3 attack chains, synthetic concurrency. '
        'The heuristic uses declared simulator payoffs and costs. Its score is predicted immediate engagement minus cost, '
        'not a protection or full-return objective. All five paired differences are shown without a significance or PASS claim.', '',
        '| Method | E1 | P1 | Depth | Exposure | Cost/bundle | Joint protection |', '|---|---|---|---|---|---|---|']
    out['heuristic'] = {m: mean([hs[s]['summary'][m]['value'] for s in SEEDS]) for m in METRICS}
    lines.append('| Heuristic | ' + ' | '.join(f"{out['heuristic'][m]:.4f}" for m in METRICS) + ' |')
    for c in EP.CONDITIONS:
        for a in EP.ARMS:
            name = f'{c}/{a}'
            values = {m: mean([records[c, a, s]['final'][SETTING][m]['value'] for s in SEEDS]) for m in METRICS}
            lines.append(f'| {name} | ' + ' | '.join(f'{values[m]:.4f}' for m in METRICS) + ' |')
            contrasts = {m: [hs[s]['summary'][m]['value'] - records[c, a, s]['final'][SETTING][m]['value'] for s in SEEDS] for m in METRICS}
            out['comparisons'][name] = {'control_means': values, 'heuristic_minus_control': contrasts}
    for name, result in out['comparisons'].items():
        lines += ['', f'## Heuristic minus {name}', '', '| Metric | Mean | Seeds ' + ' / '.join(map(str, SEEDS)) + ' |', '|---|---|---|']
        for m, ds in result['heuristic_minus_control'].items():
            lines.append(f'| {m} | {mean(ds):+.4f} | ' + ' / '.join(f'{d:+.4f}' for d in ds) + ' |')
    from eemarl.envs.rules import ACTIONS
    lines += ['', '## Heuristic proposals at goal-threatening decisions', '', '| Seed | Decisions | ' + ' | '.join(ACTIONS) + ' |', '|---|---|' + '---|' * 6]
    for seed, r in hs.items():
        counts = r['goal_counts']['proposed']
        lines.append(f'| {seed} | {sum(counts)} | ' + ' | '.join(map(str, counts)) + ' |')
    lines += ['', 'Goal flags are used only for retrospective reporting. Actors never receive them. '
        'No actual next command, target, hidden exposure, or random draw is read by the heuristic. '
        'Same-zone commands share one response, and ordinary K=1 arbitration applies. '
        'This one rule ignores future exposure and partner value; weak performance does not rule out other heuristics. '
        'Good evaluation performance would motivate a separate training-only imitation experiment; it does not establish that warm-start will help.']
    return json.loads(json.dumps(out)), '\n'.join(lines) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command', choices=('selftest', 'preflight', 'run', 'report', 'verify'))
    ap.add_argument('--device', choices=('cpu', 'cuda'), default='cuda')
    ap.add_argument('--root', type=Path, default=RESULTS)
    args = ap.parse_args(argv)
    args.root = (INVOCATION_DIR / args.root).resolve()
    if args.command == 'selftest':
        import unittest
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_heuristic'))
        return int(not result.wasSuccessful() or bool(result.skipped))
    records, stack = inputs(args.command in ('preflight', 'run'), args.device)
    if args.command in ('preflight', 'run'):
        print(f'PREFLIGHT PASS: {len(records)} learned controls and {len(SEEDS)} fresh encoders verified', flush=True)
    if args.command == 'run':
        with PL.single_writer(args.root / 'run.lock'):
            for seed in SEEDS:
                run_one(seed, args.root, args.device, records, stack)
            data, text = build_report(args.root, records, stack)
            C.paths.write_json(args.root / 'summary.json', data)
            (args.root / 'SUMMARY.md').write_text(text, encoding='utf-8')
            print(text)
    if args.command in ('report', 'verify'):
        data, text = build_report(args.root, records, stack)
        if args.command == 'verify':
            if C.paths.read_json(args.root / 'summary.json') != data or (args.root / 'SUMMARY.md').read_text(encoding='utf-8') != text:
                raise RuntimeError('Summary is stale or modified')
            print(f'VERIFY PASS: {len(SEEDS)} heuristic evaluations and all paired controls verified')
        else:
            with PL.single_writer(args.root / 'run.lock'):
                # Re-read under the writer lock; another run may have completed since the first read.
                data, text = build_report(args.root, records, stack)
                C.paths.write_json(args.root / 'summary.json', data)
                (args.root / 'SUMMARY.md').write_text(text, encoding='utf-8')
                print(text)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
