"""Resumable three-arm pilot cells (adapted from camlds_diagnostic/train.py; the parent file is not edited).

A cell = (scenario, seed, encoder, learner). Initial, final and selected policies are saved and evaluated
separately; selection uses validation bundles only. verify_cell() replays every saved evaluation exactly.
"""
import json
import random
import time
from collections import Counter
from pathlib import Path
import numpy as np
import torch
import world_v3 as W                                   # first: puts the parent folders on sys.path
import common                                          # camlds_diagnostic (read-only import)
from common import C, A, Source, bundles, aggregate, save_rows, load_rows, fold
from world import bank_of                              # camlds_diagnostic/world.py
from rn_learning import torch_save, checked_load      # role_network_full (read-only import)
import instrument
import learners_v3 as L

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / 'AUDIT_SPEC.json').read_text(encoding='utf-8'))
CONDITIONS = ('primary', 'no_handoffs', 'no_packets')


def settings(world):
    p = SPEC['pilot']
    return dict(p['budget'], world=world, world_spec=SPEC['worlds'][world], conditions=list(CONDITIONS))


def plan():
    p = SPEC['pilot']
    return [(s, seed, p['encoder'].split(',')[0].split()[0], name) for s in p['scenarios'] for seed in p['seeds']
            for name in L.LEARNERS]


def cell_dir(key, root):
    s, seed, arch, learner = key
    return Path(root) / 'cells' / ('S' + s) / f's{seed}' / arch / learner


def make_env(opts, bank, condition='primary'):
    return W.make(opts['world_spec'], bank, handoffs=condition != 'no_handoffs', messages=condition != 'no_packets')


def evaluate(net, bank, bundle_list, opts, condition='primary'):
    rows = []
    act = lambda e: net.actions(e.local()[None], greedy=True)[0][0]
    for bundle in bundle_list:
        e = make_env(opts, bank, condition)
        row, F = instrument.episode(e, bundle, act)
        row.pop('trace_steps')
        row.update(runs=[s.run_id for s in bundle[0]], offsets=list(bundle[1]), funnel=dict(F),
                   draws_sha256=__import__('hashlib').sha256(b''.join(s.u.tobytes() for s in bundle[0])).hexdigest())
        rows.append(row)
    return C.paths._clean(rows)


def select(curve):
    return max((x for x in curve if x['update'] > 0), key=lambda x: (x['E1'], x['P1'] if x['P1'] is not None else -1., -x['update']))


def encoder(s, seed, arch):
    """The verified camlds_diagnostic encoder of the same fold and seed (restored from its exported copy)."""
    if arch == 'no_history':
        return None, None
    import run_diagnostic                              # camlds_diagnostic (read-only import)
    run_diagnostic.restore_encoder(s, seed, arch)
    return common.encoder(s, seed, arch)


def cell_identity(key, rec, device, opts):
    import audit_v3
    return C.paths.fingerprint(dict(code=audit_v3.code_identity(), key=list(key),
                                    encoder=rec['checkpoint_sha256'] if rec else None,
                                    stack=C.stack(device), options=opts))


def summarize(rows, focal):
    return dict(focal=aggregate(rows, focal), bundle=aggregate(rows),
                ret=float(np.mean([r['return'] for r in rows])),
                components={k: float(np.mean([r['components'].get(k, 0) for r in rows]))
                            for k in ('engaged', 'new', 'exposure', 'chain', 'goal_loss', 'cost')},
                funnel=dict(sum((Counter(r['funnel']) for r in rows), Counter())))


def train_cell(key, device, root, opts, supplied=None, stop_after=None):
    C.setup()
    s, seed, arch, name = key
    model, rec = supplied if supplied is not None else encoder(s, seed, arch)
    ident = cell_identity(key, rec, device, opts)
    dest = cell_dir(key, root); dest.mkdir(parents=True, exist_ok=True)
    if (dest / 'result.json').exists():
        verify_cell(key, device, root, opts, supplied, rerun=False)
        return str(key) + ' already complete'
    net = L.Learners(name, seed, device, model, arch != 'no_history', bool(opts['world_spec']['v3'].get('profiles')))
    bank = bank_of(model)
    L_seed = 39000 + seed
    random.seed(seed); np.random.seed(seed); torch.manual_seed(L_seed)
    source = Source(s, seed)
    envs = [make_env(opts, bank) for _ in range(opts['n_envs'])]
    for e in envs:
        e.reset(source.next())
    sel = bundles(s, seed, 'select')
    state = dict(update=0, curve=[], diagnostics=[], best=None, initial=net.state(), stats=Counter(), seconds=0.)
    resume = dest / 'resume.pt'
    if resume.exists():
        saved = checked_load(resume)                    # raises on a corrupted or tampered checkpoint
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
        state['curve'].append(dict(update=0, **aggregate(evaluate(net, bank, sel, opts))))
    for u in range(state['update'], opts['updates']):
        b, stats = L.collect(net, envs, source, opts['rollout'])
        state['diagnostics'].append(dict(update=u + 1, **L.update(net, b), cf=dict(stats)))
        state['stats'].update(stats); state['update'] = u + 1
        if (u + 1) % opts['evaluate_every'] == 0 or u + 1 == opts['updates']:
            item = dict(update=u + 1, **aggregate(evaluate(net, bank, sel, opts)))
            state['curve'].append(item)
            if select(state['curve'])['update'] == u + 1:
                state['best'] = dict(update=u + 1, net=net.state())
            print(f'{key} update {u + 1}/{opts["updates"]} select E1={item["E1"]:.3f} P1={item["P1"]}', flush=True)
        if (u + 1) % 8 == 0 or u + 1 in (opts['updates'], stop_after):
            state['seconds'] += time.time() - start; start = time.time()
            torch_save(resume, dict(identity=ident, net=net.state(), optimizers=[o.state_dict() for o in net.oa + net.oc],
                agent_rngs=net.rngs, source=source, envs=envs, state=state, random=random.getstate(),
                numpy=np.random.get_state(), torch=torch.get_rng_state(),
                cuda=torch.cuda.get_rng_state_all() if device == 'cuda' else []))
        if u + 1 == stop_after:
            return 'intentional interruption'
    final = net.state()
    report = bundles(s, seed)
    hashes, summaries = {}, {}
    focal = set(fold(s)['test_runs'])
    for label, weights in [('initial', state['initial']), ('final', final), ('selected', state['best']['net'])]:
        torch_save(dest / (label + '.pt'), dict(identity=ident, net=weights))
        hashes[label + '.pt'] = C.sha(dest / (label + '.pt'))
        net.load(weights)
        for condition in opts['conditions'] if label == 'selected' else ['primary']:
            rows = evaluate(net, bank, report, opts, condition)
            filename = f'{label}_{condition}.json.gz'
            save_rows(dest / filename, rows); hashes[filename] = C.sha(dest / filename)
            summaries[label + '/' + condition] = summarize(rows, focal)
    ticks = opts['updates'] * opts['n_envs'] * opts['rollout']
    result = dict(identity=ident, key=list(key), options=opts, stack=C.stack(device), encoder=rec, hashes=hashes,
                  summaries=summaries, selected_update=state['best']['update'], curve=state['curve'],
                  diagnostics=state['diagnostics'], ticks=ticks, commands=state['stats']['commands'],
                  counterfactual_steps=state['stats'].get('cf_branches', 0), cf_stats=dict(state['stats']),
                  seconds=state['seconds'] + time.time() - start, training_run_counts=source.counts,
                  structure=net.structure())
    C.write(dest / 'result.json', result)
    return f'{key} completed ({result["seconds"]:.0f}s)'


def verify_cell(key, device, root, opts, supplied=None, rerun=True):
    s, seed, arch, name = key
    model, rec = supplied if supplied is not None else encoder(s, seed, arch)
    dest = cell_dir(key, root); r = C.read(dest / 'result.json')
    C.assert_same(r['identity'], cell_identity(key, rec, device, opts), 'cell identity/stack')
    C.assert_same(r['key'], list(key), 'cell label')
    C.assert_same(r['options'], opts, 'cell options')
    C.assert_same(r['encoder'], rec, 'encoder provenance')
    ticks = opts['updates'] * opts['n_envs'] * opts['rollout']
    if r['ticks'] != ticks or r['counterfactual_steps'] != (ticks * A if name == 'MAPPO_CF' else 0):
        raise RuntimeError('Budget/CF mismatch')
    net = L.Learners(name, seed, device, model, arch != 'no_history', bool(opts['world_spec']['v3'].get('profiles')))
    C.assert_same(r['structure'], net.structure(), 'learner structure')
    n = 1 if net.central else A
    if len(r['diagnostics']) != opts['updates'] or r['selected_update'] != select(r['curve'])['update']:
        raise RuntimeError('Training/selection incomplete')
    if set(r['training_run_counts']) != set(fold(s)['train_runs']):
        raise RuntimeError('Training population differs')
    for u, d in enumerate(r['diagnostics'], 1):
        if d['update'] != u or len(d['agents']) != n or any(v['samples'] != opts['n_envs'] * opts['rollout'] * (A if n == 1 else 1) for v in d['agents']):
            raise RuntimeError('Agent rollout/update accounting differs')
    expected = [0] + [u for u in range(1, opts['updates'] + 1) if u % opts['evaluate_every'] == 0 or u == opts['updates']]
    if [v['update'] for v in r['curve']] != expected:
        raise RuntimeError('Learning curve missing updates')
    files = {label + '.pt' for label in ('initial', 'final', 'selected')}
    files |= {f'{label}_{c}.json.gz' for label in ('initial', 'final', 'selected')
              for c in (opts['conditions'] if label == 'selected' else ['primary'])}
    if set(r['hashes']) != files:
        raise RuntimeError('Missing evaluation or model file')
    for p, digest in r['hashes'].items():
        if C.sha(dest / p) != digest:
            raise RuntimeError('Artifact changed: ' + p)
    focal = set(fold(s)['test_runs']); bs = bundles(s, seed); bank = bank_of(model)
    initial_expected = net.state()
    for label in ('initial', 'final', 'selected'):
        ck = checked_load(dest / (label + '.pt'))
        if ck['identity'] != r['identity']:
            raise RuntimeError('Wrong saved model identity')
        net.load(ck['net'])
        if label == 'initial':
            for k, value in initial_expected['actors'].items():
                if not torch.equal(value.detach().cpu(), ck['net']['actors'][k].detach().cpu()):
                    raise RuntimeError('Wrong initial actor')
        for condition in opts['conditions'] if label == 'selected' else ['primary']:
            rows = load_rows(dest / f'{label}_{condition}.json.gz')
            if len(rows) != len(bs) or set(aggregate(rows, focal)['runs']) != focal:
                raise RuntimeError('Coverage incomplete')
            C.assert_same(summarize(rows, focal), r['summaries'][label + '/' + condition], 'summary')
            for row, bundle in zip(rows, bs):
                if row['runs'] != [v.run_id for v in bundle[0]] or row['offsets'] != [0, 0]:
                    raise RuntimeError('Evaluation pairing differs')
            if rerun:
                C.assert_same(evaluate(net, bank, bs, opts, condition), rows, label + '/' + condition + ' full replay')
        if rerun:
            u = 0 if label == 'initial' else opts['updates'] if label == 'final' else r['selected_update']
            item = next(q for q in r['curve'] if q['update'] == u)
            C.assert_same(dict(update=u, **aggregate(evaluate(net, bank, bundles(s, seed, 'select'), opts))), item,
                          label + ' selection replay')
    return r
