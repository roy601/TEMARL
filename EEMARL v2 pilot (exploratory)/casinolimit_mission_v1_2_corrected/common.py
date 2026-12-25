"""Data, folds and evaluation bundles for mission v1.2 (the same bundles as v1.1's rule audit)."""
import hashlib
import importlib.util
import json
import random
from pathlib import Path

from mission import MACHINES

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = REPO / 'casinolimit_real/out/steps.jsonl'
SPLIT = REPO / 'casinolimit_encoder/cl_split.py'
FOLDS = ('CL1', 'CL2', 'CL3', 'CL4', 'CL5')
_CACHE = {}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def corpus():
    if 'c' not in _CACHE:
        rows = [json.loads(line) for line in DATA.read_text(encoding='utf-8').splitlines() if line.strip()]
        if not rows or any(s['machine'] not in MACHINES for s in rows):
            raise ValueError('missing data or unknown CasinoLimit machine')
        spec = importlib.util.spec_from_file_location('mission_split', SPLIT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        folds = module.folds(rows)
        by = {}
        for s in rows:
            by.setdefault(s['run'], []).append(s)
        runs = {}
        for rid, seq in by.items():
            seq = sorted(seq, key=lambda s: s['exec_index'])
            if len({s['exec_index'] for s in seq}) != len(seq):
                raise ValueError('duplicate command index')
            runs[rid] = dict(id=rid, commands=[dict(labels=tuple(s['techniques_parent']), machine=s['machine'],
                                                    time=s['start']) for s in seq])
        _CACHE['c'] = (runs, folds)
    return _CACHE['c']


def fold_runs(fold, split):
    runs, folds = corpus()
    return sorted(r for r in folds[FOLDS.index(fold)][split + '_runs'] if len(runs[r]['commands']) >= 8)


def bundles(fold, split, n=12, repeats=3):
    """Balanced circular deal. Every usable attacker appears three times per repeat.

    n is retained for API compatibility. Coverage determines the actual bundle count.
    """
    if split not in ('val','test') or type(repeats) is not int or repeats<1:
        raise ValueError('valid split and positive integer repeats required')
    runs, _ = corpus()
    fi = FOLDS.index(fold)
    ids = fold_runs(fold, split)
    rng = random.Random((479010 if split == 'val' else 579010) + fi)
    if len(ids)<3:
        raise ValueError('at least three distinct attackers required')
    rng.shuffle(ids)
    out = []
    for b in range(len(ids)):
        picked = [ids[(b+j)%len(ids)] for j in range(3)]
        for rep in range(repeats):
            out.append(dict(fold=fold, split=split, bundle=b, repeat=rep, runs=picked,
                            seed=(0 if split == 'val' else 500000) + fi * 1000000 + b * 100 + rep))
    return out


def coverage(split):
    import collections
    result={}
    for fold in FOLDS:
        jobs=bundles(fold,split)
        counts=collections.Counter(r for j in jobs for r in j['runs'])
        expected=fold_runs(fold,split)
        if set(counts)!=set(expected) or set(counts.values())!={9}:
            raise AssertionError('coverage or balanced appearances failed')
        result[fold]=dict(attackers=expected,appearances=dict(sorted(counts.items())),episodes=len(jobs),
                          unique_attackers=len(counts))
    result['total_attackers']=sum(result[f]['unique_attackers'] for f in FOLDS)
    result['total_episodes']=sum(result[f]['episodes'] for f in FOLDS)
    if result['total_attackers']!=96:
        raise AssertionError('expected all 96 usable recorded attackers')
    return result
