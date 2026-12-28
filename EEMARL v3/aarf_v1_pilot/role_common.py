"""Original v1 learning components, folds and read-only encoder loading."""
from pathlib import Path
import hashlib
import itertools
import json
import os
import platform
import sys

os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(REPO/'EEMARL v.1'))
from eemarl import cells, paths
from eemarl.envs.env import E, EEMARLEnv, action_costs, validated_actions
from eemarl.marl import trainer as T
from eemarl.fusion.gmu import build_actor
from eemarl.encoders import registry
from eemarl.fusion.reliability import set_f1_np, RECENT_K, RECENT_M
import numpy as np
import torch

sys.path.insert(0,str(HERE))
M=T.M
CFG=json.loads((HERE/'config.json').read_text(encoding='utf-8'))
OUT=HERE/CFG.get('results_dir','results')
A,H,NT=E.N_AGENTS,M.H_DIM,E.NT
HP=dict(T.HP)
CFG.update(ticks=CFG['budget'],n_envs=HP['n_envs'],rollout=HP['rollout_len'],gamma=HP['gamma'])


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    q=p.with_suffix(p.suffix+'.tmp')
    q.write_text(json.dumps(paths._clean(obj),sort_keys=True,indent=1,allow_nan=False),encoding='utf-8')
    q.replace(p)


def fold(fid):
    f=cells.fold_by_id(fid)
    tr,va,te=[set(f[k+'_runs']) for k in ('train','val','test')]
    if min(len(tr),len(va))<2 or tr&va or tr&te or va&te: raise RuntimeError('Invalid split')
    return dict(f,_steps=[s for s in f['_steps'] if s['run'] in tr|va],test_runs=[])


def runs(fid,split):
    if split not in ('train','val'): raise ValueError('This pilot never opens test runs')
    return cells.P.runs(fold(fid),split)


def code_id():
    legacy=json.loads((HERE/'analysis_v0_2'/'trace_accounting.json').read_text(encoding='utf-8'))
    return paths.fingerprint({'files':{p.name:paths.sha_lf(p) for p in list(HERE.glob('*.py'))+[HERE/'topology.json']},
        'legacy_evidence':{k:legacy[k] for k in ('source_code','source_audit_canonical_sha256','source_verify_canonical_sha256')},
        'config':CFG,'v1':paths.execution_code_identity(),'hp':HP,'base':cells.config()[0].to_dict(),
        'data':{f:{s:runs(f,s) for s in ('train','val')} for f in CFG['folds']}})


def setup():
    torch.set_num_threads(int(os.environ.get('PILOT_THREADS','1')))
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False


def stack(device):
    return dict(device=device,torch=str(torch.__version__),cuda=torch.version.cuda,
                python=platform.python_version(),platform=platform.platform(),
                numpy=np.__version__,threads=torch.get_num_threads(),
                gpu=torch.cuda.get_device_name(0) if device=='cuda' else None)


def assert_same(actual,expected,label='replay'):
    """Exact recursive comparison with the first differing field; no tolerance hides a mismatch."""
    def first(a,b,p):
        if isinstance(a,dict) and isinstance(b,dict):
            if a.keys()!=b.keys():return p+': different keys'
            for key in a:
                v=first(a[key],b[key],p+'.'+str(key))
                if v:return v
            return None
        if isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)):
            if len(a)!=len(b):return p+f': length {len(a)} != {len(b)}'
            for i,(aa,bb) in enumerate(zip(a,b)):
                v=first(aa,bb,f'{p}[{i}]')
                if v:return v
            return None
        return None if a==b else p+f': actual={a!r}, expected={b!r}'
    mismatch=first(actual,expected,label)
    if mismatch:raise RuntimeError(mismatch+'; exact replay rejected')


def encoder(fid,seed):
    errors=[]
    roots=[paths.RESULTS/'exploration_pilot'/'encoders', paths.RESULTS/'goal_loss_transfer'/'encoders',
           paths.RESULTS/'encoders']
    for root in roots:
        p=registry.record_path('allpos',fid,seed,root)
        if not p.exists():
            errors.append(str(p)+' missing');continue
        try:
            rec=paths.read_json(p)
            if rec.get('test_used') or rec['update_cap']!=cells.R.ENCODER_BUDGET['allpos']:
                raise RuntimeError('Non-protocol or test-trained encoder refused')
            model,rec=registry.load('allpos',fold(fid),seed,'cpu',out_root=root)
            return model,rec
        except Exception as e: errors.append(str(p)+': '+str(e))
    raise RuntimeError(f'Cannot load original {fid}/s{seed} encoder. No retraining/substitution.\n'+'\n'.join(errors))


def plan(): return [(a,f,s) for s in CFG['seeds'] for f in CFG['folds'] for a in CFG['arms']]
def dest(a,f,s,root=OUT): return Path(root)/'cells'/a/f/f's{s}'


class Source:
    def __init__(self,fid,seed,cfg=None):
        self.runs=runs(fid,'train');self.rng=np.random.default_rng(812000+seed)
        self.cfg=cells.config()[0] if cfg is None else cfg
        self.meta=E.scenario_metadata(self.cfg.goals)
    def next(self):
        ids=self.rng.choice(len(self.runs),2,replace=False)
        specs=tuple(E.make_spec(self.runs[i],self.rng,self.meta) for i in ids)
        offsets=self.rng.integers(0,3,2);offsets-=offsets.min()
        return specs,tuple(int(x) for x in offsets)


def bundles(fid,seed,repeats,reporting=False):
    cfg=cells.config()[0];meta=E.scenario_metadata(cfg.goals);rr=runs(fid,'val')
    out=[]
    for pair in itertools.combinations(sorted(rr,key=lambda r:r['id']),2):
        for offset in ((0,0),(0,2),(2,0)):
            for rep in range(repeats):
                specs=[]
                for r in pair:
                    key=int(hashlib.sha256(r['id'].encode()).hexdigest()[:12],16)
                    rng=np.random.default_rng([918000 if reporting else 817000,seed,key,rep])
                    specs.append(E.make_spec(r,rng,meta))
                out.append((tuple(specs),offset))
    if not out: raise RuntimeError('Empty evaluation')
    return out
