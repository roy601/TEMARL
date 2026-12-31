"""One training cell: clone start -> critic warm-up -> KL-anchored PPO -> checkpoint choice on SELECT draws ->
every evaluation on the separate REPORT draws (forked from aarf_bc_pilot/warm.py; evaluation set extended with the
evaluation-only stress worlds). verify_cell re-checks every hash and, with rerun, replays every evaluation exactly.
"""
import copy
import gzip
import json
import random
import time
import numpy as np
import torch

from rn_common import A, CFG, HP, OUT, paths, Source, encoder, bundles, sha, stack, write, assert_same, dest as cell_path
from rn_learning import (Learners, collect, update, evaluate, aggregate, torch_save, checked_load, save_rows,
                         coefficient, seed_all, BC)
from rn_bc import pair, choose, identity
from rn_world import Bank, Network, stress_rules
from rn_common import E, cells

EVALS = [('rows', {}), ('muted', dict(mute=True)), ('no_handoffs', dict(handoffs=False))] + \
        [('stress_' + n, dict(rules=stress_rules(n))) for n in CFG['stress']]


def evaluations(learners, bank, report):
    return {name: evaluate(learners, bank, report, **kw) for name, kw in EVALS}


def start_actor(learners, fold, seed, rec, root):
    ck = checked_load(pair(fold, seed, root) / 'actor.pt')
    if (ck['code'], ck['fold'], ck['seed'], ck['encoder']) != (identity(), fold, seed, rec['checkpoint_sha256']):
        raise RuntimeError('Wrong BC actor')
    learners.actors.load_state_dict(ck['actor'])
    return copy.deepcopy(learners.actors[0]).eval().requires_grad_(False)


def cell_identity(arm, fold, seed, rec, device, root):
    return paths.fingerprint({'code': identity(), 'clone': sha(pair(fold, seed, root) / 'actor.pt'), 'arm': arm,
                              'fold': fold, 'seed': seed, 'encoder': rec['checkpoint_sha256'], 'stack': stack(device)})


class Interrupted(RuntimeError):
    pass


def total_updates(): return CFG['ticks'] // (CFG['n_envs'] * CFG['rollout'])


def eval_points(total): return {int(round(total * k / HP['n_evals'])) for k in range(1, HP['n_evals'] + 1)}


def train_cell(arm, fold, seed, device, heartbeat=lambda **kw: None, root=OUT, stop_after_update=None):
    model, rec = encoder(fold, seed)
    bank = Bank(model)
    ident = cell_identity(arm, fold, seed, rec, device, root)
    dest = cell_path(arm, fold, seed, root); dest.mkdir(parents=True, exist_ok=True)
    if (dest / 'result.json').exists():
        verify_cell(arm, fold, seed, device, root=root, rerun=False)
        return 'skip', f'{arm} {fold} s{seed} complete and valid'
    learners = Learners(arm, seed, device, model)
    anchor = start_actor(learners, fold, seed, rec, root)
    seed_all(seed)
    source = Source(fold, seed, cells.config()[0])
    envs = [Network(bank) for _ in range(CFG['n_envs'])]
    for e in envs:
        e.reset(source.next())
    selected = bundles(fold, seed, CFG['select_repeats'])
    total = total_updates()
    state = dict(update=0, commands=0, branches=0, curve=[], diagnostics=[], best=None, initial=learners.state(), seconds=0.)
    resume = dest / 'resume.pt'
    if resume.exists():
        saved = checked_load(resume)
        if saved['identity'] != ident:
            raise RuntimeError('Resume identity/stack changed')
        learners.load(saved['networks'])
        for opt, s in zip(learners.oa + learners.oc, saved['optimizers']):
            opt.load_state_dict(s)
        source, envs, state = saved['source'], saved['envs'], saved['state']
        for e in envs:
            e.bank = bank
        random.setstate(saved['python_rng']); np.random.set_state(saved['numpy_rng'])
        torch.set_rng_state(saved['torch_rng'])
        if device == 'cuda':
            torch.cuda.set_rng_state_all(saved['cuda_rng'])
    start = time.time()

    def checkpoint_selection(upd):
        summary = aggregate(evaluate(learners, bank, selected))
        state['curve'].append(dict(update=upd, **summary))
        if choose(state['curve'])['update'] == upd:
            state['best'] = dict(update=upd, summary=summary, networks=learners.state())
    if not state['curve']:
        checkpoint_selection(0)
    for u in range(state['update'], total):
        heartbeat(phase='rollout', update=u, total=total)
        b, nc, nb = collect(learners, envs, source, CFG['rollout'])
        diagnostics = update(learners, b, anchor, u, total)
        if u < BC['warmup'] and any(not torch.equal(v, anchor.state_dict()[k]) for k, v in learners.actors[0].state_dict().items()):
            raise RuntimeError('Frozen BC actor changed during critic warm-up')
        state['diagnostics'].append(dict(update=u + 1, **diagnostics,
            proposed_counts=np.bincount(b['act'].ravel(), minlength=6).tolist(),
            executed_counts=np.bincount(b['exe'].ravel(), minlength=6).tolist(),
            request_visible=float(np.mean(b['x'][..., E.O_WIRED] > 0)),
            trap_visible=float(np.mean(b['x'][..., E.O_MYCOMP] > 0)),
            collector_active=float(np.mean(b['x'][..., E.O_LOAD] > 0)),
            handoffs=int(b['transfers'].sum()), mean_reward=float(np.mean(b['r']))))
        state['commands'] += nc; state['branches'] += nb; state['update'] = u + 1
        if u + 1 in eval_points(total):
            checkpoint_selection(u + 1)
        if (u + 1) % 8 == 0 or u + 1 == total or u + 1 == stop_after_update:
            state['seconds'] += time.time() - start; start = time.time()
            torch_save(resume, {'identity': ident, 'networks': learners.state(),
                'optimizers': [o.state_dict() for o in learners.oa + learners.oc],
                'source': source, 'envs': envs, 'state': state, 'python_rng': random.getstate(),
                'numpy_rng': np.random.get_state(), 'torch_rng': torch.get_rng_state(),
                'cuda_rng': torch.cuda.get_rng_state_all() if device == 'cuda' else []})
        if u + 1 == stop_after_update:
            raise Interrupted('Intentional smoke resume checkpoint')
        heartbeat(phase='update complete', update=u + 1, total=total, **{k: v for k, v in diagnostics.items()
                                                                         if k != 'cf_by_response'})
    final_networks = learners.state()
    learners.load(state['best']['networks'])
    report = bundles(fold, seed, CFG['report_repeats'], reporting=True)
    t_eval = time.time()
    evals = evaluations(learners, bank, report)
    torch_save(dest / 'actor.pt', {'identity': ident, 'networks': state['best']['networks'], 'arm': arm,
                                   'fold': fold, 'seed': seed, 'encoder_sha256': rec['checkpoint_sha256']})
    hashes = {}
    for name, rows in evals.items():
        save_rows(dest / f'{name}.json.gz', rows); hashes[name] = sha(dest / f'{name}.json.gz')
    controls = {}
    for label, networks in [('initial', state['initial']), ('final', final_networks)]:
        learners.load(networks)
        control_rows = evaluate(learners, bank, report)
        save_rows(dest / f'rows_{label}.json.gz', control_rows)
        torch_save(dest / f'actor_{label}.pt', {'identity': ident, 'networks': networks, 'arm': arm})
        controls[label] = {'summary': aggregate(control_rows), 'rows_sha256': sha(dest / f'rows_{label}.json.gz'),
                           'actor_sha256': sha(dest / f'actor_{label}.pt')}
    result = {'bc_sha256': sha(pair(fold, seed, root) / 'actor.pt'), 'controls': controls, 'identity': ident,
        'code': identity(), 'arm': arm, 'fold': fold, 'seed': seed, 'stack': stack(device),
        'encoder_sha256': rec['checkpoint_sha256'], 'checkpoint': rec['checkpoint'],
        'actor_sha256': sha(dest / 'actor.pt'), 'evaluation_sha256': hashes,
        'summary': aggregate(evals['rows']), 'evaluations': {k: aggregate(v) for k, v in evals.items()},
        'curve': state['curve'], 'diagnostics': state['diagnostics'], 'selected_update': state['best']['update'],
        'on_policy_ticks': CFG['ticks'], 'processed_commands': state['commands'],
        'counterfactual_steps': state['branches'], 'seconds': state['seconds'] + time.time() - start,
        'evaluation_seconds': time.time() - t_eval,
        'actor_parameters': [sum(p.numel() for p in a.parameters()) for a in learners.actors],
        'critic_parameters': [sum(p.numel() for p in c.parameters()) for c in learners.critics]}
    write(dest / 'result.json', result)
    return 'done', f"{arm} {fold} s{seed}: E1 {result['summary']['E1']:.3f} P1 {result['summary']['P1']:.3f}"


def verify_cell(arm, fold, seed, device, root=OUT, rerun=False, gate=None):
    dest = cell_path(arm, fold, seed, root)
    r = json.loads((dest / 'result.json').read_text(encoding='utf-8'))
    model, rec = encoder(fold, seed)
    if r['identity'] != cell_identity(arm, fold, seed, rec, device, root):
        raise RuntimeError('Cell identity or execution stack mismatch')
    expected_branches = CFG['ticks'] * A if arm.endswith('_CF') else 0
    if (r['on_policy_ticks'] != CFG['ticks'] or r['counterfactual_steps'] != expected_branches
            or not 0 < r['processed_commands'] <= 2 * CFG['ticks']):
        raise RuntimeError('Training or counterfactual budget mismatch')
    ck = checked_load(dest / 'actor.pt')
    if ck['identity'] != r['identity'] or sha(dest / 'actor.pt') != r['actor_sha256']:
        raise RuntimeError('Actor checkpoint mismatch')
    report = bundles(fold, seed, CFG['report_repeats'], True)
    if set(r['evaluation_sha256']) != {n for n, _ in EVALS}:
        raise RuntimeError('Evaluation set changed')
    learners = None
    for name, kw in EVALS:
        p = dest / f'{name}.json.gz'
        if sha(p) != r['evaluation_sha256'][name]:
            raise RuntimeError('Evaluation row hash mismatch: ' + name)
        rows = json.loads(gzip.decompress(p.read_bytes()))
        if len(rows) != len(report) or aggregate(rows) != r['evaluations'][name]:
            raise RuntimeError('Evaluation count or summary differs: ' + name)
        if rerun:
            if learners is None:
                learners = Learners(arm, seed, device, model); learners.load(ck['networks'])
            assert_same(evaluate(learners, Bank(model), report, **kw), rows, f'{arm}/{fold}/s{seed}/{name}')
    if r['summary'] != r['evaluations']['rows']:
        raise RuntimeError('Primary summary differs from its rows')
    total = total_updates()
    if (r['selected_update'] != choose(r['curve'])['update'] or r['curve'][-1]['update'] != total
            or len(r['diagnostics']) != total or r['bc_sha256'] != sha(pair(fold, seed, root) / 'actor.pt')):
        raise RuntimeError('BC selection, provenance or training length mismatch')
    for u, d in enumerate(r['diagnostics']):
        if d['actor_trained'] != (u >= BC['warmup']) or d['kl_weight'] != coefficient(u, total):
            raise RuntimeError('Warm-up/KL schedule mismatch')
        if arm.endswith('_CF') and sum(v['count'] for v in d['cf_by_response'].values()) != A * CFG['n_envs'] * CFG['rollout']:
            raise RuntimeError('CF accounting mismatch')
    for label in ('initial', 'final'):
        c = checked_load(dest / f'actor_{label}.pt')
        control = r['controls'][label]; p = dest / f'rows_{label}.json.gz'
        if c['identity'] != r['identity'] or sha(dest / f'actor_{label}.pt') != control['actor_sha256'] or sha(p) != control['rows_sha256']:
            raise RuntimeError('Control checkpoint/row integrity failure')
        saved = json.loads(gzip.decompress(p.read_bytes()))
        if label == 'initial':
            bc = checked_load(pair(fold, seed, root) / 'actor.pt')['actor']
            if any(not torch.equal(v, bc[k]) for k, v in c['networks']['actors'].items()):
                raise RuntimeError('Arm did not start from matched BC weights')
        if aggregate(saved) != control['summary']:
            raise RuntimeError('Control summary mismatch')
        if rerun:
            net = Learners(arm, seed, device, model); net.load(c['networks'])
            assert_same(evaluate(net, Bank(model), report), saved, f'{arm}/{fold}/s{seed}/{label}')
    if r['selected_update'] <= BC['warmup'] and r['summary'] != r['controls']['initial']['summary']:
        raise RuntimeError('Actor changed before its first update')
    if len(r['curve']) != HP['n_evals'] + 1 or r['curve'][0]['update'] != 0 or \
            sorted({c['update'] for c in r['curve']}) != [c['update'] for c in r['curve']]:
        raise RuntimeError('Evaluation schedule changed')
    if gate is not None:
        student = gate['pairs'][f'{fold}/s{seed}']['student']
        assert_same({k: v for k, v in r['curve'][0].items() if k != 'update'}, student, 'clone start')
    if rerun:
        sel = bundles(fold, seed, CFG['select_repeats'])
        for filename, index in [('actor.pt', r['selected_update']), ('actor_initial.pt', 0), ('actor_final.pt', total)]:
            net = Learners(arm, seed, device, model); net.load(checked_load(dest / filename)['networks'])
            actual = aggregate(evaluate(net, Bank(model), sel))
            assert_same(dict(update=index, **actual), next(q for q in r['curve'] if q['update'] == index), filename)
    return r
