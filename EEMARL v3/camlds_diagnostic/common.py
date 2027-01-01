"""An isolated all-scenario development study; no modification of historical studies."""
from pathlib import Path
import functools
import hashlib
import itertools
import os
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
if os.environ.get('RN_CONFIG'):
    raise RuntimeError('Remove RN_CONFIG: this study requires the unchanged parent world.')
sys.path.insert(0, str(HERE.parent / 'role_network_full'))
sys.path.insert(0, str(HERE.parent / 'role_network_ack'))
import rn_common as C
from rn_rules import save_rows, load_rows, RuleBank

CFG = C.read(HERE / 'config.json')
OUT = HERE / 'results'
ENC = C.paths.RESULTS / 'camlds_diagnostic_encoders'
HP = dict(C.HP, n_envs=CFG['n_envs'], rollout_len=CFG['rollout'])
ARCHS = tuple(CFG['encoders'])
A, H, E = C.A, C.H, C.E


@functools.lru_cache(None)
def inventory():
    steps = C.cells.data.steps_for('main')
    groups = {s: sorted({x['run'] for x in steps if str(x['base_scenario']) == s}) for s in CFG['scenarios']}
    if set(str(x['base_scenario']) for x in steps) != set(groups) or any(not v for v in groups.values()):
        raise RuntimeError('Scenario inventory differs: never silently omit a scenario.')
    return steps, groups


def fold(scenario, training=False):
    steps, groups = inventory()
    # Three distinct validation runs from other scenarios; prefer scenarios with multiple variants.
    candidates = [v[0] for s, v in groups.items() if s != scenario and len(v) > 1]
    val = candidates[:3]
    if len(val) != 3:
        raise RuntimeError('Need three independent validation runs.')
    targets = groups[scenario]
    train = sorted(set(itertools.chain.from_iterable(groups.values())) - set(val) - set(targets))
    f = dict(fold='DIAG_S' + scenario, family='exploratory_scenario_holdout', condition='main',
             train_runs=train, val_runs=val, test_runs=targets, _steps=steps)
    if training:
        f = dict(f, test_runs=[], _steps=[x for x in steps if x['run'] in set(train + val)])
    return f


def runs(scenario, split):
    return C.cells.P.runs(fold(scenario, training=split != 'test'), split)


@functools.lru_cache(None)
def identity():
    files = list(HERE.glob('*.py')) + [HERE / 'config.json', HERE / 'Run-PC1.ps1']
    files += [HERE.parent / 'role_network_ack' / 'ack_world.py', HERE.parent / 'role_network_ack' / 'run_ack.py']
    return C.paths.fingerprint(dict(files={str(p.relative_to(REPO)): C.paths.sha_lf(p) for p in files},
        parent=C.code_id(), hp=HP, splits={s: fold(s) for s in CFG['scenarios']},
        replay_data={s: {k: runs(s, k) for k in ('train', 'val', 'test')} for s in CFG['scenarios']}))


def manifest():
    _, groups = inventory()
    return dict(identity=identity(), config=CFG, world=C.CFG, hp=HP, scenarios=groups,
                splits={s: {k: v for k, v in fold(s).items() if k != '_steps'} for s in groups},
                cells=len(plan()), encoders=len(groups) * len(CFG['seeds']) * 3,
                ticks_per_cell=CFG['updates'] * CFG['n_envs'] * CFG['rollout'],
                scope=CFG['scope'],
                caveats=['Previously used attacks; this is not independent confirmatory evidence.',
                         'S4 target uses the inherited unavailable-zone-to-entry mapping.',
                         'S4/S5/S7 each contain one run, so no within-scenario generalisation estimate.',
                         'Endpoint request/ACK metadata is common local control-plane observation; no peer logs.',
                         'MAPPO+CF versus independent IPPO changes credit AND parameter sharing AND critic information.'])


def plan():
    return [(s, seed, arch, learner) for s in CFG['scenarios'] for seed in CFG['seeds']
            for arch in ARCHS for learner in CFG['learners']]


def cell_dir(key, root=OUT):
    s, seed, arch, learner = key
    return Path(root) / 'cells' / ('S' + s) / f's{seed}' / arch / learner


def encoder(s, seed, arch, train=False, device='cpu'):
    if arch == 'no_history':
        return None, None
    f = fold(s, training=True)
    rp = C.registry.record_path(arch, f['fold'], seed, ENC / 'records')
    if train and not rp.exists():
        C.registry.adopt(arch, f, seed, device, train_missing=True,
                         out_root=ENC / 'records', train_root=ENC / 'trained')
    model, rec = C.registry.load(arch, f, seed, 'cpu', out_root=ENC / 'records')
    if rec['test_used'] or rec['update_cap'] != C.cells.R.ENCODER_BUDGET[arch] or 'SMOKE' in rec['source']:
        raise RuntimeError('Invalid encoder provenance')
    if (rec['arch'], rec['fold'], rec['seed']) != (arch, f['fold'], seed):
        raise RuntimeError('Wrong encoder cell')
    return model, rec


class Source:
    def __init__(self, scenario, seed):
        self.pool = runs(scenario, 'train')
        self.rng = np.random.default_rng(812000 + seed)
        self.meta = E.scenario_metadata(C.cells.config()[0].goals)
        self.counts = {r['id']: 0 for r in self.pool}

    def next(self):
        ix = self.rng.choice(len(self.pool), 2, replace=False)
        selected = [self.pool[i] for i in ix]
        for r in selected:
            self.counts[r['id']] += 1
        specs = tuple(E.make_spec(r, self.rng, self.meta) for r in selected)
        # Both attack streams are active from tick zero in this diagnostic study.
        return specs, (0, 0)


def bundles(scenario, seed, split='report', repeats=None):
    val = sorted(runs(scenario, 'val'), key=lambda x: x['id'])
    if split == 'select':
        pairs = list(itertools.combinations(val, 2))
    elif split == 'report':
        pairs = list(itertools.product(sorted(runs(scenario, 'test'), key=lambda x: x['id']), val))
    else:
        raise ValueError(split)
    reps = repeats if repeats is not None else CFG[split + '_repeats']
    meta = E.scenario_metadata(C.cells.config()[0].goals)
    out = []
    for pair in pairs:
        for rep in range(reps):
            specs = []
            for r in pair:
                token = int(hashlib.sha256(r['id'].encode()).hexdigest()[:12], 16)
                rng = np.random.default_rng([817000 if split == 'select' else 918000, seed, token, rep])
                specs.append(E.make_spec(r, rng, meta))
            out.append((tuple(specs), (0, 0)))
    return out


def aggregate(rows, targets=None):
    if not rows:
        raise ValueError('Empty evaluation')
    streams = [s for row in rows for s in row['streams'] if targets is None or s['run'] in targets]
    if not streams:
        raise ValueError('No focal streams')
    eligible = [s for s in streams if s['eligible']]
    total_engaged = sum(s['engaged'] for row in rows for s in row['streams'])
    return dict(E1=float(np.mean([s['engaged'] for s in streams])),
                P1=sum(s['protected'] for s in eligible) / len(eligible) if eligible else None,
                depth=float(np.mean([s['depth'] for s in streams])),
                exposure=float(np.mean([s['burned'] for s in streams])),
                cost=float(np.mean([r['cost'] for r in rows])),
                cost_per_engaged=sum(r['cost'] for r in rows) / total_engaged if total_engaged else None,
                joint_protection=float(np.mean([r['joint_protection'] for r in rows if r['joint_protection'] is not None]))
                  if any(r['joint_protection'] is not None for r in rows) else None,
                episodes=len(rows), streams=len(streams), eligible=len(eligible),
                runs=sorted({s['run'] for s in streams}),
                denials=float(np.mean([r['denials'] for r in rows])),
                handoffs=float(np.mean([r['handoffs'] for r in rows])))
