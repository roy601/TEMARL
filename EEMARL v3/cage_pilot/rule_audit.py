"""Matched descriptive local/message rules; no privileged state is read by policies."""
import numpy as np
import gzip
import json
from functools import lru_cache
from cage_common import A, CFG, C, OUT, encoder, evaluation_bundles, identity, sha, write
from environment import History, Mission, MSGS
from learning import aggregate, save_rows

_SCORER = None


@lru_cache(maxsize=8192)
def response_scores(labels):
    global _SCORER
    if _SCORER is None:
        from cage_common import S
        _SCORER = S.ConcurrentEnv(C.cells.config()[0])
    return tuple(_SCORER.score(labels,a) for a in range(6))


def rule(local,kind):
    if kind=='fixed_low': return np.full(A,MSGS,np.int64)
    out=[]
    for i,x in enumerate(local):
        ready = x[4]>0
        count = x[13]>0  # [4 ID, ready, 7 op, engagement, count, denial]
        labels = np.flatnonzero(x[18:18+C.AD.NT])
        scores = [0.]*6
        # No simulator object or actual current command enters this rule.
        if len(labels):
            scores = response_scores(tuple(labels))
        cheap = max((1,3,4),key=lambda a:(scores[a],-a)) if count else 0
        high = 2 if scores[2]>=scores[5] else 5
        messages = x[-20:-4].reshape(A,4)
        peer_ready = bool(messages[:,2].sum()) if kind=='messages' else False
        peer_request = bool(messages[:,1].sum()) if kind=='messages' else False
        op = cheap
        if ready and (peer_request or (count and scores[high]>scores[cheap])):
            op=high
        elif not ready and (peer_request or (count and scores[high]>scores[cheap])):
            op=6
        elif kind=='messages' and cheap in (3,4) and not peer_ready:
            op=1
        msg = (2 if ready else (1 if count and cheap in (3,4) else 0)) if kind=='messages' else 0
        out.append(op*MSGS+msg)
    return np.asarray(out,np.int64)


def run(device='cpu'):
    results,hashes={},{}
    for fold in CFG['folds']:
        model,rec=encoder(fold,CFG['seeds'][0]);bank=History(model)
        bundles=evaluation_bundles(fold,CFG['seeds'][0],CFG['select_bundles'])
        results[fold]={}
        for kind in ('fixed_low','local','messages'):
            rows=[]
            for bundle in bundles:
                e=Mission(bank);e.reset(bundle)
                while not e.done: e.step(rule(e.local(),kind))
                rows.append(e.summary())
            results[fold][kind]=aggregate(rows)
            dest=OUT/'rule_rows'/fold
            dest.mkdir(parents=True,exist_ok=True)
            path=dest/f'{kind}.json.gz';save_rows(path,rows)
            hashes[f'{fold}/{kind}']=sha(path)
    write(OUT/'RULE_AUDIT.json',{'code':identity(),'results':results,'rows_hashes':hashes,
        'note':'Descriptive rule comparisons, same bundles/K1; actual spending is not forced equal. '
               'Message rule is a heuristic, not a maximum coordination value or training gate.'})
    print('RULE AUDIT COMPLETE',results,flush=True)
    return results


def verify(rerun=False):
    rec=json.loads((OUT/'RULE_AUDIT.json').read_text())
    if rec['code']!=identity(): raise RuntimeError('Stale rule audit')
    for fold in CFG['folds']:
        if rerun:
            model,_=encoder(fold,CFG['seeds'][0]);bank=History(model)
            bundles=evaluation_bundles(fold,CFG['seeds'][0],CFG['select_bundles'])
        for kind in ('fixed_low','local','messages'):
            path=OUT/'rule_rows'/fold/f'{kind}.json.gz'
            if sha(path)!=rec['rows_hashes'][f'{fold}/{kind}']: raise RuntimeError('Rule row hash differs')
            saved=json.loads(gzip.decompress(path.read_bytes()))
            if len(saved)!=CFG['select_bundles'] or aggregate(saved)!=rec['results'][fold][kind]:
                raise RuntimeError('Rule audit counts/summary differ')
            if rerun:
                rows=[]
                for bundle in bundles:
                    e=Mission(bank);e.reset(bundle)
                    while not e.done: e.step(rule(e.local(),kind))
                    rows.append(e.summary())
                if rows!=saved: raise RuntimeError('Full rule audit replay differs')
    print('RULE AUDIT VERIFY PASS',flush=True)
