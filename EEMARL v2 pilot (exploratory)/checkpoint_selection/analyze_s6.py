"""Retrospective validation-curve diagnosis; never evaluates unavailable checkpoints."""
from pathlib import Path
import gzip,json,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent/'goal_loss_transfer/results/S6/goal_loss/schedule/cells'
def analyze():
    rows=[];lines=['# S6 goal-loss training-curve diagnosis','',
    'Retrospective exploratory analysis of existing validation curves. Alternative weights were not retained, so alternative final-evaluation scores are unknown. The 95% floor is a proposed trade-off, not a guarantee of final engagement.','',
    '| Learner | Seed | E1-first update | Selection E1 | Selection P1 | P1-floor update | Selection E1 | Selection P1 | EV first/last 20 updates |','|---|---|---|---|---|---|---|---|---|']
    for arm in ('allpos_MAPPO','allpos_IPPO'):
        for seed in range(5):
            path=ROOT/arm/'S6'/f's{seed}'/'result.json';r=json.loads(path.read_text())
            curve=[x for x in r['curve'] if x.get('selectable',True)]
            first=max(curve,key=lambda x:(x['val_E1'],x['val_P1']))
            alt=max((x for x in curve if x['val_E1']>=.95*first['val_E1']),key=lambda x:(x['val_P1'],x['val_E1']))
            with gzip.open(path.parent/'training_diagnostics.json.gz','rt') as f:ds=json.load(f)
            ev=[sum(x['explained_variance'] for x in part)/len(part) for part in (ds[:20],ds[-20:])]
            row=dict(arm=arm,seed=seed,result_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),e1_first=first,p1_floor=alt,explained_variance_early_late=ev)
            rows.append(row)
            lines.append(f"| {arm} | {seed} | {first['update']} | {first['val_E1']:.3f} | {first['val_P1']:.4f} | {alt['update']} | {alt['val_E1']:.3f} | {alt['val_P1']:.4f} | {ev[0]:.3f} / {ev[1]:.3f} |")
    for arm in ('allpos_MAPPO','allpos_IPPO'):
        rs=[x for x in rows if x['arm']==arm]
        delta=sum(x['p1_floor']['val_P1']-x['e1_first']['val_P1'] for x in rs)/5
        changed=sum(x['p1_floor']['update']!=x['e1_first']['update'] for x in rs)
        lines+=['',f'{arm}: alternative selection changes {changed}/5 seeds; mean selection P1 difference {100*delta:.3f} percentage points.']
    lines+=['','Both learners have selection P1=0 at every recorded checkpoint for seed 0. Their final-evaluation P1 is not zero: selection draws and final draws differ. This flags noisy/limited selection evidence; it does not establish broken learning or a critic cause.',
    'A positive explained variance alone does not establish action quality or explain MAPPO-IPPO differences. This pilot must preserve the draws and reward to isolate selection. A larger selection set would be a separate experiment.']
    return rows,'\n'.join(lines)+'\n'
if __name__=='__main__':
    rows,text=analyze();out=HERE/'analysis';out.mkdir(exist_ok=True)
    (out/'S6_CURVES.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
    (out/'S6_CURVES.md').write_text(text,encoding='utf-8');print(text)
