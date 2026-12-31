"""Protocol cloning on TRAINING runs only and the 30-pair cloning gate (forked from aarf_bc_pilot/bc.py).

Every arm of a (fold, seed) starts from the same clone, so PPO is measured against its own matched start.
The gate replays student and teacher on the validation SELECT draws (never the report draws).
"""
import hashlib
from functools import lru_cache
from pathlib import Path
import json
import tempfile
import numpy as np
import torch

from rn_common import A, H, E, CFG, OUT, paths, code_id, encoder, bundles, stack, sha, write, assert_same, Source, runs, pairs
from rn_learning import Learners, evaluate, checked_load, torch_save, logits
from rn_rules import actions, aggregate, play
from rn_world import Bank, Network, LOCAL, D

SPEC = CFG['bc']
METRICS = ('E1', 'P1', 'depth', 'cost_per_engaged')


@lru_cache(None)
def identity():
    return paths.fingerprint(dict(parent=code_id(), spec=SPEC))


def require_audit(allow_failed_gate=False):
    proof = json.loads((OUT / 'AUDIT_VERIFY.json').read_text())
    saved = json.loads((OUT / 'AUDIT.json').read_text())
    if not (proof['passed'] and proof['code'] == saved['code'] == code_id()):
        raise RuntimeError('Audit missing, unverified or stale: run the audit stages first')
    if not saved['passed'] and not allow_failed_gate:
        raise RuntimeError('The coordination feasibility gate FAILED (AUDIT.md): the run stops here by design. '
                           'An exploratory run past the gate needs --ignore-gate (study owner decision).')
    for key, digest in saved['hashes'].items():
        f, s, kind = key.split('/')
        if sha(OUT / 'audit_rows' / f / s / (kind + '.json.gz')) != digest:
            raise RuntimeError('Changed audit ' + key)
    return saved


def pair(f, s, root=OUT): return Path(root) / 'bc' / f / f's{s}'


def teach(x, scorer): return actions(x, 'protocol', scorer)


def validate_samples(x, y, scorer):
    if x.shape != (len(y), A, D) or y.shape != (len(x), A) or not len(x) or not np.isfinite(x).all():
        raise ValueError('Invalid demonstration tensors')
    for i, row in enumerate(x):
        assert_same(teach(row, scorer).tolist(), y[i].tolist(), f'BC labels[{i}]')


LABEL_KEY = 731000


def relabel(tick, rng):
    """One recorded tick with each honeypot's observed technique set re-drawn uniformly from the vocabulary
    (same set size; an empty set stays empty). Everything else in the tick is unchanged."""
    out = tick.copy()
    for i in range(A):
        block = out[i, E.O_TECH:E.O_TECH + E.NT]
        n = int((block > 0).sum())
        if n:
            block[:] = 0; block[rng.choice(E.NT, n, replace=False)] = 1
    return out


def label_copies(x, scorer, s):
    """The protocol's lure choice depends on the labels only through the fixed compatibility table E.PAYOFF (the
    published tactic mapping). Training runs show 38-39 of its 81 techniques in trap states, so a clone trained on
    them alone leaves the rule undefined for techniques that occur only in other runs. These copies of TRAINING
    ticks, labelled by the same protocol, teach the whole rule; no validation or test run is read."""
    rng = np.random.default_rng([LABEL_KEY, s])
    holds = (x[:, :, E.O_MYCOMP] > 0).any(1)
    xa = [relabel(t, rng) for k, t in enumerate(x) for _ in range(SPEC['label_copies']['trap' if holds[k] else 'other'])]
    xa = np.stack(xa).astype(x.dtype, copy=False)
    return xa, np.stack([teach(t, scorer) for t in xa])


def dataset(f, s, bank, path):
    source = Source(f, 100000 + s)
    env = Network(bank); xs = []; ys = []; ids = set()
    for _ in range(SPEC['episodes']):
        b = source.next(); ids.update(a.run_id for a in b[0]); env.reset(b)
        while not env.done:
            x = env.local(); a = teach(x, env.scorer)
            xs.append(x); ys.append(a); env.step(a)
    if not ids or not ids <= {r['id'] for r in runs(f, 'train')}:
        raise RuntimeError('Off-split demonstration')
    x = np.stack(xs); y = np.stack(ys)
    xa, ya = label_copies(x, env.scorer, s)
    x = np.concatenate([x, xa]); y = np.concatenate([y, ya])
    np.savez_compressed(path, x=x, y=y)
    with np.load(path, allow_pickle=False) as saved:
        validate_samples(saved['x'], saved['y'], env.scorer)
    digest = hashlib.sha256(x.astype('<f4', copy=False).tobytes() + y.astype('<i8', copy=False).tobytes()).hexdigest()
    return x.reshape(-1, D), y.ravel(), sorted(ids), digest


def soften(actor):
    with torch.no_grad():
        for param in actor.head[-1].parameters():
            param.mul_(SPEC['scale'])


def weighted_cross_entropy(z, y, weights):
    """F.cross_entropy(z, y, weight=weights) (mean reduction) written with log_softmax and gather: NLLLoss has no
    deterministic CUDA kernel (torch.use_deterministic_algorithms raises on it), these two have."""
    w = weights[y]
    return -(w * z.log_softmax(1).gather(1, y[:, None]).squeeze(1)).sum() / w.sum()


def fit(net, x, y):
    actor = net.actors[0]
    opt = torch.optim.Adam(actor.parameters(), lr=SPEC['lr'])
    X = net.tensor(x); Y = torch.as_tensor(y, dtype=torch.long, device=net.device)
    freq = torch.bincount(Y, minlength=6).float()
    weights = freq.clamp_min(1).rsqrt()
    curve = []
    print('BC train samples', len(Y), 'class counts', freq.tolist(), flush=True)
    for epoch in range(1, SPEC['epochs'] + 1):
        actor.train()
        for ix in torch.randperm(len(Y), device=net.device).split(SPEC['batch']):
            loss = weighted_cross_entropy(logits(actor, X[ix]), Y[ix], weights)
            if not torch.isfinite(loss):
                raise FloatingPointError('Invalid BC loss')
            opt.zero_grad(set_to_none=True); loss.backward()
            torch.nn.utils.clip_grad_norm_(actor.parameters(), 1.); opt.step()
        actor.eval()
        with torch.no_grad():
            z = torch.cat([logits(actor, q) for q in X.split(2048)])
            margin = z.gather(1, Y[:, None]).flatten() - z.scatter(1, Y[:, None], -torch.inf).amax(1)
            curve.append(dict(epoch=epoch, errors=int((z.argmax(1) != Y).sum()), min_margin=float(margin.min())))
            if epoch % 10 == 0:
                print('BC training', curve[-1], flush=True)
            if curve[-1]['min_margin'] >= 2:
                break
    soften(actor)
    with torch.no_grad():
        softened = torch.cat([logits(actor, q) for q in X.split(2048)])
        if not torch.isfinite(softened).all() or not torch.equal(softened.argmax(1), z.argmax(1)):
            raise RuntimeError('Scale changed greedy actions or invalid logits')
        deviation = float(1 - softened.softmax(1).gather(1, Y[:, None]).mean())
    return dict(curve=curve, labels=freq.tolist(), sampled_disagreement=deviation,
                training_errors=curve[-1]['errors'])


def gate_checks(student, teacher):
    if any(r['E1'] <= 0 or r['P1'] is None or any(not np.isfinite(r[k]) for k in METRICS) for r in (student, teacher)):
        raise ValueError('Empty engagement or missing protection denominator')
    return {k: abs(student[k] - teacher[k]) <= SPEC['tolerance'] * abs(teacher[k]) + 1e-12 for k in METRICS}


def choose(curve):
    """Selected checkpoint: highest E1, then P1, then the earliest update, among checkpoints that keep P1 within
    p1_loss of the clone and do not raise cost per engaged above it. The clone itself (update 0) is eligible."""
    start = curve[0]
    if start['update'] != 0:
        raise ValueError('Missing clone')
    valid = [r for r in curve if r['P1'] >= start['P1'] - SPEC['p1_loss'] and r['cost_per_engaged'] <= start['cost_per_engaged']]
    return max(valid, key=lambda r: (r['E1'], r['P1'], -r['update']))


def clone_pair(f, s, device, root=OUT):
    model, rec = encoder(f, s); bank = Bank(model); folder = pair(f, s, root)
    folder.mkdir(exist_ok=True, parents=True)
    net = Learners('v1_IPPO', s, device, model)
    x, y, ids, digest = dataset(f, s, bank, folder / 'samples.npz')
    stats = fit(net, x, y)
    torch_save(folder / 'actor.pt', dict(actor=net.actors.state_dict(), code=identity(), fold=f, seed=s,
                                         encoder=rec['checkpoint_sha256']))
    write(folder / 'fit.json', dict(code=identity(), stack=stack(device), fold=f, seed=s, training_runs=ids,
        train_tensor_digest=digest, samples=len(y), sha256=sha(folder / 'actor.pt'), stats=stats,
        label_copies=SPEC['label_copies']))
    (folder / 'samples.npz').unlink()
    return f, s


def score_pair(f, s, device, audit, root=OUT, rebuild=False):
    folder = pair(f, s, root); model, enc = encoder(f, s)
    net = Learners('v1_IPPO', s, device, model)
    record = json.loads((folder / 'fit.json').read_text())
    ck = checked_load(folder / 'actor.pt')
    if (record['code'] != identity() or record['stack'] != stack(device) or record['sha256'] != sha(folder / 'actor.pt')
            or (ck['code'], ck['fold'], ck['seed']) != (identity(), f, s) or ck['encoder'] != enc['checkpoint_sha256']
            or not set(record['training_runs']) <= {r['id'] for r in runs(f, 'train')}):
        raise RuntimeError('BC provenance mismatch')
    if (record['fold'], record['seed']) != (f, s) or record['samples'] <= 0 or not record['training_runs']:
        raise RuntimeError('Invalid BC manifest')
    if not all(torch.isfinite(v).all() for v in ck['actor'].values()):
        raise RuntimeError('Invalid clone')
    net.actors.load_state_dict(ck['actor'])
    bank = Bank(model)
    if rebuild:
        with tempfile.TemporaryDirectory() as tmp:
            x, y, ids, digest = dataset(f, s, bank, Path(tmp) / 'replay.npz')
        if digest != record['train_tensor_digest'] or len(y) != record['samples'] or ids != record['training_runs']:
            raise RuntimeError('BC training-only label replay failed')
    bs = bundles(f, s, CFG['select_repeats'])
    teacher = aggregate(play(bank, bs, 'protocol'))
    student = aggregate(evaluate(net, bank, bs))
    assert_same(teacher, audit['summaries'][f'{f}/s{s}/protocol'], 'audited protocol')
    checks = gate_checks(student, teacher)
    checks['coordination_active'] = all(r['handoffs'] > 0 and r['collection_commands'] > 0 for r in (teacher, student))
    return dict(teacher=teacher, student=student, checks=checks, passed=all(checks.values()),
                actor=record['sha256'], fit=sha(folder / 'fit.json'))


def gate(device, replay=False, allow_failed_gate=False):
    """Score every clone against its teacher. replay: rebuild the training labels and compare byte for byte."""
    audit = require_audit(allow_failed_gate)
    data = {}
    for f, s in pairs():
        if not (pair(f, s) / 'fit.json').exists():
            raise RuntimeError(f'Missing clone {f}/s{s}: run the clone stage')
        rec = score_pair(f, s, device, audit, rebuild=replay); data[f'{f}/s{s}'] = rec
        print(f, s, rec['checks'], flush=True)
    report = dict(code=identity(), stack=stack(device), spec=SPEC, pairs=data, passed=all(r['passed'] for r in data.values()))
    if replay:
        assert_same(report, json.loads((OUT / 'GATE.json').read_text()), 'BC gate')
        write(OUT / 'GATE_VERIFY.json', dict(code=identity(), digest=sha(OUT / 'GATE.json'), passed=report['passed']))
    else:
        if (OUT / 'GATE.json').exists():
            assert_same(report, json.loads((OUT / 'GATE.json').read_text()), 'prior BC gate')
        else:
            write(OUT / 'GATE.json', report)
        lines = ['# Cloning gate: 2% relative tolerance per endpoint, every fold and seed (validation SELECT draws)', '',
                 '| Pair | Policy | E1 | P1 | Depth | Cost/engaged | Handoffs | Collection commands | Failed checks |',
                 '|---|---|---:|---:|---:|---:|---:|---:|---|']
        for key, v in data.items():
            for name in ('teacher', 'student'):
                lines.append('| ' + key + ' | ' + name + ' | ' + ' | '.join(f'{v[name][m]:.5f}' for m in
                             METRICS + ('handoffs', 'collection_commands')) + ' | ' +
                             (', '.join(k for k, b in v['checks'].items() if not b) if name == 'student' else '') + ' |')
        (OUT / 'GATE.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return report['passed']


def require_gate(device):
    proof = json.loads((OUT / 'GATE_VERIFY.json').read_text())
    data = json.loads((OUT / 'GATE.json').read_text())
    if (not proof['passed'] or not data['passed'] or proof['code'] != identity() or
            proof['digest'] != sha(OUT / 'GATE.json') or data['stack'] != stack(device)
            or set(data['pairs']) != {f'{f}/s{s}' for f, s in pairs()}):
        raise RuntimeError('Unverified or failed cloning gate')
    for f, s in pairs():
        folder = pair(f, s); row = data['pairs'][f'{f}/s{s}']
        if not row['passed'] or sha(folder / 'actor.pt') != row['actor'] or sha(folder / 'fit.json') != row['fit']:
            raise RuntimeError('Invalid BC actor or score')
