"""Read-only imports, identities and encoder-only loading. No training fallback."""
from pathlib import Path
import hashlib
import json
import os
import sys
import platform

os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
V2 = REPO / 'EEMARL v2 pilot (exploratory)'
sys.path.insert(0, str(V2/'multifront'))
import mf_common as C
import mf_folds as MF
import mf_bundles as B
import mf_encoders as X
sys.path.insert(0, str(HERE))
import network_sim as S

import numpy as np
import torch

CFG = json.loads((HERE/'config.json').read_text(encoding='utf-8'))
OUT = HERE/'results'
A, NT, H = 4, C.AD.NT, C.H_DIM
if A != C.A or H != 64:
    raise RuntimeError('Unexpected upstream network dimensions')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(obj, indent=1, sort_keys=True, allow_nan=False), encoding='utf-8')
    tmp.replace(path)


def identity():
    files = list(HERE.glob('*.py'))+[HERE/'config.json']
    data={}
    runs=MF.all_runs()
    for fold in CFG['folds']:
        parts=MF.parts(MF.fold_index(fold))
        ids={r for split in ('train','select') for group in parts[split].values() for r in group}
        data[fold]={'parts':parts,'records':{r:runs[r] for r in sorted(ids)}}
    return C.paths.fingerprint({'config': CFG, 'files': {p.name:C.paths.sha_lf(p) for p in files},
        'environment':C.cells.config()[0].to_dict(),'data':data,'upstream': C.code_identity()})


def stack(device):
    return {'device':device, 'torch':str(torch.__version__), 'cuda':torch.version.cuda,
            'threads':torch.get_num_threads(), 'numpy':np.__version__, 'python':platform.python_version(),
            'gpu':torch.cuda.get_device_name(0) if device=='cuda' and torch.cuda.is_available() else None}


def setup_threads():
    torch.set_num_threads(int(os.environ.get('PILOT_THREADS','1')))
    torch.use_deterministic_algorithms(True)
    if torch.cuda.is_available():
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False


def encoder(fold, seed):
    # Existing confirmation encoders first, then original multifront encoders.
    homes = [C.paths.RESULTS/'tuning_study', X.HOME]
    errors = []
    for home in homes:
        try:
            rec = X.record(fold, seed, home)
            if rec is None:
                continue
            if rec['update_cap'] != C.cells.R.ENCODER_BUDGET['allpos']:
                raise RuntimeError('SMOKE encoder refused')
            model, checked = X.load(fold, seed, 'cpu', home)
            if checked['checkpoint_sha256'] != sha(C.paths.REPO/checked['checkpoint']):
                raise RuntimeError('Encoder hash mismatch')
            model.eval()
            for p in model.parameters():
                p.requires_grad_(False)
            return model, checked
        except Exception as exc:
            errors.append(f'{home}: {exc}')
    raise RuntimeError(f'Original trained encoder unavailable: {fold}/s{seed}. '
                       'No encoder will be trained or replaced. '+ '; '.join(errors))


def jobs():
    return [(a,f,s) for s in CFG['seeds'] for f in CFG['folds'] for a in CFG['arms']]


def cell_path(arm, fold, seed, root=OUT):
    return Path(root)/'cells'/arm/fold/f's{seed}'


class Source:
    """Same per-seed episode sequence for all arms. Random starts, no future-zone alignment."""
    def __init__(self, fold, seed, cfg):
        self.rng = np.random.default_rng(831000+seed)
        self.groups = list(MF.parts(MF.fold_index(fold))['train'].values())
        self.cfg = cfg
        self.meta = C.E.scenario_metadata(cfg.goals)

    def next(self):
        runs = MF.all_runs()
        ids = [g[int(self.rng.integers(len(g)))] for g in self.groups]
        order = self.rng.permutation(len(ids))
        ids = [ids[i] for i in order]
        off = self.rng.integers(0,5,len(ids))
        off = tuple(int(x) for x in off-off.min())
        specs = tuple(C.E.make_spec(runs[r], self.rng, self.meta) for r in ids)
        from bundles import Bundle
        return Bundle(specs,off,{'runs':ids,'offsets':list(off)})


def evaluation_bundles(fold, seed, n, reporting=False):
    return B.fixed_bundles('select',fold,seed+(190000 if reporting else 180000),n,
                           C.cells.config()[0],starts='staggered')
