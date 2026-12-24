"""CLI for the CasinoLimit mission learning study (development).

  python ml_run.py check                      unit tests + one tiny cell in a scratch folder
  python ml_run.py train --workers 12         all 150 cells (6 arms x 5 folds x 5 seeds), resumable
  python ml_run.py status
  python ml_run.py summary                    validation (development) tables -> results/DEV_SUMMARY.md
  python ml_run.py open --confirm-open OPEN-CL-MISSION
                                              held-out attackers of every fold (learned + rules) -> results/HELDOUT.md
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import platform
import shutil
import statistics
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'results'
CONFIRM = 'OPEN-CL-MISSION'


def K():
    import ml_core
    return ml_core


def identity():
    k = K()
    return dict(code=k.sha_lf(HERE / 'ml_core.py'), mission=k.PINNED, hp=k.HP, reward=k.REWARD, arms=k.ARMS)


def cells():
    k = K()
    return [(a, f, s) for a in k.ARMS for f in k.FOLDS for s in k.SEEDS]


def cell_dir(root, arm, fold, seed):
    return Path(root) / 'cells' / arm / fold / f's{seed}'


def done(root, arm, fold, seed):
    p = cell_dir(root, arm, fold, seed) / 'result.json'
    if not p.exists():
        return False
    r = json.loads(p.read_text(encoding='utf-8'))
    return json.dumps(r.get('identity'), sort_keys=True) == json.dumps(identity(), sort_keys=True)


def run_cell(args):
    arm, fold, seed, root, hp = args
    import torch
    torch.set_num_threads(1)
    k = K()
    d = cell_dir(root, arm, fold, seed)
    d.mkdir(parents=True, exist_ok=True)
    log = open(d / 'log.txt', 'w', encoding='utf-8')
    try:
        tr = k.Trainer(arm, fold, seed, hp=hp, log=lambda m: (log.write(m + '\n'), log.flush()))
        res, best, final = tr.train()
        torch.save(best, d / 'policy_selected.pt')
        torch.save(final, d / 'policy_final.pt')
        res.update(arm=arm, fold=fold, seed=seed, identity=identity() if hp is None else None,
                   host=platform.node(), finished=time.strftime('%Y-%m-%d %H:%M:%S'))
        tmp = d / 'result.json.tmp'
        tmp.write_text(json.dumps(res, indent=1), encoding='utf-8')
        tmp.replace(d / 'result.json')
        return arm, fold, seed, res['final']['P1'], res['final']['E1'], res['seconds'], None
    except Exception:
        return arm, fold, seed, None, None, None, traceback.format_exc()
    finally:
        log.close()


def cmd_train(a):
    todo = [c for c in cells() if not done(ROOT, *c)]
    print(f'{len(cells()) - len(todo)} cells already complete, {len(todo)} to run with {a.workers} workers', flush=True)
    failed = 0
    with mp.get_context('spawn').Pool(a.workers) as pool:
        for arm, fold, seed, p1, e1, sec, err in pool.imap_unordered(run_cell, [(*c, ROOT, None) for c in todo]):
            if err:
                failed += 1
                print(f'FAILED {arm}/{fold}/s{seed}:\n{err}', flush=True)
            else:
                print(f'{time.strftime("%H:%M:%S")} done {arm}/{fold}/s{seed}: final val P1 {p1:.3f} E1 {e1:.2f} ({sec:.0f}s)', flush=True)
    left = [c for c in cells() if not done(ROOT, *c)]
    print(f'train finished: {len(cells()) - len(left)} of {len(cells())} complete, {failed} failed', flush=True)
    return 0 if not left else 1


def cmd_status(a):
    n = sum(done(ROOT, *c) for c in cells())
    print(f'{n} of {len(cells())} cells complete; held-out {"OPENED" if (ROOT / "HELDOUT_OPENED.json").exists() else "not opened"}')
    return 0


def load_results():
    out = []
    for c in cells():
        if not done(ROOT, *c):
            raise SystemExit(f'cell {c} is missing: run train first')
        out.append(json.loads((cell_dir(ROOT, *c) / 'result.json').read_text(encoding='utf-8')))
    return out


def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.mean(xs) if xs else None


def f3(x, sign=False):
    return 'N/A' if x is None else (f'{x:+.3f}' if sign else f'{x:.3f}')


def rules_on(split):
    """Hand-written rules on the same bundles, pooled over folds."""
    k = K()
    rows = {m: [] for m in k.MS.MODES}
    by_fold = {m: {} for m in k.MS.MODES}
    for fold in k.FOLDS:
        for mode in k.MS.MODES:
            rr = [dict(metrics=k.MS.episode(runs, seed, k.MS.Config(), mode)[0]) for runs, seed in k.eval_bundles(fold, split)]
            rows[mode] += rr
            by_fold[mode][fold] = k.RA.aggregate(rr)
    return {m: k.RA.aggregate(v) for m, v in rows.items()}, by_fold


PAIRS = (('MAPPO_CF_comm', 'IPPO_comm', 'central critic + CF credit vs plain IPPO (both with messages)'),
         ('MAPPO_CF_comm', 'IPPO_CF_comm', 'central critic, same CF credit'),
         ('IPPO_CF_comm', 'IPPO_comm', 'CF credit, same local critic'),
         ('MAPPO_comm', 'IPPO_comm', 'central critic, same GAE credit'),
         ('IPPO_comm', 'IPPO_silent', 'messages, IPPO'),
         ('MAPPO_CF_comm', 'MAPPO_CF_silent', 'messages, MAPPO_CF'))
METRICS = ('P1', 'E1', 'depth', 'cost_per_engaged')


def table(by_arm_fold, title, rules=None, rules_fold=None):
    k = K()
    t = [f'## {title}', '', '| Arm | ' + ' | '.join(METRICS) + ' |', '|---|' + '---:|' * len(METRICS)]
    for arm in k.ARMS:
        t.append(f'| {arm} | ' + ' | '.join(f3(mean([m[x] for f in k.FOLDS for m in by_arm_fold[arm][f]])) for x in METRICS) + ' |')
    if rules:
        for mode in ('best_fixed', 'independent_patrol', 'coordinated_messages', 'centralized_rule', 'oracle_reference'):
            t.append(f'| rule: {mode} | ' + ' | '.join(f3(rules[mode][x]) for x in METRICS) + ' |')
    t += ['', 'Learned arms: mean over 5 folds x 5 seeds. Rules: pooled over the same bundles.', '']
    for a_arm, b_arm, what in PAIRS:
        t += [f'### {a_arm} - {b_arm} ({what})', '', '| Fold | ' + ' | '.join(METRICS) + ' |', '|---|' + '---:|' * len(METRICS)]
        for f in k.FOLDS:
            t.append(f'| {f} | ' + ' | '.join(f3(mean([m[x] for m in by_arm_fold[a_arm][f]]) - mean([m[x] for m in by_arm_fold[b_arm][f]])
                                                if mean([m[x] for m in by_arm_fold[b_arm][f]]) is not None else None, True) for x in METRICS) + ' |')
        t.append('')
    return t


def cmd_summary(a):
    k = K()
    res = load_results()
    grab = lambda key: {arm: {f: [r[key] if key != 'clone' else r['init']['clone_select'] for r in res if r['arm'] == arm and r['fold'] == f]
                              for f in k.FOLDS} for arm in k.ARMS}
    rules, _ = rules_on('val')
    t = ['# CasinoLimit mission learning study: DEVELOPMENT summary (validation attackers)', '',
         'Development result: the validation attackers chose checkpoints and every design value; not an independent evaluation.', '']
    t += table(grab('final'), 'Final policy (after all updates), validation', rules)
    t += table(grab('select'), 'Validation-selected checkpoint (updates >= 10; selection on the same data: optimistic)')
    t += table(grab('clone'), 'Behaviour clone of the coordinated rule, before PPO')
    (ROOT / 'DEV_SUMMARY.md').write_text('\n'.join(t) + '\n', encoding='utf-8')
    print('\n'.join(t[:16]))
    print(f'... written {ROOT / "DEV_SUMMARY.md"}')
    return 0


def cmd_open(a):
    if a.confirm_open != CONFIRM:
        raise SystemExit(f'held-out attackers are opened only with --confirm-open {CONFIRM}')
    import torch
    k = K()
    res = load_results()
    flag = ROOT / 'HELDOUT_OPENED.json'
    if not flag.exists():
        flag.write_text(json.dumps(dict(opened=time.strftime('%Y-%m-%d %H:%M:%S'), host=platform.node(), identity=identity()), indent=1), encoding='utf-8')
    out = {}
    for r in res:
        d = cell_dir(ROOT, r['arm'], r['fold'], r['seed'])
        team = k.Team(r['arm'], k.HP['hidden'])
        row = {}
        for which in ('final', 'selected'):
            team.load_state_dict(torch.load(d / f'policy_{which}.pt', map_location='cpu'))
            row[which] = k.evaluate(team, k.eval_bundles(r['fold'], 'test'))
        out[f"{r['arm']}/{r['fold']}/s{r['seed']}"] = row
        print('test', r['arm'], r['fold'], r['seed'], f"final P1 {row['final']['P1']:.3f}", flush=True)
    rules, rules_fold = rules_on('test')
    (ROOT / 'HELDOUT.json').write_text(json.dumps(dict(learned=out, rules=rules, rules_by_fold=rules_fold), indent=1), encoding='utf-8')
    by = lambda which: {arm: {f: [out[f'{arm}/{f}/s{s}'][which] for s in k.SEEDS] for f in k.FOLDS} for arm in k.ARMS}
    t = ['# CasinoLimit mission learning study: HELD-OUT attackers', '',
         'Each fold\'s test attackers, never used for training, selection or design. The environment and the learning '
         'protocol were developed on validation attackers of the same folds; the folds were analysed in earlier CasinoLimit work.', '']
    t += table(by('final'), 'Final policy, held-out', rules)
    t += table(by('selected'), 'Validation-selected checkpoint, held-out')
    (ROOT / 'HELDOUT.md').write_text('\n'.join(t) + '\n', encoding='utf-8')
    print('\n'.join(t[:16]))
    return 0


def cmd_check(a):
    suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_learn.py')
    if not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful():
        print('CHECK FAIL: unit tests')
        return 1
    tmp = Path(tempfile.mkdtemp(prefix='mission_learn_check_'))
    try:
        hp = dict(updates=2, ticks=16, envs=2, eval_every=1, bc_episodes=10, bc_epochs=2, value_warmup=1)
        for arm in ('MAPPO_CF_comm', 'IPPO_silent'):
            *_, err = run_cell((arm, 'CL1', 10, tmp, hp))
            if err:
                print(err)
                print('CHECK FAIL: tiny cell')
                return 1
            r = json.loads((cell_dir(tmp, arm, 'CL1', 10) / 'result.json').read_text(encoding='utf-8'))
            print(f'tiny cell {arm}: {r["train_episodes"]} train episodes, final val P1 {r["final"]["P1"]:.3f}')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f'CHECK PASS ({len(cells())} cells in the study)')
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=('check', 'train', 'status', 'summary', 'open'))
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--confirm-open', default='')
    a = p.parse_args()
    return dict(check=cmd_check, train=cmd_train, status=cmd_status, summary=cmd_summary, open=cmd_open)[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
