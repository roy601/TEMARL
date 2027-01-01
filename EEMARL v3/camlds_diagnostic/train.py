"""Resumable diagnostic training, with initial/final/selected policies separately preserved."""
import copy
import random
import time
import numpy as np
import torch
from common import C, CFG, OUT, A, Source, bundles, encoder, cell_dir, identity, aggregate, save_rows, load_rows, fold
from world import environment, bank_of
from learning import Learners, collect, update, seed_all
from rn_learning import torch_save, checked_load
from evaluation import evaluate


def exact_weights_equal(actual, saved):
    """Checkpoint loading maps to CPU; compare exact values on CPU on every stack."""
    return torch.equal(actual.detach().cpu(), saved.detach().cpu())


def settings():
    return dict(updates=CFG['updates'], n_envs=CFG['n_envs'], rollout=CFG['rollout'],
                evaluate_every=CFG['evaluate_every'], conditions=CFG['diagnostic_conditions'])


def select(curve):
    # A trained policy is always shown separately; update zero is never silently called a trained winner.
    return max((x for x in curve if x['update'] > 0), key=lambda x: (x['E1'], x['P1'] if x['P1'] is not None else -1., -x['update']))


def cell_identity(key, rec, device, opts):
    return C.paths.fingerprint(dict(code=identity(), key=key, encoder=rec['checkpoint_sha256'] if rec else None,
                                    stack=C.stack(device), options=opts))


def train_cell(key, device, root=OUT, opts=None, supplied=None, stop_after=None):
    C.setup()
    opts = opts or settings()
    s, seed, arch, name = key
    model, rec = supplied if supplied is not None else encoder(s, seed, arch)
    ident = cell_identity(key, rec, device, opts)
    dest = cell_dir(key, root); dest.mkdir(parents=True, exist_ok=True)
    if (dest / 'result.json').exists():
        verify_cell(key, device, root, opts, supplied, rerun=False)
        return str(key) + ' already complete'
    net = Learners(name, seed, device, model, history=arch != 'no_history')
    bank = bank_of(model)
    seed_all(seed)
    source = Source(s, seed)
    envs = [environment(bank) for _ in range(opts['n_envs'])]
    for e in envs:
        e.reset(source.next())
    sel = bundles(s, seed, 'select')
    state = dict(update=0, curve=[], diagnostics=[], best=None, initial=net.state(), commands=0, branches=0, seconds=0.)
    resume = dest / 'resume.pt'
    if resume.exists():
        saved = checked_load(resume)
        C.assert_same(saved['identity'], ident, 'resume identity/stack')
        net.load(saved['net'])
        for o, value in zip(net.oa + net.oc, saved['optimizers']):
            o.load_state_dict(value)
        net.rngs = saved['agent_rngs']
        source, envs, state = saved['source'], saved['envs'], saved['state']
        for e in envs:
            e.bank = bank
        random.setstate(saved['random']); np.random.set_state(saved['numpy']); torch.set_rng_state(saved['torch'])
        if device == 'cuda':
            torch.cuda.set_rng_state_all(saved['cuda'])
    start = time.time()
    if not state['curve']:
        state['curve'].append(dict(update=0, **aggregate(evaluate(net, bank, sel))))
    for u in range(state['update'], opts['updates']):
        b, commands, branches = collect(net, envs, source, opts['rollout'])
        state['diagnostics'].append(dict(update=u + 1, **update(net, b)))
        state['commands'] += commands; state['branches'] += branches; state['update'] = u + 1
        if (u + 1) % opts['evaluate_every'] == 0 or u + 1 == opts['updates']:
            item = dict(update=u + 1, **aggregate(evaluate(net, bank, sel)))
            state['curve'].append(item)
            if select(state['curve'])['update'] == u + 1:
                state['best'] = dict(update=u + 1, net=net.state())
            print(f'{key} update {u + 1}/{opts["updates"]} select E1={item["E1"]:.3f} P1={item["P1"]}', flush=True)
        if (u + 1) % 8 == 0 or u + 1 in (opts['updates'], stop_after):
            state['seconds'] += time.time() - start; start = time.time()
            torch_save(resume, dict(identity=ident, net=net.state(), optimizers=[o.state_dict() for o in net.oa + net.oc],
                agent_rngs=net.rngs, source=source, envs=envs, state=state, random=random.getstate(),
                numpy=np.random.get_state(), torch=torch.get_rng_state(), cuda=torch.cuda.get_rng_state_all() if device == 'cuda' else []))
        if u + 1 == stop_after:
            return 'intentional interruption'
    final = net.state()
    report = bundles(s, seed)
    hashes = {}; summaries = {}; focal = set(fold(s)['test_runs'])
    for label, weights in [('initial', state['initial']), ('final', final), ('selected', state['best']['net'])]:
        torch_save(dest / (label + '.pt'), dict(identity=ident, net=weights))
        hashes[label + '.pt'] = C.sha(dest / (label + '.pt'))
        net.load(weights)
        for condition in opts['conditions'] if label == 'selected' else ['primary']:
            rows = evaluate(net, bank, report, condition)
            filename = f'{label}_{condition}.json.gz'
            save_rows(dest / filename, rows); hashes[filename] = C.sha(dest / filename)
            summaries[label + '/' + condition] = dict(focal=aggregate(rows, focal), bundle=aggregate(rows))
    result = dict(identity=ident, code=identity(), key=key, options=opts, stack=C.stack(device),
        encoder=rec, hashes=hashes, summaries=summaries, selected_update=state['best']['update'],
        curve=state['curve'], diagnostics=state['diagnostics'],
        ticks=opts['updates'] * opts['n_envs'] * opts['rollout'], commands=state['commands'],
        counterfactual_steps=state['branches'], seconds=state['seconds'] + time.time() - start,
        training_run_counts=source.counts, actor_parameters=[sum(p.numel() for p in a.parameters()) for a in net.actors],
        critic_parameters=[sum(p.numel() for p in c.parameters()) for c in net.critics],
        independent_optimizers=len(net.oa), independent_value_norms=len(net.norms))
    C.write(dest / 'result.json', result)
    return f'{key} completed ({result["seconds"]:.0f}s)'


def verify_cell(key, device, root=OUT, opts=None, supplied=None, rerun=True):
    opts = opts or settings()
    s, seed, arch, name = key
    model, rec = supplied if supplied is not None else encoder(s, seed, arch)
    dest = cell_dir(key, root); r = C.read(dest / 'result.json')
    C.assert_same(r['identity'], cell_identity(key, rec, device, opts), 'cell identity/stack')
    C.assert_same(r['key'], list(key), 'cell label')
    C.assert_same(r['options'], opts, 'cell options')
    C.assert_same(r['encoder'], rec, 'encoder provenance')
    C.assert_same(r['stack'], C.stack(device), 'execution stack')
    ticks = opts['updates'] * opts['n_envs'] * opts['rollout']
    if r['ticks'] != ticks or r['counterfactual_steps'] != (ticks * A if name == 'MAPPO_CF' else 0):
        raise RuntimeError('Budget/CF mismatch')
    n = 1 if name == 'MAPPO_CF' else A
    if r['independent_optimizers'] != n or r['independent_value_norms'] != n or len(r['actor_parameters']) != n or len(r['critic_parameters']) != n:
        raise RuntimeError('Independent learner structure mismatch')
    if len(r['diagnostics']) != opts['updates'] or r['selected_update'] != select(r['curve'])['update']:
        raise RuntimeError('Training/selection incomplete')
    if not 0 < r['commands'] <= 2 * ticks or set(r['training_run_counts']) != set(fold(s)['train_runs']):
        raise RuntimeError('Processed commands or training population differs')
    for u, d in enumerate(r['diagnostics'], 1):
        if d['update'] != u or len(d['agents']) != n or any(v['samples'] != opts['n_envs'] * opts['rollout'] * (A if n == 1 else 1) for v in d['agents']):
            raise RuntimeError('Agent rollout/update accounting differs')
    expected_updates = [0] + [u for u in range(1, opts['updates'] + 1) if u % opts['evaluate_every'] == 0 or u == opts['updates']]
    if [v['update'] for v in r['curve']] != expected_updates:
        raise RuntimeError('Learning curve missing updates')
    files = {label + '.pt' for label in ('initial', 'final', 'selected')}
    files |= {f'{label}_{condition}.json.gz' for label in ('initial', 'final', 'selected')
              for condition in (opts['conditions'] if label == 'selected' else ['primary'])}
    if set(r['hashes']) != files:
        raise RuntimeError('Missing evaluation or model file')
    for p, digest in r['hashes'].items():
        if C.sha(dest / p) != digest:
            raise RuntimeError('Artifact changed: ' + p)
    focal = set(fold(s)['test_runs']); bs = bundles(s, seed)
    net = Learners(name, seed, device, model, history=arch != 'no_history'); bank = bank_of(model)
    if r['actor_parameters'] != [sum(p.numel() for p in a.parameters()) for a in net.actors] or r['critic_parameters'] != [sum(p.numel() for p in c.parameters()) for c in net.critics]:
        raise RuntimeError('Network capacity record differs')
    initial_expected = net.state()
    for label in ('initial', 'final', 'selected'):
        ck = checked_load(dest / (label + '.pt'))
        if ck['identity'] != r['identity']:
            raise RuntimeError('Wrong saved model identity')
        net.load(ck['net'])
        if label == 'initial':
            for k, value in initial_expected['actors'].items():
                if not exact_weights_equal(value, ck['net']['actors'][k]):
                    raise RuntimeError('Wrong initial actor')
        for condition in opts['conditions'] if label == 'selected' else ['primary']:
            rows = load_rows(dest / f'{label}_{condition}.json.gz')
            if len(rows) != len(bs) or set(aggregate(rows, focal)['runs']) != focal:
                raise RuntimeError('Coverage incomplete')
            C.assert_same(dict(focal=aggregate(rows, focal), bundle=aggregate(rows)), r['summaries'][label + '/' + condition], 'summary')
            for row, bundle in zip(rows, bs):
                if row['runs'] != [v.run_id for v in bundle[0]] or row['offsets'] != [0, 0]:
                    raise RuntimeError('Evaluation pairing differs')
            if rerun:
                C.assert_same(evaluate(net, bank, bs, condition), rows, label + '/' + condition + ' full replay')
        if rerun:
            u = 0 if label == 'initial' else opts['updates'] if label == 'final' else r['selected_update']
            expected = next(q for q in r['curve'] if q['update'] == u)
            C.assert_same(dict(update=u, **aggregate(evaluate(net, bank, bundles(s, seed, 'select')))), expected, label + ' selection replay')
    return r
