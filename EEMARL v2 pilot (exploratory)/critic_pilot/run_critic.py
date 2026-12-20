"""S3 MAPPO critic input pilot: five full-local/global cells plus five matched-width controls."""
from __future__ import annotations
import argparse
from contextlib import nullcontext
import json
from pathlib import Path
import sys
import tempfile
import numpy as np
import torch
HERE = Path(__file__).resolve().parent
INVOCATION_DIR = Path.cwd()
import critic_inputs as CI
EP, C = CI.EP, CI.C
CL, PL, DEV = EP.CL, EP.PL, EP.DEV
MODES, SEEDS = CI.MODES, tuple(range(5))
ARM, CONDITION = 'allpos_MAPPO', 'schedule'
SETTING = 'primary_K1_dead0'
RESULTS = HERE / 'results'
PROTOCOL = HERE / 'PROTOCOL.json'
METRICS = ('E1', 'P1', 'depth', 'exposed', 'cost_per_bundle', 'joint_protection')


def plan():
    return [(mode, seed) for mode in MODES for seed in SEEDS]


def dest(root, mode, seed):
    return EP.dest(Path(root) / mode, CONDITION, ARM, seed)


def parameter_counts():
    with torch.random.fork_rng(devices=[]):
        return {str(d): sum(p.numel() for p in C.M.Critic(d).parameters())
                for d in (CI.BASE_DIM, CI.FULL_DIM)}


def control_signature(controls):
    return {f'{c}/{a}/s{s}': {'identity': r['identity_sha256'],
            'encoder': r['encoder_checkpoint_sha256'], 'primary_rows': r['hashes']['rows_' + SETTING]}
            for (c, a, s), r in controls.items()}


def locks(root, stack, controls, write=False):
    want = {'stack': stack, 'protocol': C.paths.read_json(PROTOCOL), 'source': CI.code_identity(),
            'controls': C.paths.fingerprint(control_signature(controls))}
    p = Path(root) / 'RUN_LOCK.json'
    if p.exists() and C.paths.read_json(p) != want:
        raise RuntimeError('Critic run stack, protocol, source or controls differ; use the original setup or another results root.')
    if write and not p.exists():
        C.paths.write_json(p, want)
    return want


def controls_checked():
    return EP.checked(EP.RESULTS, require_actor=False)


def preflight(root, device):
    DEV.configure(device, 1)
    print('Device:', DEV.preflight(device), flush=True)
    controls = controls_checked()
    stack = C.paths.read_json(EP.RESULTS / 'RUN_STACK.json')['stack']
    if CL.run_stack(device) != stack:
        raise RuntimeError('Device/software/threads differ from the completed PC 2 exploration pilot.')
    EP.encoder_stack(device)
    for s in SEEDS:
        _, rec = EP.fresh_encoder(s, device)
        if any(controls[c, a, s]['encoder_checkpoint_sha256'] != rec['checkpoint_sha256']
               for c in EP.CONDITIONS for a in EP.ARMS):
            raise RuntimeError(f'Encoder S3 s{s} differs from the controls')
        print(f'encoder S3 s{s}: verified', flush=True)
    locks(root, stack, controls)
    print(f'PREFLIGHT PASS: {len(controls)} old controls; {len(plan())} NEW cells; critic width {CI.FULL_DIM}', flush=True)
    return controls, stack


def status(mode, seed, root, design=None, stack=None, require_actor=False):
    if mode not in MODES:
        raise ValueError('Unknown critic mode')
    with CI.binding(mode):
        st = EP.status(CONDITION, ARM, seed, Path(root) / mode, design,
                       stack=stack, require_actor=require_actor)
    if st != 'complete':
        return st
    try:
        r = C.paths.read_json(dest(root, mode, seed) / 'result.json')
        if (r['critic_mode'] != mode or r['critic_source'] != CI.code_identity()
                or r['critic_width'] != CI.FULL_DIM
                or r['critic_parameters'] != parameter_counts()[str(CI.FULL_DIM)]):
            return 'invalid: critic mode/source/width/parameters differ'
    except (OSError, KeyError, ValueError, TypeError) as ex:
        return 'invalid: ' + str(ex)
    return 'complete'


def run_cell(mode, seed, device='cpu', root=RESULTS, design=None, stop_after_update=None):
    capture = {}
    with CI.binding(mode, capture):
        r = EP.run_cell(CONDITION, ARM, seed, device, Path(root) / mode, design,
                        stop_after_update=stop_after_update)
    r.update(critic_mode=mode, critic_source=CI.code_identity(), critic_width=CI.FULL_DIM,
             critic_parameters=sum(p.numel() for p in capture['critic'].parameters()))
    C.paths.write_json(dest(root, mode, seed) / 'result.json', r)
    return r


def job(item):
    mode, seed, device, root, design = item
    DEV.configure(device, 1)
    root = Path(root)
    lock = C.paths.read_json(root / 'RUN_LOCK.json')
    if lock['source'] != CI.code_identity() or lock['stack'] != CL.run_stack(device):
        raise RuntimeError('Worker source or stack differs from the run lock')
    with PL.single_writer(dest(root, mode, seed) / 'resume' / 'writer.lock'):
        st = status(mode, seed, root, design, stack=lock['stack'], require_actor=True)
        if st == 'complete':
            return 'skip', f'skip complete {mode} S3 s{seed}'
        print(f'START {mode} S3 s{seed}: {st}', flush=True)
        r = run_cell(mode, seed, device, root, design)
        st = status(mode, seed, root, design, stack=lock['stack'], require_actor=True)
        if st != 'complete':
            raise RuntimeError(st)
        v = r['final'][SETTING]
        return 'done', f"done {mode} S3 s{seed}: E1 {v['E1']['value']:.3f}, P1 {v['P1']['value']:.3f}"


def checked(root, require_actor=False, design=None):
    stack = C.paths.read_json(Path(root) / 'RUN_LOCK.json')['stack']
    records, tally, errors = {}, {'complete': 0, 'missing': 0, 'invalid': 0}, []
    for mode, s in plan():
        st = status(mode, s, root, design, stack, require_actor)
        if st != 'complete':
            tally['missing' if st == 'missing' else 'invalid'] += 1
            errors.append(f'{mode} s{s}: {st}')
        else:
            tally['complete'] += 1
            records[mode, s] = C.paths.read_json(dest(root, mode, s) / 'result.json')
    print(f'planned {len(plan())} | complete {tally["complete"]} | missing {tally["missing"]} | invalid {tally["invalid"]}', flush=True)
    if errors:
        raise RuntimeError('Incomplete critic pilot:\n' + '\n'.join(errors))
    return records


def make_report(root, controls, require_actor=False, design=None):
    stack = C.paths.read_json(Path(root) / 'RUN_LOCK.json')['stack']
    locks(root, stack, controls)
    records = checked(root, require_actor, design)
    methods = {mode: [records[mode, s] for s in SEEDS] for mode in MODES}
    methods.update({f'existing_schedule/{a}': [controls[CONDITION, a, s] for s in SEEDS] for a in EP.ARMS})
    def means(rs):
        return {m: float(np.mean([r['final'][SETTING][m]['value'] for r in rs])) for m in METRICS}
    out = {'protocol': C.paths.read_json(PROTOCOL), 'source': CI.code_identity(),
           'stack': stack, 'controls': control_signature(controls), 'methods': {}, 'contrasts': {},
           'parameter_counts': parameter_counts()}
    lines = ['# S3 MAPPO critic input pilot', '',
        'Exploratory validation only, one reused fold, five seeds, synthetic two-stream concurrency. '
        'Actor, reward, entropy/cost schedule, budget, selection rule and final draws are unchanged. '
        'Primary contrast: local_global minus padded_control (same critic width/parameter count). '
        'No automatic PASS, significance, superiority or guaranteed improvement claim.', '',
        '| Method | E1 | P1 | Depth | Exposure | Cost/bundle | Joint protection |', '|---|---|---|---|---|---|---|']
    for name, rs in methods.items():
        out['methods'][name] = means(rs)
        lines.append('| ' + name + ' | ' + ' | '.join(f'{out["methods"][name][m]:.4f}' for m in METRICS) + ' |')
    for other in ('padded_control', 'existing_schedule/allpos_MAPPO', 'existing_schedule/allpos_IPPO'):
        ds = {m: [records['local_global', s]['final'][SETTING][m]['value'] - methods[other][i]['final'][SETTING][m]['value']
                  for i, s in enumerate(SEEDS)] for m in METRICS}
        out['contrasts'][other] = ds
        lines += ['', f'## local_global minus {other}', '', '| Metric | Mean | Seeds ' + ' / '.join(map(str, SEEDS)) + ' |', '|---|---|---|']
        for m, values in ds.items():
            lines.append(f'| {m} | {np.mean(values):+.4f} | ' + ' / '.join(f'{v:+.4f}' for v in values) + ' |')
    lines += ['', '## Critic learning diagnostics (final update, descriptive)', '',
              '| Mode | Seed | Explained variance | Value loss | Critic gradient norm |', '|---|---|---|---|---|']
    out['critic_diagnostics'] = {}
    for (mode, s), r in records.items():
        d = r['diagnostics_last']
        vals = {k: d[k] for k in ('explained_variance', 'loss_v', 'grad_norm_critic')}
        out['critic_diagnostics'][f'{mode}/s{s}'] = vals
        lines.append(f'| {mode} | {s} | ' + ' | '.join('N/A' if x is None else f'{x:.4f}' for x in vals.values()) + ' |')
    lines += ['', f'Original critic width {CI.BASE_DIM}; both new critics width {CI.FULL_DIM}. '
        'The padded control has the original input plus zeros, not extra local information. '
        'A benefit over the padded control supports the value of the added input bundle, not specifically denial feedback alone. '
        'Old-critic comparisons also change input-layer size and initialisation. '
        'P1/exposure/joint protection are fractions. E1/depth are per stream; cost is per bundle. '
        'Selection uses the same validation attacks and E1-first rule; repeats are not independent attacks. '
        'No communication or new protection reward is evaluated here.']
    return json.loads(json.dumps(out)), '\n'.join(lines) + '\n'


def write_report(root, controls, require_actor=False, design=None):
    data, text = make_report(root, controls, require_actor, design)
    C.paths.write_json(Path(root) / 'summary.json', data)
    (Path(root) / 'SUMMARY.md').write_text(text, encoding='utf-8')
    print(text)


def smoke(device, smoke_encoder=False):
    DEV.configure(device, 1)
    DEV.preflight(device)
    if smoke_encoder:
        import pilot as CT
        enc_root = CT.ensure_smoke_encoder('S3', 0)
    else:
        EP.fresh_encoder(0, device)
        enc_root = EP.ENCODER_RECORDS
    design = CL.design_of(dict(budget=400, hp=dict(CL.TINY_HP), select_repeats=1,
                               final_repeats=1, enc_root=str(enc_root)))
    with tempfile.TemporaryDirectory(prefix='critic_smoke_') as td:
        root = Path(td)
        untrained = []
        for mode in MODES:
            plain = run_cell(mode, 0, device, root / 'plain', design)
            try:
                run_cell(mode, 0, device, root / 'cut', design, stop_after_update=1)
            except EP.T.Interrupted:
                pass
            else:
                raise RuntimeError('Smoke did not interrupt')
            resumed = run_cell(mode, 0, device, root / 'cut', design)
            if any(plain[k] != resumed[k] for k in ('actor_pt_sha256', 'final', 'exploration_hashes')):
                raise RuntimeError('Smoke resume differs: ' + mode)
            why = status(mode, 0, root / 'cut', design, CL.run_stack(device), True)
            if why != 'complete':
                raise RuntimeError(why)
            untrained.append(plain['untrained_validation'])
            print(f'SMOKE {mode}: resume actor, episode rows and diagnostics identical', flush=True)
        if untrained[0] != untrained[1]:
            raise RuntimeError('Untrained actor evaluations differ between critic conditions')
    print('SMOKE PASS', flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command', choices=('selftest', 'preflight', 'smoke', 'run', 'report', 'verify'))
    ap.add_argument('--device', choices=('cpu', 'cuda'), default='cuda')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--root', type=Path, default=RESULTS)
    ap.add_argument('--require-actor', action='store_true')
    ap.add_argument('--smoke-encoder', action='store_true')
    a = ap.parse_args(argv)
    if a.workers < 1:
        ap.error('workers must be positive')
    if a.smoke_encoder and a.command != 'smoke':
        ap.error('--smoke-encoder is for smoke only')
    a.root = (INVOCATION_DIR / a.root).resolve()
    if a.command == 'selftest':
        import unittest
        res = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_critic'))
        return int(not res.wasSuccessful() or bool(res.skipped))
    if a.command == 'smoke':
        smoke(a.device, a.smoke_encoder)
        return 0
    if a.command in ('preflight', 'run'):
        controls, stack = preflight(a.root, a.device)
    else:
        controls = controls_checked()
        if not (a.root / 'RUN_LOCK.json').exists():
            raise RuntimeError('Critic run has not started: 0 of 10 cells; RUN_LOCK.json missing')
    if a.command == 'run':
        with PL.single_writer(a.root / 'run.lock'):
            locks(a.root, stack, controls, write=True)
            log = a.root / 'run.log'
            def report(kind, msg):
                print(msg, flush=True)
                with log.open('a', encoding='utf-8') as fh:
                    fh.write(f'{kind} {msg}\n')
            design = EP.production_design()
            jobs = [(m, s, a.device, str(a.root), design) for m, s in plan()]
            tally = PL.run_jobs(jobs, 'run_critic:job', a.workers, report,
                names=[f'{m}/S3/s{s}' for m, s in plan()],
                heartbeat_of=lambda i: Path(jobs[i][3]) / jobs[i][0] / 'heartbeat' / f'{CONDITION}_{ARM}_{jobs[i][1]}.json',
                status_every=30, extra_paths=[str(HERE)])
            CI.code_identity()
            if tally['failed']:
                return 1
            controls = controls_checked()  # detect changed controls before reporting
            write_report(a.root, controls, True)
        return 0
    if a.command == 'report':
        with PL.single_writer(a.root / 'run.lock'):
            write_report(a.root, controls, a.require_actor)
    elif a.command == 'verify':
        data, text = make_report(a.root, controls, a.require_actor)
        if (C.paths.read_json(a.root / 'summary.json') != data
                or (a.root / 'SUMMARY.md').read_text(encoding='utf-8') != text):
            raise RuntimeError('Summary is stale or modified')
        print('VERIFY PASS: every planned critic cell, controls and report valid', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
