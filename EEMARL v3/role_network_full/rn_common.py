"""Role network, full CAM-LDS run: folds, seeds, encoders, draws and integrity helpers.

Forked from aarf_v1_pilot/role_common.py (Tushit Roy). Changes: three folds, seeds 10-19, its own encoders
(trained here under the unchanged protocol 1.2 rule, never substituted), a guarded test split that stays closed
until CRITERIA.md is frozen, and no dependency on the pilot's result folders.
"""
from pathlib import Path
import hashlib
import itertools
import json
import os
import platform
import sys

os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / 'EEMARL v.1'))
from eemarl import cells, paths                                                     # noqa: E402
from eemarl.envs.env import E, EEMARLEnv, action_costs, validated_actions           # noqa: E402,F401
from eemarl.marl import trainer as T                                                # noqa: E402
from eemarl.fusion.gmu import build_actor                                           # noqa: E402,F401
from eemarl.encoders import registry                                                # noqa: E402
from eemarl.fusion.reliability import set_f1_np, RECENT_K, RECENT_M                 # noqa: E402,F401
import numpy as np                                                                  # noqa: E402
import torch                                                                        # noqa: E402

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
M = T.M
# RN_CONFIG: a development PREVIEW config (small plan, own results and encoder folders); never the study's results.
CONFIG = Path(os.environ.get('RN_CONFIG') or HERE / 'config.json').resolve()
CFG = json.loads(CONFIG.read_text(encoding='utf-8'))
PREVIEW = CONFIG != (HERE / 'config.json').resolve()
if PREVIEW and not (CFG.get('preview') is True and CFG['results_dir'] not in ('results', 'results_v11')
                    and CFG.get('encoder_dir', 'role_network_full') != 'role_network_full'):
    raise RuntimeError('A preview config needs "preview": true and its own results_dir and encoder_dir')
if not PREVIEW and (CFG.get('preview') or 'hp_override' in CFG or 'encoder_dir' in CFG):
    raise RuntimeError('config.json is the study config: no preview keys')
OUT = HERE / CFG['results_dir']
A, H, NT = E.N_AGENTS, M.H_DIM, E.NT
HP = dict(T.HP)
HP.update(CFG.get('hp_override', {}))
CFG.update(ticks=CFG['budget'], n_envs=HP['n_envs'], rollout=HP['rollout_len'], gamma=HP['gamma'])
ENC_HOME = paths.RESULTS / CFG.get('encoder_dir', 'role_network_full')  # registry.load needs results_standalone
ENC_RECORDS = ENC_HOME / 'encoders'
ENC_TRAINED = ENC_HOME / 'encoders_trained'
ARCH = 'allpos'
# The test split opens only after the study owner freezes CRITERIA.md: put its sha256 here in a commit.
FROZEN_CRITERIA_SHA = None


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    q = p.with_suffix(p.suffix + '.tmp')
    q.write_text(json.dumps(paths._clean(obj), sort_keys=True, indent=1, allow_nan=False), encoding='utf-8')
    q.replace(p)


def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))


def fold(fid):
    """Train and validation runs only; the test runs are removed before anything else sees the fold."""
    f = cells.fold_by_id(fid)
    tr, va, te = [set(f[k + '_runs']) for k in ('train', 'val', 'test')]
    if min(len(tr), len(va)) < 2 or tr & va or tr & te or va & te:
        raise RuntimeError('Invalid split')
    steps = [s for s in f['_steps'] if s['run'] in tr | va]
    if {s['run'] for s in steps} != tr | va:
        raise RuntimeError(f'{fid}: a training or validation run has no commands')
    return dict(f, _steps=steps, test_runs=[])


def runs(fid, split):
    if split not in ('train', 'val'):
        raise ValueError('Only train and val runs are used before the test is opened')
    return cells.P.runs(fold(fid), split)


def criteria_sha():
    p = HERE / 'CRITERIA.md'
    return sha(p) if p.exists() else None


def test_runs(fid, opened):
    """The held-out test runs; only for the gated 'opentest' stage, after the criteria freeze."""
    if not opened or FROZEN_CRITERIA_SHA is None or criteria_sha() != FROZEN_CRITERIA_SHA:
        raise RuntimeError('Test split closed: freeze CRITERIA.md first (FROZEN_CRITERIA_SHA) and give --open')
    return cells.P.runs(cells.fold_by_id(fid), 'test')


def code_files():
    return sorted([p for p in HERE.glob('*.py')] + [HERE / 'topology.json', HERE / 'config.json', HERE / 'Run-PC1.ps1'])


def code_id():
    return paths.fingerprint({'files': {p.name: paths.sha_lf(p) for p in code_files()},
        'config': CFG, 'v1': paths.execution_code_identity(), 'hp': HP, 'base': cells.config()[0].to_dict(),
        'data': {f: {s: [r['id'] for r in runs(f, s)] for s in ('train', 'val')} for f in CFG['folds']}})


def setup():
    torch.set_num_threads(int(os.environ.get('PILOT_THREADS', '1')))
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False


def stack(device):
    return dict(device=device, torch=str(torch.__version__), cuda=torch.version.cuda,
                python=platform.python_version(), platform=platform.platform(),
                numpy=np.__version__, threads=torch.get_num_threads(),
                gpu=torch.cuda.get_device_name(0) if device == 'cuda' else None)


def assert_same(actual, expected, label='replay'):
    """Exact recursive comparison naming the first differing field; no tolerance hides a mismatch."""
    def first(a, b, p):
        if isinstance(a, dict) and isinstance(b, dict):
            if a.keys() != b.keys():
                return p + ': different keys'
            for key in a:
                v = first(a[key], b[key], p + '.' + str(key))
                if v:
                    return v
            return None
        if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
            if len(a) != len(b):
                return p + f': length {len(a)} != {len(b)}'
            for i, (aa, bb) in enumerate(zip(a, b)):
                v = first(aa, bb, f'{p}[{i}]')
                if v:
                    return v
            return None
        return None if a == b else p + f': actual={a!r}, expected={b!r}'
    mismatch = first(actual, expected, label)
    if mismatch:
        raise RuntimeError(mismatch + '; exact replay rejected')


# ── encoders: trained here for seeds 10-19, the protocol 1.2 rule unchanged, train and validation runs only ──
def encoder_record_path(fid, seed): return registry.record_path(ARCH, fid, seed, ENC_RECORDS)


def train_encoder(fid, seed, device='cpu'):
    """Train (or re-verify) one frozen history encoder. registry.adopt never reads test windows."""
    rec = registry.adopt(ARCH, fold(fid), seed, device, train_missing=True,
                         out_root=ENC_RECORDS, train_root=ENC_TRAINED)
    check_encoder_record(rec, fid, seed)
    return rec


def check_encoder_record(rec, fid, seed):
    if (rec.get('test_used') or rec['update_cap'] != cells.R.ENCODER_BUDGET[ARCH] or rec['fold'] != fid
            or rec['seed'] != seed or rec['arch'] != ARCH or 'SMOKE' in rec.get('source', '')):
        raise RuntimeError(f'{fid}/s{seed}: non-protocol, smoke or test-trained encoder refused')


def encoder(fid, seed):
    """The frozen encoder of (fold, seed), only from this study's encoder folder. No substitution."""
    p = encoder_record_path(fid, seed)
    if not p.exists():
        raise RuntimeError(f'{p} missing: run the encoders stage first (no retraining or substitution here)')
    check_encoder_record(paths.read_json(p), fid, seed)
    model, rec = registry.load(ARCH, fold(fid), seed, 'cpu', out_root=ENC_RECORDS)
    check_encoder_record(rec, fid, seed)
    return model, rec


def plan():
    """(arm, fold, seed); counterfactual arms first, so the long cells start early on the worker pool."""
    return [(a, f, s) for a in CFG['arms'] for s in CFG['seeds'] for f in CFG['folds']]


def pairs(): return [(f, s) for f in CFG['folds'] for s in CFG['seeds']]


def dest(a, f, s, root=OUT): return Path(root) / 'cells' / a / f / f's{s}'


class Source:
    """Training draws: two distinct training runs per bundle, offsets 0-2 (rng 812000 + seed)."""
    def __init__(self, fid, seed, cfg=None):
        self.runs = runs(fid, 'train'); self.rng = np.random.default_rng(812000 + seed)
        self.cfg = cells.config()[0] if cfg is None else cfg
        self.meta = E.scenario_metadata(self.cfg.goals)

    def next(self):
        ids = self.rng.choice(len(self.runs), 2, replace=False)
        specs = tuple(E.make_spec(self.runs[i], self.rng, self.meta) for i in ids)
        offsets = self.rng.integers(0, 3, 2); offsets -= offsets.min()
        return specs, tuple(int(x) for x in offsets)


KEYS = {'select': 817000, 'report': 918000, 'test': 927000}


def bundles(fid, seed, repeats, reporting=False, split=None, opened=False):
    """Evaluation draws: every pair of evaluation runs x offsets (0,0),(0,2),(2,0) x repeats.
    select (checkpoint choice) and report (results) use separate keys; 'test' only after the freeze."""
    split = split or ('report' if reporting else 'select')
    cfg = cells.config()[0]; meta = E.scenario_metadata(cfg.goals)
    rr = test_runs(fid, opened) if split == 'test' else runs(fid, 'val')
    out = []
    for pair in itertools.combinations(sorted(rr, key=lambda r: r['id']), 2):
        for offset in ((0, 0), (0, 2), (2, 0)):
            for rep in range(repeats):
                specs = []
                for r in pair:
                    key = int(hashlib.sha256(r['id'].encode()).hexdigest()[:12], 16)
                    rng = np.random.default_rng([KEYS[split], seed, key, rep])
                    specs.append(E.make_spec(r, rng, meta))
                out.append((tuple(specs), offset))
    if not out:
        raise RuntimeError('Empty evaluation')
    return out
