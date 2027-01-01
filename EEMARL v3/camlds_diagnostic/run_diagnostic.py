"""One pipeline for tests, encoders, rule audit, eight combinations and exact replay."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from collections import Counter
from pathlib import Path
import shutil
import time
import numpy as np
import torch
from common import C, CFG, HERE, OUT, ENC, REPO, ARCHS, HP, manifest, identity, inventory, fold, encoder, plan, cell_dir, bundles, aggregate, save_rows, load_rows, RuleBank
from train import train_cell, verify_cell
from evaluation import evaluate, COST_GROUPS


def prepare():
    OUT.mkdir(exist_ok=True)
    path = OUT / 'MANIFEST.json'
    current = manifest()
    if path.exists():
        previous = C.read(path)
        if previous != current:
            # A smoke-only failed launch has no scientific outputs to mix. Keep its
            # metadata and permit corrected code to rerun tests. Never migrate cells.
            if any((OUT / name).exists() for name in ('cells', 'encoders', 'audit')):
                C.assert_same(previous, current, 'study identity; existing artifacts retained')
            archive = OUT / 'pretraining_history' / C.sha(path)
            archive.mkdir(parents=True, exist_ok=True)
            for name in ('MANIFEST.json', 'selftest.json', 'smoke.json'):
                source = OUT / name
                if source.exists():
                    target = archive / name
                    if target.exists():
                        C.assert_same(C.read(target), C.read(source), 'archived launch metadata')
                    else:
                        shutil.copy2(source, target)
            C.write(path, current)
    else:
        C.write(path, current)
    return current


def export_encoder(s, seed, arch, rec):
    source = C.paths.REPO / rec['checkpoint']
    folder = OUT / 'encoders' / arch / ('S' + s) / f's{seed}'
    folder.mkdir(parents=True, exist_ok=True)
    rp = C.registry.record_path(arch, fold(s, True)['fold'], seed, ENC / 'records')
    for src in (source, source.parent / 'train_result.json', rp):
        dst = folder / src.name
        if dst.exists() and C.sha(dst) != C.sha(src):
            raise RuntimeError('Refusing to overwrite a different exported encoder: ' + str(dst))
        if not dst.exists():
            shutil.copy2(src, dst)


def restore_encoder(s, seed, arch):
    folder = OUT / 'encoders' / arch / ('S' + s) / f's{seed}'
    if not folder.exists():
        return
    rec = C.read(folder / 'encoder_record.json')
    if (rec['arch'], rec['fold'], rec['seed']) != (arch, fold(s, True)['fold'], seed):
        raise RuntimeError('Exported encoder belongs to a different split')
    if C.sha(folder / 'encoder.pt') != rec['checkpoint_sha256']:
        raise RuntimeError('Exported encoder weight hash mismatch')
    ck = (C.paths.REPO / rec['checkpoint']).resolve()
    if not ck.is_relative_to(ENC.resolve()):
        raise RuntimeError('Unsafe encoder restore destination')
    rp = C.registry.record_path(arch, rec['fold'], seed, ENC / 'records')
    for name, dst in [('encoder.pt', ck), ('train_result.json', ck.parent / 'train_result.json'), ('encoder_record.json', rp)]:
        src = folder / name
        if dst.exists() and C.sha(dst) != C.sha(src):
            raise RuntimeError('Existing encoder differs; keep both and inspect: ' + str(dst))
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, dst)


def encoder_job(key, device):
    C.setup()
    s, seed, arch = key
    restore_encoder(s, seed, arch)
    _, rec = encoder(s, seed, arch, train=True, device=device)
    export_encoder(s, seed, arch, rec)
    return f'encoder S{s}/s{seed}/{arch}: verified, {rec["updates_completed"]} updates'


def parallel(function, keys, device, workers):
    if workers < 1:
        raise ValueError('Positive worker count required')
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(function, key, device): key for key in keys}
        for n, future in enumerate(as_completed(futures), 1):
            try:
                print(f'[{n}/{len(keys)}] {future.result()}', flush=True)
            except Exception:
                for pending in futures:
                    pending.cancel()
                raise


def rules_job(key, device, rerun=False):
    C.setup()
    s, seed = key
    rows_path = OUT / 'audit' / ('S' + s) / f's{seed}.json.gz'
    # Rules do not use encoders. Their complete episodes have the same draws as learned policies.
    rows = {rule: evaluate(None, RuleBank(), bundles(s, seed), rule=rule) for rule in CFG['rule_controls']}
    if rerun:
        C.assert_same(rows, load_rows(rows_path), 'rule audit full replay')
    else:
        save_rows(rows_path, rows)
    return f'rule audit S{s}/s{seed}: complete (descriptive, no training gate)'


def verify_job(key, device):
    verify_cell(key, device)
    return str(key) + ' full replay verified'


def artifact_hashes():
    # Resume blobs are local recovery files, not scientific outputs.
    files = [p for p in OUT.rglob('*') if p.is_file() and p.name not in
             ('VERIFY.json', 'SUMMARY.md', 'summary.json', 'DIAGNOSIS.md', 'resume.pt', 'resume.pt.sha256')
             and not p.name.endswith('.tmp')]
    return {p.relative_to(OUT).as_posix(): C.sha(p) for p in sorted(files)}


def verify(device, workers):
    prepare()
    for stage in ('selftest', 'smoke'):
        check = C.read(OUT / (stage + '.json'))
        if not check['passed'] or check['identity'] != identity() or check['tests'] < (20 if stage == 'selftest' else 4):
            raise RuntimeError('Current correctness checks are missing: ' + stage)
        if stage == 'smoke':
            C.assert_same(check['stack'], C.stack(device), 'smoke execution stack')
    parallel(verify_job, plan(), device, workers)
    for s in CFG['scenarios']:
        for seed in CFG['seeds']:
            rules_job((s, seed), device, rerun=True)
            for arch in ARCHS:
                if arch == 'no_history':
                    continue
                _, rec = encoder(s, seed, arch)
                p = OUT / 'encoders' / arch / ('S' + s) / f's{seed}'
                if C.sha(p / 'encoder.pt') != rec['checkpoint_sha256']:
                    raise RuntimeError('Exported encoder differs')
                C.assert_same(C.read(p / 'encoder_record.json'), rec, 'encoder record')
                if C.sha(p / 'train_result.json') != C.sha((C.paths.REPO / rec['checkpoint']).parent / 'train_result.json'):
                    raise RuntimeError('Exported encoder training record differs')
    C.write(OUT / 'VERIFY.json', dict(identity=identity(), passed=True, full_replay=True,
                                    cells=len(plan()), hashes=artifact_hashes(), stack=C.stack(device)))


def mean(values):
    defined = [v for v in values if v is not None]
    return float(np.mean(defined)) if defined else None


def report():
    proof = C.read(OUT / 'VERIFY.json')
    if not proof['passed'] or not proof['full_replay'] or proof['identity'] != identity() or proof['cells'] != len(plan()):
        raise RuntimeError('Full verification is required')
    C.assert_same(artifact_hashes(), proof['hashes'], 'artifact hashes since verification')
    records = [C.read(cell_dir(key) / 'result.json') for key in plan()]
    metrics = ('E1', 'P1', 'depth', 'cost', 'cost_per_engaged', 'exposure', 'joint_protection')
    lines = ['# All-scenario CAM-LDS environment diagnosis', '', CFG['scope'],
        '', 'Focal E1/P1/depth/exposure measure the held-out scenario stream. Cost and joint protection describe the complete two-stream bundle.',
        'All 34 recorded runs appear as focal evaluation attacks. The companion comes from disjoint validation runs. Both streams start at tick zero.',
        'Seven scenario-holdout splits; three seeds; 168 cells. Shared team reward, K=2, matched primary ticks and local actor information.',
        'IPPO has four independent actors/critics/optimizers/value norms. Both learners receive endpoint request/ACK metadata, not peer technique logs.',
        'Initial/final/selected rows are separate. Selected = highest validation E1 among trained checkpoints, P1 tie-break, earliest exact tie.',
        'Historical attacks have been used in development. No significance, final thesis or central-critic-only superiority claim.', '',
        '| Scenario | Encoder | Learner | Checkpoint | E1 | P1 | Depth | Cost/bundle | Cost/engaged | Exposure | Joint protection |',
        '|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|']
    groups = []
    for scenario in CFG['scenarios'] + ['overall_macro']:
        for arch in ARCHS:
            for learner in CFG['learners']:
                chosen = [r for r in records if r['key'][2:] == [arch, learner] and (scenario == 'overall_macro' or r['key'][0] == scenario)]
                for label in ('initial', 'final', 'selected'):
                    values = {m: mean([r['summaries'][label + '/primary']['focal'][m] for r in chosen]) for m in metrics}
                    groups.append(dict(scenario=scenario, encoder=arch, learner=learner, checkpoint=label, metrics=values))
                    fmt = lambda v: 'NA' if v is None else f'{v:.4f}'
                    lines.append(f'| {scenario} | {arch} | {learner} | {label} | ' + ' | '.join(fmt(values[m]) for m in metrics) + ' |')
    lines += ['', '## Rule controls (same report episodes)', '', '| Scenario | Rule | E1 | P1 | Depth | Cost/bundle |', '|---|---|---:|---:|---:|---:|']
    rules = []
    for s in CFG['scenarios']:
        for kind in CFG['rule_controls']:
            values = [aggregate(load_rows(OUT / 'audit' / ('S' + s) / f's{seed}.json.gz')[kind], set(fold(s)['test_runs'])) for seed in CFG['seeds']]
            m = {k: mean([v[k] for v in values]) for k in metrics}
            rules.append(dict(scenario=s, rule=kind, metrics=m))
            lines.append(f'| {s} | {kind} | ' + ' | '.join('NA' if m[k] is None else f'{m[k]:.4f}' for k in ('E1', 'P1', 'depth', 'cost')) + ' |')
    lines += ['', 'NA means no eligible target; it is never converted to zero. Overall is an equally weighted scenario/seed macro mean over defined values.',
        'S4 inherits the original unavailable-target-zone mapping; S4/S5/S7 each have one recorded run.',
        'See DIAGNOSIS.md and summary.json for learning curves, per-seed results, cost partitions, exposure, collector misses and paired sensitivity deltas.']
    diagnosis = ['# Diagnostic evidence', '', 'Counts are descriptive, include companion streams, and reuse recorded attacks. Sensitivities are evaluation-only; they are not retrained models.',
                 'Cost groups are disjoint; preparation_overlap must not be added again. Collector alternatives are all-ready score diagnostics, not executable policies.', '']
    details = []
    for r in records:
        key = r['key']; dest = cell_dir(key)
        counts, costs = Counter(), Counter()
        rows = load_rows(dest / 'selected_primary.json.gz')
        for row in rows:
            counts.update(row['diagnostics']['counts']); costs.update(row['diagnostics']['cost'])
        count_rows = len(rows)
        costs = {k: v / count_rows for k, v in costs.items()}
        primary = r['summaries']['selected/primary']['focal']
        deltas = {cond: {m: r['summaries']['selected/' + cond]['focal'][m] - primary[m]
                        if primary[m] is not None and r['summaries']['selected/' + cond]['focal'][m] is not None else None for m in metrics}
                  for cond in CFG['diagnostic_conditions'] if cond != 'primary'}
        item = dict(key=key, selected_update=r['selected_update'], curve=r['curve'], learning=r['diagnostics'],
                    training_run_counts=r['training_run_counts'], costs=costs, mechanism_counts=dict(counts),
                    sensitivity_deltas=deltas, primary=r['summaries'], counterfactual_steps=r['counterfactual_steps'])
        denom = 2 * counts['prediction_tp'] + counts['prediction_fp'] + counts['prediction_fn']
        item['visited_nonempty_local_history_micro_f1'] = 2 * counts['prediction_tp'] / denom if denom else None
        details.append(item)
        diagnosis += [f'## {key}', f'Selected update: {r["selected_update"]}; CF simulator steps: {r["counterfactual_steps"]}.',
            'Cost per bundle: ' + str(costs), 'Mechanism counts: ' + str(dict(counts)),
            'Sensitivity minus primary: ' + str(deltas), '']
    C.write(OUT / 'summary.json', dict(identity=identity(), groups=groups, rules=rules, cells=details))
    (OUT / 'SUMMARY.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (OUT / 'DIAGNOSIS.md').write_text('\n'.join(diagnosis) + '\n', encoding='utf-8')
    print(f'{len(plan())} diagnostic cells and all rule replays verified. Reports written.', flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('stage', choices=['selftest', 'preflight', 'encoders', 'smoke', 'audit', 'run', 'verify', 'report'])
    p.add_argument('--device', choices=['cpu', 'cuda'], default='cpu')
    p.add_argument('--workers', type=int, default=4)
    a = p.parse_args(); C.setup()
    if a.stage in ('selftest', 'smoke'):
        prepare()
        C.write(OUT / (a.stage + '.json'), dict(identity=identity(), passed=False, status='running'))
        import unittest
        suite = unittest.defaultTestLoader.loadTestsFromName('test_diagnostic' if a.stage == 'selftest' else 'test_smoke')
        import os
        os.environ['DIAGNOSTIC_TEST_DEVICE'] = a.device
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.wasSuccessful() or not result.testsRun:
            raise SystemExit(1)
        C.write(OUT / (a.stage + '.json'), dict(identity=identity(), passed=True, tests=result.testsRun,
                                               stack=C.stack(a.device), purpose='correctness, not scientific results'))
        return
    prepare()
    if a.stage == 'preflight':
        if a.device == 'cuda' and not torch.cuda.is_available():
            raise RuntimeError('CUDA requested but unavailable')
        print(manifest(), flush=True)
    elif a.stage == 'encoders':
        keys = [(s, seed, arch) for s in CFG['scenarios'] for seed in CFG['seeds'] for arch in ARCHS if arch != 'no_history']
        parallel(encoder_job, keys, a.device, a.workers)
    elif a.stage == 'audit':
        parallel(rules_job, [(s, seed) for s in CFG['scenarios'] for seed in CFG['seeds']], a.device, a.workers)
    elif a.stage == 'run':
        parallel(train_cell, plan(), a.device, a.workers)
    elif a.stage == 'verify':
        verify(a.device, a.workers)
    else:
        report()


if __name__ == '__main__':
    main()
