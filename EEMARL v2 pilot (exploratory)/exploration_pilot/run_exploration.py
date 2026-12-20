"""20-cell S3 exploration pilot. Run selftest, preflight, smoke, run, report, verify."""
from __future__ import annotations
import argparse
from contextlib import contextmanager
from functools import partial
import json
import sys
import tempfile
from types import SimpleNamespace
from pathlib import Path
INVOCATION_DIR = Path.cwd()
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'communication'))
import arbitration as AR
import cell as CL
import common as C
import pool as PL
import exploration_train as T
import evaluate as EV
from eemarl import device as DEV
from eemarl.encoders import registry

RESULTS = HERE / 'results'
CONDITIONS = ('baseline', 'schedule')
ARMS = ('allpos_MAPPO', 'allpos_IPPO')
SEEDS = tuple(range(5))
FOLD = 'S3'
PROTOCOL = HERE / 'PROTOCOL.json'
ENCODER_HOME = C.paths.RESULTS / 'exploration_pilot'
ENCODER_RECORDS = ENCODER_HOME / 'encoders'
ENCODER_TRAINED = ENCODER_HOME / 'encoders_trained'


def production_design():
    return CL.design_of({'enc_root': str(ENCODER_RECORDS)})


def fresh_encoder(seed, device):
    fold = CL.pilot_fold(FOLD)
    rec = C.paths.read_json(registry.record_path('allpos', FOLD, seed, ENCODER_RECORDS))
    if rec['update_cap'] != C.cells.R.ENCODER_BUDGET['allpos'] or rec['test_used']:
        raise RuntimeError('Encoder is not a full-protocol training/validation-only encoder')
    checkpoint = (C.paths.REPO / rec['checkpoint']).resolve()
    if not checkpoint.is_relative_to(ENCODER_TRAINED.resolve()):
        raise RuntimeError('Expected the new exploration encoder checkpoint')
    CL.encoder_sha(C.arms.get('allpos_MAPPO'), FOLD, seed, ENCODER_RECORDS, fold)
    return registry.load('allpos', fold, seed, device, out_root=ENCODER_RECORDS)


def encoder_stack(device, write=False):
    p = ENCODER_HOME / 'STACK.json'
    current = {'stack': CL.run_stack(device)}
    if p.exists() and C.paths.read_json(p) != current:
        raise RuntimeError('Fresh encoder stack differs. Use the device/software stack that trained these encoders.')
    if write and not p.exists():
        C.paths.write_json(p, current)


def train_encoders(device, root):
    DEV.configure(device, 1)
    print('Encoder device', DEV.preflight(device), flush=True)
    with PL.single_writer(Path(root) / 'run.lock'), PL.single_writer(ENCODER_HOME / 'writer.lock'):
        locks(root, device, write=True)
        encoder_stack(device, write=True)
        for seed in SEEDS:
            try:
                _, rec = fresh_encoder(seed, device)
                print(f'skip encoder S3 s{seed}: complete, verified', flush=True)
            except (OSError, ValueError, KeyError, RuntimeError):
                print(f'Training full-protocol encoder S3 s{seed}; validation BCE selects checkpoint', flush=True)
                rec = registry.adopt('allpos', CL.pilot_fold(FOLD), seed, device, train_missing=True,
                    out_root=ENCODER_RECORDS, train_root=ENCODER_TRAINED)
                fresh_encoder(seed, device)
                print(f'encoder S3 s{seed}: {rec["updates_completed"]} updates, best {rec["best_update"]}', flush=True)
            T.exploration_identity()
        print('ENCODERS PASS: all five fresh full-protocol encoders are available', flush=True)


@contextmanager
def binding(condition, capture=None):
    """Inject the new trainer into the existing cell lifecycle inside one sequential worker."""
    old = CL.TR
    def train(*args, **kw):
        res = T.train(*args, **kw, condition=condition)
        if capture is not None:
            capture.update(res)
        return res
    CL.TR = SimpleNamespace(HP=T.HP, BUDGET=T.BUDGET, SELECT_REPEATS=T.SELECT_REPEATS,
                           train=train, run_identity=partial(T.run_identity, condition=condition))
    try:
        yield
    finally:
        CL.TR = old


def dest(root, condition, arm, seed):
    return CL.cell_dir(arm, FOLD, seed, Path(root) / condition)


def goal_counts(traces):
    counts = {x: [0] * 6 for x in ('proposed', 'unengaged', 'exposed_before')}
    for tr in traces:
        eligible = {s['slot'] for s in tr['streams'] if s['p1']}
        for c in tr['cmds']:
            if c[AR.COL['slot']] not in eligible or not c[AR.COL['threat']] or c[AR.COL['ag']] < 0:
                continue
            action = c[AR.COL['prop']]
            counts['proposed'][action] += 1
            counts['unengaged'][action] += int(not c[AR.COL['engaged']])
            counts['exposed_before'][action] += int(c[AR.COL['burned_before']])
    return counts


def status(condition, arm, seed, root, design=None, stack=None, require_actor=False):
    design = production_design() if design is None else design
    with binding(condition):
        st = CL.cell_status(arm, FOLD, seed, Path(root) / condition, design,
                            stack=stack, require_actor=require_actor)
    if st != 'complete':
        return st
    try:
        p = dest(root, condition, arm, seed)
        r = C.paths.read_json(p / 'result.json')
        if r['exploration_condition'] != condition:
            return 'invalid: another exploration condition'
        for name in ('training_diagnostics', 'goal_trace'):
            f = p / (name + '.json.gz')
            if C.paths.sha_file(f) != r['exploration_hashes'][name]:
                return 'invalid: changed ' + name
        dg = CL.read_rows(p / 'training_diagnostics.json.gz')
        budget = CL.design_of(design)['budget']
        hp = CL.design_of(design)['hp']
        if len(dg) != r['n_updates'] or dg[-1]['commands'] != r['commands_achieved']:
            return 'invalid: incomplete training diagnostics'
        previous = 0
        for i, x in enumerate(dg, 1):
            if (x['update'] != i or x['commands'] != previous + x['commands_this_update']
                    or not CL.close(x['entropy_coef'], T.entropy_coefficient(condition, previous, budget, hp['entropy_coef']))):
                return 'invalid: entropy schedule or diagnostic progress'
            if (sum(x['proposed_count']) != hp['n_envs'] * hp['rollout_len'] * 4
                    or not CL.close(sum(x['mean_response_probability']), 1.0, tol=1e-5)):
                return 'invalid: action diagnostics'
            previous = x['commands']
        cfg, _ = C.cells.config()
        bundles = CL.final_bundles(CL.pilot_fold(FOLD), seed, CL.design_of(design)['final_repeats'])
        traces = CL.read_rows(p / 'goal_trace.json.gz')
        rows = CL.read_rows(p / 'rows_primary_K1_dead0.json.gz')
        import stage0_cell as SC
        why = SC.check_traces(traces, rows, bundles, cfg)
        if why or goal_counts(traces) != r['goal_counts']:
            return 'invalid: goal trace differs from evaluation ' + str(why)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as ex:
        return f'invalid: {ex}'
    return 'complete'


def run_cell(condition, arm, seed, device='cpu', root=RESULTS, design=None, stop_after_update=None):
    design = production_design() if design is None else design
    capture = {}
    root = Path(root)
    p = dest(root, condition, arm, seed)
    def heartbeat(**kw):
        PL.try_write_heartbeat(root / 'heartbeat' / f'{condition}_{arm}_{seed}.json', **kw)
    with binding(condition, capture):
        r = CL.run_cell(arm, FOLD, seed, device, root / condition, design,
                        stop_after_update=stop_after_update, heartbeat=heartbeat)
        cfg, _ = C.cells.config()
        fb = CL.final_bundles(CL.pilot_fold(FOLD), seed, CL.design_of(design)['final_repeats'])
        rows, traces = AR.diag_evaluate(capture['actor'], fb, capture['bank'], cfg, device=device,
                                        setting='primary_K1_dead0')
        saved = CL.read_rows(p / 'rows_primary_K1_dead0.json.gz')
        if CL.paths._clean(rows) != saved:
            raise RuntimeError('Goal replay differs from final evaluation')
        T.exploration_identity()
        r['pilot'] = 'S3 exploration pilot 1.0'
        r['exploration_condition'] = condition
        r['goal_counts'] = goal_counts(traces)
        r['exploration_hashes'] = {
            'training_diagnostics': CL.write_rows(p / 'training_diagnostics.json.gz', capture['diagnostics']),
            'goal_trace': CL.write_rows(p / 'goal_trace.json.gz', traces)}
        C.paths.write_json(p / 'result.json', r)
    return r


def plan():
    return [(c, a, s) for c in CONDITIONS for a in ARMS for s in SEEDS]


def job(item):
    condition, arm, seed, device, root, design = item
    DEV.configure(device, 1)
    root = Path(root)
    with PL.single_writer(dest(root, condition, arm, seed) / 'resume' / 'writer.lock'):
        stack = C.paths.read_json(root / 'RUN_STACK.json')['stack']
        st = status(condition, arm, seed, root, design, stack=stack, require_actor=True)
        if st == 'complete':
            return 'skip', f'skip {condition} {arm} s{seed}'
        r = run_cell(condition, arm, seed, device, root, design)
        final = r['final']['primary_K1_dead0']
        return 'done', f"done {condition} {arm} s{seed} E1 {final['E1']['value']:.3f} P1 {final['P1']['value']:.3f}"


def locks(root, device, write=False):
    root = Path(root)
    want = {'stack': CL.run_stack(device), 'protocol': C.paths.read_json(PROTOCOL),
            'protocol_sha': C.paths.sha_lf(PROTOCOL)}
    for name, fields in (('RUN_STACK.json', ['stack']), ('PROTOCOL_LOCK.json', ['protocol', 'protocol_sha'])):
        f = root / name
        if f.exists():
            saved = C.paths.read_json(f)
            if saved != {k: want[k] for k in fields}:
                raise RuntimeError(f'{f}: stack or protocol differs. Use the original settings or a new results root.')
        elif write:
            C.paths.write_json(f, {k: want[k] for k in fields})
    return want['stack']


def preflight(device, root):
    DEV.configure(device, 1)
    print('Device', DEV.preflight(device), flush=True)
    locks(root, device)
    encoder_stack(device)
    for seed in SEEDS:
        fresh_encoder(seed, device)
        print(f'encoder allpos S3 s{seed}: loaded and verified', flush=True)
    print('PREFLIGHT PASS: 5 full-budget encoders; 20 new training cells', flush=True)


def checked(root, require_actor=False):
    root = Path(root)
    stack = C.paths.read_json(root / 'RUN_STACK.json')['stack']
    lk = C.paths.read_json(root / 'PROTOCOL_LOCK.json')
    if lk != dict(protocol=C.paths.read_json(PROTOCOL), protocol_sha=C.paths.sha_lf(PROTOCOL)):
        raise RuntimeError('Protocol lock differs')
    records = {}
    for c, a, s in plan():
        st = status(c, a, s, root, stack=stack, require_actor=require_actor)
        if st != 'complete':
            raise RuntimeError(f'{c} {a} s{s}: {st}')
        records[c, a, s] = C.paths.read_json(dest(root, c, a, s) / 'result.json')
    return records


def make_report(root, require_actor=False):
    import numpy as np
    records = checked(root, require_actor)
    metrics = ('E1', 'P1', 'depth', 'exposed', 'cost_per_bundle')
    out = {'protocol_sha': C.paths.sha_lf(PROTOCOL), 'arms': {}, 'paired': {}}
    lines = ['# S3 exploration pilot', '',
             'Exploratory validation results. One fold, five seeds, synthetic concurrency. All five paired differences are reported; no significance or automatic PASS claim.', '',
             '| Condition | Arm | E1 | P1 | Depth | Exposure | Cost/bundle |', '|---|---|---|---|---|---|---|']
    for c in CONDITIONS:
        for a in ARMS:
            vals = {m: float(np.mean([records[c, a, s]['final']['primary_K1_dead0'][m]['value'] for s in SEEDS])) for m in metrics}
            out['arms'][f'{c}/{a}'] = vals
            lines.append(f'| {c} | {a} | ' + ' | '.join(f'{vals[m]:.4f}' for m in metrics) + ' |')
    for a in ARMS:
        out['paired'][a] = {m: [records['schedule', a, s]['final']['primary_K1_dead0'][m]['value'] - records['baseline', a, s]['final']['primary_K1_dead0'][m]['value'] for s in SEEDS] for m in metrics}
        lines += ['', f'## Schedule minus baseline, {a}', '', '| Metric | Mean | Seeds ' + ' / '.join(map(str, SEEDS)) + ' |', '|---|---|---|']
        for m, ds in out['paired'][a].items():
            lines.append(f'| {m} | {np.mean(ds):+.4f} | ' + ' / '.join(f'{v:+.4f}' for v in ds) + ' |')
    out['goal_counts'] = {f'{c}/{a}/s{s}': r['goal_counts'] for (c, a, s), r in records.items()}
    from eemarl.envs.rules import ACTIONS
    lines += ['', '## Goal-threatening decisions by proposed response', '',
              '| Condition | Arm | Decisions | ' + ' | '.join(ACTIONS) + ' |',
              '|---|---|---|' + '---|' * 6]
    for c in CONDITIONS:
        for a in ARMS:
            counts = [sum(records[c, a, s]['goal_counts']['proposed'][i] for s in SEEDS) for i in range(6)]
            lines.append(f'| {c} | {a} | {sum(counts)} | ' + ' | '.join(map(str, counts)) + ' |')
    out['training_behavior'] = {}
    lines += ['', '## Training exploration', '',
              '| Condition | Arm | Early entropy | Late entropy | Early ordinary/low share, sighted | Late ordinary/low share, sighted |',
              '|---|---|---|---|---|---|']
    for c in CONDITIONS:
        for a in ARMS:
            values = {'early_entropy': [], 'late_entropy': [], 'early_ordinary_low': [], 'late_ordinary_low': []}
            for seed in SEEDS:
                dg = CL.read_rows(dest(root, c, a, seed) / 'training_diagnostics.json.gz')
                budget = records[c, a, seed]['budget_commands']
                for phase in ('early', 'late'):
                    part = [x for x in dg if (x['commands'] <= .25 * budget if phase == 'early' else x['commands'] >= .75 * budget)]
                    if part:
                        values[phase + '_entropy'].append(float(np.mean([x['entropy'] for x in part])))
                        total = sum(sum(x['sighted_proposed_count']) for x in part)
                        if total:
                            values[phase + '_ordinary_low'].append(sum(sum(x['sighted_proposed_count'][:2]) for x in part) / total)
            avg = {key: float(np.mean(v)) if v else None for key, v in values.items()}
            out['training_behavior'][f'{c}/{a}'] = avg
            fmt = lambda v: 'N/A' if v is None else f'{v:.4f}'
            lines.append(f'| {c} | {a} | ' + ' | '.join(fmt(avg[k]) for k in ('early_entropy', 'late_entropy', 'early_ordinary_low', 'late_ordinary_low')) + ' |')

    lines += ['', 'Goal-response counts for every cell are in summary.json; complete training curves, response probabilities, proposed/executed usage and conditional team reward are in each training_diagnostics.json.gz.',
              'Conditional team reward is an association with a joint action, not individual action credit. Goal-response counts also depend on the trajectories reached.']
    return out, '\n'.join(lines) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command', choices=('selftest', 'encoders', 'preflight', 'smoke', 'run', 'report', 'verify'))
    ap.add_argument('--device', choices=('cpu', 'cuda'), default='cuda')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--root', type=Path, default=RESULTS)
    ap.add_argument('--require-actor', action='store_true')
    a = ap.parse_args(argv)
    if a.workers < 1:
        ap.error('workers must be positive')
    a.root = (INVOCATION_DIR / a.root).resolve()
    if a.command == 'selftest':
        import unittest
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_exploration'))
        return int(not result.wasSuccessful() or bool(result.skipped))
    if a.command == 'encoders':
        train_encoders(a.device, a.root)
        return 0
    if a.command == 'smoke':
        smoke(a.device)
        return 0
    if a.command in ('preflight', 'run'):
        preflight(a.device, a.root)
    if a.command == 'run':
        with PL.single_writer(a.root / 'run.lock'):
            locks(a.root, a.device, write=True)
            log = a.root / 'run.log'
            def report(kind, msg):
                print(msg, flush=True)
                with log.open('a', encoding='utf-8') as fh:
                    fh.write(f'{kind} {msg}\n')
            jobs = [(c, arm, s, a.device, str(a.root), production_design()) for c, arm, s in plan()]
            names = [f'{c}/{arm}/s{s}' for c, arm, s in plan()]
            tally = PL.run_jobs(jobs, 'run_exploration:job', a.workers, report, names=names,
                heartbeat_of=lambda i: a.root / 'heartbeat' / f'{jobs[i][0]}_{jobs[i][1]}_{jobs[i][2]}.json',
                status_every=60, extra_paths=[str(HERE)])
            T.exploration_identity()
            if tally['failed']:
                return 1
        a.command = 'report'
    if a.command in ('report', 'verify'):
        data, text = make_report(a.root, a.require_actor)
        if a.command == 'verify':
            if C.paths.read_json(a.root / 'summary.json') != data or (a.root / 'SUMMARY.md').read_text(encoding='utf-8') != text:
                raise RuntimeError('Report is stale or edited')
            print(f'VERIFY PASS: {len(plan())}/{len(plan())} cells, rows, diagnostics, goal traces and report verified')
        else:
            C.paths.write_json(a.root / 'summary.json', data)
            (a.root / 'SUMMARY.md').write_text(text, encoding='utf-8')
            print(text)
    return 0


def smoke(device):
    DEV.configure(device, 1)
    DEV.preflight(device)
    design = CL.design_of({'budget': 600, 'hp': dict(CL.TINY_HP), 'select_repeats': 1, 'final_repeats': 1, 'enc_root': str(ENCODER_RECORDS)})
    encoder_stack(device)
    fresh_encoder(0, device)
    import tempfile
    with tempfile.TemporaryDirectory(prefix='exploration_smoke_') as td:
        root = Path(td)
        for c in CONDITIONS:
            for a in ARMS:
                r = run_cell(c, a, 0, device, root, design)
                st = status(c, a, 0, root, design, require_actor=True, stack=CL.run_stack(device))
                if st != 'complete':
                    raise RuntimeError(st)
                print(f'SMOKE {c} {a}: {r["n_updates"]} updates, valid', flush=True)
        for c, arm in (('baseline', 'allpos_MAPPO'), ('schedule', 'allpos_IPPO')):
            try:
                run_cell(c, arm, 0, device, root/'resumed', design, stop_after_update=1)
            except T.Interrupted:
                pass
            else:
                raise RuntimeError('Smoke interruption did not occur')
            resumed = run_cell(c, arm, 0, device, root/'resumed', design)
            plain = C.paths.read_json(dest(root, c, arm, 0)/'result.json')
            if (resumed['actor_pt_sha256'] != plain['actor_pt_sha256']
                    or resumed['final'] != plain['final'] or resumed['exploration_hashes'] != plain['exploration_hashes']):
                raise RuntimeError('Device smoke resume differs')
            print(f'SMOKE resume {c} {arm}: identical', flush=True)
    print('SMOKE PASS')


if __name__ == '__main__':
    raise SystemExit(main())
