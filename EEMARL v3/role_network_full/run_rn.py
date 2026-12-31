"""Role network, full CAM-LDS run. Stages, in order (Run-PC1.ps1 runs them):

  selftest   unit tests of the world (incl. step-for-step equivalence with the pilot) and the pipeline
  encoders   train / re-verify the 30 frozen history encoders (seeds 10-19; protocol 1.2 rule; CPU)
  preflight  device, plan, encoder records, protection-eligible draws
  audit      every rule on the SELECT draws, replayed byte for byte; the coordination feasibility gate (exit 3 = FAIL)
  clone      protocol clones on training runs (one per fold and seed), then their gate (exit 3 = FAIL)
  gate       cloning gate replay (labels rebuilt from the training runs)
  smoke      a tiny end-to-end run with an interrupted and resumed copy that must match exactly
  run        the 120 cells on a worker pool (finished cells and updates resume)
  verify     every cell replayed exactly + matched rules and stress worlds on the REPORT draws
  timing     inference time (CPU and GPU) and parameter counts on this machine
  summary    SUMMARY.md, summary.json, figures
  opentest   CLOSED until CRITERIA.md is frozen (FROZEN_CRITERIA_SHA) and --open is given
"""
import argparse
import gzip
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch

import rn_common as C
from rn_common import CFG, HP, OUT, HERE, REPO, code_id, encoder, setup, stack, plan, pairs, write, sha, assert_same, bundles

sys.path.append(str(REPO / 'EEMARL v2 pilot (exploratory)' / 'concurrent_training'))
import pool  # noqa: E402

N_CELLS = len(CFG['arms']) * len(CFG['folds']) * len(CFG['seeds'])
MIN_TESTS = 41


def report_line(kind, text):
    print(kind, text, flush=True)
    with (OUT / 'run.log').open('a', encoding='utf-8') as f:
        f.write(kind + ' ' + text + '\n')


def run_pool(items, fn, workers, names, heartbeat=None):
    with pool.single_writer(OUT / '.writer.lock'):
        return pool.run_jobs(items, f'run_rn:{fn}', workers, report_line, names=names, status_every=60,
                             extra_paths=[str(HERE)], heartbeat_of=heartbeat)


# ── encoders ───────────────────────────────────────────────────────────────────────────────────────────────────
def job_encoder(item):
    setup(); f, s = item
    rec = C.train_encoder(f, s, 'cpu')
    return 'done', f"encoder {f} s{s}: {rec['checkpoint_sha256'][:12]} val micro-F1 {rec['validation']['micro_f1']:.3f}"


def encoders(workers):
    items = pairs()
    tally = run_pool(items, 'job_encoder', workers, [f'encoder {f}/s{s}' for f, s in items])
    if tally.get('failed', 0) or tally.get('done', 0) != len(items):
        raise RuntimeError('Encoder stage incomplete; the same command resumes')
    records = {}
    for f, s in items:
        model, rec = encoder(f, s)
        records[f'{f}/s{s}'] = dict(sha256=rec['checkpoint_sha256'], checkpoint=rec['checkpoint'], updates=rec['updates_completed'],
            best_update=rec['best_update'], stopping_reason=rec['stopping_reason'], validation=rec['validation'],
            parameters=rec['parameters'], n_train_windows=rec['n_train_windows'], n_validation_windows=rec['n_validation_windows'],
            test_used=rec['test_used'], source=rec['source'])
    write(OUT / 'ENCODERS.json', dict(code=code_id(), arch=C.ARCH, rule='protocol 1.2 (registry.adopt, unchanged)',
                                      device='cpu', records=records))
    print('ENCODERS PASS:', len(records), 'frozen encoders', flush=True)


def require_encoders():
    rec = json.loads((OUT / 'ENCODERS.json').read_text())
    if rec['code'] != code_id() or set(rec['records']) != {f'{f}/s{s}' for f, s in pairs()}:
        raise RuntimeError('ENCODERS.json missing or stale: run the encoders stage')
    for f, s in pairs():
        _, r = encoder(f, s)
        if r['checkpoint_sha256'] != rec['records'][f'{f}/s{s}']['sha256']:
            raise RuntimeError(f'Encoder {f}/s{s} changed after ENCODERS.json')
    return rec


STUDY = dict(folds=['S2', 'S3', 'S6'], seeds=list(range(10, 20)), arms=['v1_MAPPO_CF', 'v1_IPPO_CF', 'v1_MAPPO', 'v1_IPPO'],
             budget=524288, bc=dict(scale=.125, episodes=256, epochs=120, batch=512, lr=.002, tolerance=.02, warmup=10,
                                    release_fraction=.25, anchor=1., p1_loss=.02, label_copies={'trap': 8, 'other': 1}),
             gate={'E1': .5, 'P1': .03, 'depth': .5, 'cost_per_engaged_relative': .05})


def design_checks():
    """The study design (config.json): the plan the user asked for and the pilot's frozen settings, unchanged."""
    if C.PREVIEW:
        return 'PREVIEW config: design checks skipped (its numbers are not results)'
    bad = [k for k, v in STUDY.items() if CFG[k] != v]
    if bad or HP != C.T.HP or len(plan()) != 120 or CFG['primary_arm'] != 'v1_MAPPO_CF':
        raise RuntimeError(f'config.json differs from the study design: {bad}')
    return 'study design: 3 folds x seeds 10-19 x 4 arms = 120 cells, v1 hyperparameters, pilot BC/gate settings'


def cuda_exercise():
    """Every CUDA operation of the run once, in deterministic mode (a missing deterministic kernel raises here,
    seconds into the run, instead of hours later): BC fit step, rollout with counterfactual shadows, PPO update."""
    import copy
    import rn_bc as BC
    import rn_learning as LN
    from rn_world import Bank, Network
    f, s = pairs()[0]; model, _ = encoder(f, s); bank = Bank(model)
    old = dict(HP); HP.update(ppo_epochs=1)
    try:
        for arm in CFG['arms']:
            n = LN.Learners(arm, s, 'cuda', model); anchor = copy.deepcopy(n.actors[0]).eval().requires_grad_(False)
            src = C.Source(f, s); envs = [Network(bank) for _ in range(2)]
            for e in envs:
                e.reset(src.next())
            b, _, _ = LN.collect(n, envs, src, 4)
            LN.update(n, b, anchor, CFG['bc']['warmup'], 128)
            x = n.tensor(b['x'].reshape(-1, b['x'].shape[-1])); y = torch.as_tensor(b['act'].ravel(), device='cuda')
            loss = BC.weighted_cross_entropy(LN.logits(n.actors[0], x), y, torch.bincount(y, minlength=6).float().clamp_min(1).rsqrt())
            loss.backward()
            LN.evaluate(n, bank, bundles(f, s, 1)[:1])
        torch.cuda.synchronize()
    finally:
        HP.clear(); HP.update(old)
    return torch.cuda.get_device_name(0)


def preflight(device):
    if device == 'cuda' and not torch.cuda.is_available():
        raise RuntimeError('CUDA is unavailable')
    if len(plan()) != N_CELLS or CFG['ticks'] % (CFG['n_envs'] * CFG['rollout']):
        raise RuntimeError('Invalid cell/budget plan')
    design = design_checks(); print(design, flush=True)
    rec = require_encoders()
    if device == 'cuda':
        print('CUDA exercise (deterministic mode) passed on', cuda_exercise(), flush=True)
    for f, s in pairs():
        if not any(sp.p1 for b in bundles(f, s, 1) for sp in b[0]):
            raise RuntimeError('No protection-eligible validation streams')
    from rn_world import LOCAL, GDIM, D
    write(OUT / 'PREFLIGHT.json', {'code': code_id(), 'stack': stack(device), 'encoders': rec['records'],
        'actor': 'eemarl.fusion.gmu.GatedActor, one shared actor, six outputs',
        'critic': 'v1 mappo_cmd.Critic, one shared critic; local (IPPO) or privileged global input (MAPPO)',
        'hp': HP, 'bc': CFG['bc'], 'local_dim': LOCAL, 'global_dim': GDIM, 'actor_input': D, 'cells': len(plan()),
        'world': CFG['world'], 'stress': CFG['stress'], 'design': design, 'preview': C.PREVIEW})
    print('PREFLIGHT PASS', stack(device), flush=True)


# ── audit / clone / gate ───────────────────────────────────────────────────────────────────────────────────────
def audit():
    """Every rule on the SELECT draws, then a full byte-for-byte replay. A current audit is only replayed."""
    import rn_rules as RR
    require_encoders()
    current = (OUT / 'AUDIT.json').exists() and json.loads((OUT / 'AUDIT.json').read_text())['code'] == code_id()
    if not current:
        RR.run(rerun=False)
    return RR.run(rerun=True)


def job_clone(item):
    setup(); f, s, device = item
    import rn_bc as BC
    if (BC.pair(f, s) / 'fit.json').exists():
        return 'skip', f'clone {f} s{s} exists'
    BC.clone_pair(f, s, device)
    return 'done', f'clone {f} s{s}'


def clone(device, workers, ignore_gate):
    import rn_bc as BC
    BC.require_audit(ignore_gate)
    if (OUT / 'GATE.json').exists() and any(not (BC.pair(f, s) / 'fit.json').exists() for f, s in pairs()):
        raise RuntimeError('GATE.json exists but a clone is missing: preserve results and inspect')
    items = [(f, s, device) for f, s in pairs()]
    tally = run_pool(items, 'job_clone', workers, [f'clone {f}/s{s}' for f, s, _ in items])
    if tally.get('failed', 0):
        raise RuntimeError('A clone failed; the same command resumes')
    return BC.gate(device, replay=False, allow_failed_gate=ignore_gate)


# ── smoke ──────────────────────────────────────────────────────────────────────────────────────────────────────
def smoke(device, ignore_gate):
    import rn_bc as BC
    import rn_train as TR
    BC.require_audit(ignore_gate); BC.require_gate(device)
    BC.identity.cache_clear()
    oldcfg, oldhp, oldspec = dict(CFG), dict(HP), dict(BC.SPEC)
    BC.SPEC.update(episodes=3, epochs=2, warmup=1, release_fraction=.75)
    CFG.update(ticks=16, n_envs=2, rollout=4, select_repeats=1, report_repeats=1)
    HP.update(n_envs=2, rollout_len=4, ppo_epochs=1, n_evals=2)
    try:
        with tempfile.TemporaryDirectory(prefix='rn_smoke_') as td:
            root = Path(td)
            f, s = CFG['folds'][0], CFG['seeds'][0]
            BC.clone_pair(f, s, device, root / 'whole')
            shutil.copytree(root / 'whole' / 'bc', root / 'resumed' / 'bc')
            for arm in CFG['arms']:
                TR.train_cell(arm, f, s, device, root=root / 'whole')
                TR.verify_cell(arm, f, s, device, root=root / 'whole', rerun=True)
                try:
                    TR.train_cell(arm, f, s, device, root=root / 'resumed', stop_after_update=1)
                except TR.Interrupted:
                    pass
                else:
                    raise RuntimeError('Smoke failed to interrupt')
                TR.train_cell(arm, f, s, device, root=root / 'resumed')
                rr = TR.verify_cell(arm, f, s, device, root=root / 'resumed', rerun=True)
                whole = json.loads((C.dest(arm, f, s, root / 'whole') / 'result.json').read_text())
                if rr['curve'] != whole['curve'] or rr['summary'] != whole['summary'] or rr['evaluations'] != whole['evaluations']:
                    raise RuntimeError('Resume result/curve mismatch')
                for filename in ('actor.pt', 'resume.pt'):
                    aa = TR.checked_load(C.dest(arm, f, s, root / 'whole') / filename)['networks']
                    bb = TR.checked_load(C.dest(arm, f, s, root / 'resumed') / filename)['networks']
                    for kind in ('actors', 'critics'):
                        if any(not torch.equal(v, bb[kind][k]) for k, v in aa[kind].items()):
                            raise RuntimeError('Exact resume tensor mismatch')
                    if filename == 'resume.pt':
                        original = TR.checked_load(C.dest(arm, f, s, root / 'whole') / 'actor_initial.pt')['networks']['actors']
                        if all(torch.equal(v, original[k]) for k, v in aa['actors'].items()):
                            raise RuntimeError('Smoke actor never updated after warm-up')
                    if vars(aa['vnorm']) != vars(bb['vnorm']):
                        raise RuntimeError('ValueNorm resume mismatch')
                print('SMOKE/RESUME/REPLAY PASS', arm, flush=True)
    finally:
        CFG.clear(); CFG.update(oldcfg); HP.clear(); HP.update(oldhp); BC.SPEC.clear(); BC.SPEC.update(oldspec)
        BC.identity.cache_clear()
    write(OUT / 'SMOKE.json', {'passed': True, 'code': BC.identity(), 'stack': stack(device), 'arms': CFG['arms']})


# ── run / verify ───────────────────────────────────────────────────────────────────────────────────────────────
def job_cell(item):
    setup(); a, f, s, device = item
    import rn_train as TR
    hb = OUT / 'heartbeats' / f'{a}_{f}_{s}.json'
    return TR.train_cell(a, f, s, device, heartbeat=lambda **kw: pool.try_write_heartbeat(hb, **kw))


def require_acceptance(device, ignore_gate):
    import rn_bc as BC
    BC.require_audit(ignore_gate); BC.require_gate(device)
    for name, key in (('SELFTEST', code_id()), ('SMOKE', BC.identity())):
        r = json.loads((OUT / f'{name}.json').read_text())
        if not r['passed'] or r['code'] != key:
            raise RuntimeError('Acceptance gate missing/failed/stale: ' + name)
        if name == 'SMOKE' and r['stack'] != stack(device):
            raise RuntimeError('Acceptance stack mismatch')


def run(device, workers, ignore_gate):
    import rn_bc as BC
    require_acceptance(device, ignore_gate)
    if not BC.gate(device, replay=True, allow_failed_gate=ignore_gate):
        raise RuntimeError('Cloning gate replay rejected')
    manifest = json.loads(json.dumps({'code': BC.identity(), 'stack': stack(device), 'plan': plan(),
                                      'gate': sha(OUT / 'GATE.json'), 'audit': sha(OUT / 'AUDIT.json'),
                                      'ignore_gate': bool(ignore_gate)}))
    if (OUT / 'MANIFEST.json').exists() and json.loads((OUT / 'MANIFEST.json').read_text()) != manifest:
        raise RuntimeError('Existing results belong to another version/stack. Preserve them.')
    write(OUT / 'MANIFEST.json', manifest)
    items = [(*j, device) for j in plan()]
    tally = run_pool(items, 'job_cell', workers, [f'{a}/{f}/s{s}' for a, f, s, _ in items],
                     heartbeat=lambda i: OUT / 'heartbeats' / f'{items[i][0]}_{items[i][1]}_{items[i][2]}.json')
    if tally.get('failed', 0) or tally.get('done', 0) + tally.get('skip', 0) != N_CELLS:
        raise RuntimeError('Some cells failed. The same command resumes finished cells and updates.')


def job_verify(item):
    setup(); a, f, s, device = item
    import rn_train as TR
    import rn_bc as BC
    gate = json.loads((OUT / 'GATE.json').read_text())
    TR.verify_cell(a, f, s, device, rerun=True, gate=gate)
    return 'done', f'VERIFIED {a}/{f}/s{s} ' + sha(C.dest(a, f, s) / 'result.json')


MATCHED = ('ordinary', 'fixed_1', 'fixed_2', 'fixed_3', 'fixed_4', 'fixed_5', 'local_greedy', 'protocol', 'no_handoffs',
           'no_requests', 'idle_fixed_1', 'idle_local_greedy')
STRESSED = ('protocol', 'local_greedy', 'no_handoffs')


def job_rules(item):
    """Every rule on the REPORT draws of one (fold, seed), the stress worlds for three rules, the diagnostics."""
    setup(); f, s = item
    import rn_rules as RR
    from rn_world import Bank, stress_rules
    model, _ = encoder(f, s); bank = Bank(model); bs = bundles(f, s, CFG['report_repeats'], True)
    out = {}
    for kind in MATCHED + RR.DIAGNOSTICS:
        out[kind] = RR.play(bank, bs, kind)
    for name in CFG['stress']:
        for kind in STRESSED:
            out[f'{kind}@{name}'] = RR.play(bank, bs, kind, rules=stress_rules(name))
    for kind, rows in out.items():
        RR.save_rows(OUT / 'matched_rules' / f / f's{s}' / f'{kind}.json.gz', rows)
    return 'done', f'rules {f}/s{s}: {len(out)} policies'


def verify(device, workers, ignore_gate):
    import rn_bc as BC
    import rn_rules as RR
    require_acceptance(device, ignore_gate)
    if not BC.gate(device, replay=True, allow_failed_gate=ignore_gate):
        raise RuntimeError('Cloning gate verification failed')
    items = [(*j, device) for j in plan()]
    tally = run_pool(items, 'job_verify', workers, [f'verify {a}/{f}/s{s}' for a, f, s, _ in items])
    if tally.get('failed', 0) or tally.get('done', 0) != N_CELLS:
        raise RuntimeError('Verification failed for some cells (see run.log)')
    hashes = {f'{a}/{f}/s{s}': sha(C.dest(a, f, s) / 'result.json') for a, f, s in plan()}
    tally = run_pool(pairs(), 'job_rules', workers, [f'rules {f}/s{s}' for f, s in pairs()])
    if tally.get('failed', 0) or tally.get('done', 0) != len(pairs()):
        raise RuntimeError('Matched-rule evaluation failed')
    controls = {}
    for f, s in pairs():
        for p in sorted((OUT / 'matched_rules' / f / f's{s}').glob('*.json.gz')):
            kind = p.name[:-len('.json.gz')]; rows = RR.load_rows(p)
            controls[f'{f}/s{s}/{kind}'] = {'summary': RR.aggregate(rows), 'sha256': sha(p)}
            if kind == 'protocol':
                for arm in CFG['arms']:
                    learner = json.loads(gzip.decompress((C.dest(arm, f, s) / 'rows.json.gz').read_bytes()))
                    assert_same([(r['runs'], r['offsets']) for r in rows], [(r['runs'], r['offsets']) for r in learner],
                                'matched streams')
    for f, s in pairs():
        init = [json.loads((C.dest(a, f, s) / 'result.json').read_text())['controls']['initial']['summary'] for a in CFG['arms']]
        if any(v != init[0] for v in init):
            raise RuntimeError('Unequal clone evaluations across arms')
    write(OUT / 'MATCHED_RULES.json', {'code': code_id(), 'controls': controls})
    write(OUT / 'VERIFY.json', {'passed': True, 'full_replay': True, 'code': code_id(), 'cells': N_CELLS,
                                'result_hashes': hashes, 'matched_sha256': sha(OUT / 'MATCHED_RULES.json'),
                                'stack': stack(device), 'ignore_gate': bool(ignore_gate)})
    print('VERIFY PASS:', N_CELLS, 'cells replayed exactly; matched rules written', flush=True)


# ── the held-out test (closed) ─────────────────────────────────────────────────────────────────────────────────
def opentest(device, opened):
    if not opened or C.FROZEN_CRITERIA_SHA is None or C.criteria_sha() != C.FROZEN_CRITERIA_SHA:
        raise RuntimeError('The test split is closed: CRITERIA.md must be frozen (its sha256 in rn_common.'
                           'FROZEN_CRITERIA_SHA, committed) and a separate instruction given (--open).')
    import rn_train as TR
    import rn_rules as RR
    from rn_learning import Learners, evaluate, checked_load, aggregate
    from rn_world import Bank
    proof = json.loads((OUT / 'VERIFY.json').read_text())
    if not proof['passed'] or proof['code'] != code_id():
        raise RuntimeError('Verify first')
    marker = OUT / 'test' / 'OPENED.json'
    if marker.exists() and json.loads(marker.read_text())['code'] != code_id():
        raise RuntimeError('The test was opened before with other code; it is opened once')
    write(marker, {'code': code_id(), 'criteria_sha256': C.criteria_sha(), 'note':
                   'opened under the frozen CRITERIA.md; check the project records for earlier openings of these '
                   'fold test runs by other studies (new draws here)'})
    out = {}
    for f, s in pairs():
        model, _ = encoder(f, s); bank = Bank(model)
        bs = bundles(f, s, CFG['report_repeats'], split='test', opened=True)
        for a in CFG['arms']:
            net = Learners(a, s, device, model); net.load(checked_load(C.dest(a, f, s) / 'actor.pt')['networks'])
            out[f'{f}/s{s}/{a}'] = aggregate(evaluate(net, bank, bs))
        for kind in ('protocol', 'local_greedy', 'no_handoffs'):
            out[f'{f}/s{s}/{kind}'] = aggregate(RR.play(bank, bs, kind))
    write(OUT / 'test' / 'TEST.json', {'code': code_id(), 'summaries': out})
    print('TEST WRITTEN', len(out), flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('stage', choices=['selftest', 'encoders', 'preflight', 'audit', 'clone', 'gate', 'smoke', 'run',
                                     'verify', 'timing', 'summary', 'identity', 'opentest'])
    p.add_argument('--device', choices=['cpu', 'cuda'], default='cuda')
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--ignore-gate', action='store_true', help="study owner's decision: go past a FAILED audit gate")
    p.add_argument('--open', action='store_true', help='open the held-out test (needs the criteria freeze)')
    a = p.parse_args(); setup(); OUT.mkdir(exist_ok=True)
    lock = OUT / 'IDENTITY.json'
    frozen = json.loads(json.dumps(dict(code=code_id(), stack=stack(a.device))))
    if lock.exists() and json.loads(lock.read_text()) != frozen:
        raise RuntimeError('Preserve existing output: a different source/device stack is present (IDENTITY.json)')
    if not lock.exists():
        if a.stage != 'selftest':
            raise RuntimeError('Start with the supplied wrapper (selftest first)')
        write(lock, frozen)
    if a.stage == 'selftest':
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n) for n in ('test_rn_world', 'test_rn_pipeline'))
        r = unittest.TextTestRunner(verbosity=2).run(suite)
        if r.testsRun < MIN_TESTS or not r.wasSuccessful():
            raise SystemExit(1)
        try:
            import matplotlib  # noqa: F401
            mpl = True
        except ImportError:
            mpl = False
        write(OUT / 'SELFTEST.json', dict(code=code_id(), passed=True, tests=r.testsRun, matplotlib=mpl))
        if not mpl:
            print('NOTE: matplotlib is missing; the summary will write every number but skip the figures', flush=True)
    elif a.stage == 'encoders':
        encoders(a.workers)
    elif a.stage == 'preflight':
        preflight(a.device)
    elif a.stage == 'audit':
        if not audit():
            print(f'COORDINATION GATE FAILED: see {OUT.name}/AUDIT.md. The run stops here by design.', flush=True)
            raise SystemExit(3)
        print('COORDINATION GATE PASSED', flush=True)
    elif a.stage == 'clone':
        if not clone(a.device, a.workers, a.ignore_gate):
            print(f'CLONING GATE FAILED: see {OUT.name}/GATE.md', flush=True); raise SystemExit(3)
    elif a.stage == 'gate':
        import rn_bc as BC
        if not BC.gate(a.device, replay=True, allow_failed_gate=a.ignore_gate):
            print('CLONING GATE FAILED on replay', flush=True); raise SystemExit(3)
        print('ALL CLONING GATES REPLAYED AND PASSED', flush=True)
    elif a.stage == 'smoke':
        smoke(a.device, a.ignore_gate)
    elif a.stage == 'run':
        run(a.device, a.workers, a.ignore_gate)
    elif a.stage == 'verify':
        verify(a.device, a.workers, a.ignore_gate)
    elif a.stage == 'timing':
        import rn_report as RP
        print(json.dumps(RP.timing(), indent=1), flush=True)
    elif a.stage == 'summary':
        import rn_report as RP
        RP.summary(a.device)
    elif a.stage == 'identity':
        print('IDENTITY OK: source, data, configuration and device stack match the results', flush=True)
    elif a.stage == 'opentest':
        opentest(a.device, a.open)


if __name__ == '__main__':
    main()
