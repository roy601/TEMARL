"""Validation-only selection within each fold, applied to that fold's test attackers."""
import argparse
import json
import frontier as F
from common import FOLDS,fold_runs,coverage


def sliced(row,fold,split):
    ids=set(fold_runs(fold,split))
    return dict(row,metrics=row['fold_metrics'][fold],
                attackers={k:v for k,v in row['attackers'].items() if k in ids},
                bundles={k:v for k,v in row['bundles'].items() if k.startswith(fold+'/')})


def choose(val):
    out={}
    views={fold:[sliced(r,fold,'val') for r in val] for fold in FOLDS}
    for setting in F.SETTINGS:
        for factor in (.75,1.):
            for structure,signal in [('independent',s) for s in F.SIGNALS]+[('centralized','seq')]:
                name=f'{setting}|{factor}|{structure}|{signal}'
                out[name]={}
                for fold in FOLDS:
                    rows=views[fold]
                    bf=F.single(rows,setting,'best_fixed');nl=F.single(rows,setting,'null_policy')
                    budget=bf['metrics']['cost_per_bundle']*factor
                    _,points=F.frontier_of(rows,setting,structure,0,signal,nl)
                    value,args=F.hull_at(points,budget)
                    out[name][fold]=dict(budget=budget,val_P1=value,mixture=[dict(weight=w,key=r['key']) for w,r in args])
    return out


def combined(choices,rows,split):
    by={r['key']:r for r in rows};attackers={};metrics={};total_episodes=0
    for fold,choice in choices.items():
        args=[(a['weight'],sliced(by[a['key']],fold,split)) for a in choice['mixture']]
        episodes=args[0][1]['metrics']['episodes'];total_episodes+=episodes
        for key in ('E1','depth','cost_per_bundle'):
            metrics[key]=metrics.get(key,0.)+episodes*F.mix_metric(args,key)
        for rid in args[0][1]['attackers']:
            if rid in attackers:raise AssertionError('same attacker assigned to multiple evaluation folds')
            attackers[rid]=[sum(w*r['attackers'][rid][j] for w,r in args) for j in range(3)]
    metrics={k:v/total_episodes for k,v in metrics.items()}
    metrics['P1']=sum(v[0] for v in attackers.values())/sum(v[1] for v in attackers.values())
    return dict(metrics=metrics,attackers=attackers)


def render():
    val=F.load_rows('val')
    choices=choose(val)
    test=F.load_rows('test')
    lines=['# Corrected v1.2.1: fold-local validation choices on previously opened test attackers','',
           'Targets, beta, hardening and full emulation are synthetic assumptions. Each fold selects thresholds, '
           'mixtures and budget on its own validation attackers, then applies them unchanged to its disjoint test attackers. '
           'This is a follow-up on previously opened data. New timing and balanced coverage change the workload.', '',
           'Intervals use paired recorded-attacker clusters with repeated encounters grouped. They are conditional '
           'on this workload, omit selection uncertainty and do not fully model interactions between paired attackers. '
           'Budget is a validation mean constraint. Actual test cost can exceed it. Oracle variants use future information.', '',
           '| Setting | Budget | Rule | Val P1 | Test P1 | Test E1 | Test depth | Test cost/bundle | P1 delta vs fixed [95% interval] | P1 delta vs random [95% interval] |',
           '|---|---|---|---:|---:|---:|---:|---:|---|---|']
    for setting in F.SETTINGS:
        bf=F.single(test,setting,'best_fixed');b=bf['metrics']
        lines.append(f"| {setting} | - | best_fixed | - | {b['P1']:.4f} | {b['E1']:.4f} | {b['depth']:.4f} | {b['cost_per_bundle']:.4f} | - | - |")
        for factor in (.75,1.):
            results={}
            for signal in F.SIGNALS:
                key=f'{setting}|{factor}|independent|{signal}'
                results[signal]=(combined(choices[key],val,'val'),combined(choices[key],test,'test'))
            for signal,(v,r) in results.items():
                a=F.boot_mix([(1.,r)],[(1.,bf)])
                d=F.boot_mix([(1.,r)],[(1.,results['random'][1])])
                fmt=lambda x:f'{x[0]:+.4f} [{x[1]:+.4f}, {x[2]:+.4f}]'
                m=r['metrics']
                lines.append(f"| {setting} | {factor}B | {signal} | {v['metrics']['P1']:.4f} | {m['P1']:.4f} | {m['E1']:.4f} | {m['depth']:.4f} | {m['cost_per_bundle']:.4f} | {fmt(a)} | {fmt(d)} |")
            key=f'{setting}|{factor}|centralized|seq'
            central=combined(choices[key],test,'test')
            d=F.boot_mix([(1.,central)],[(1.,results['seq'][1])])
            lines.append(f'| {setting} | {factor}B | centralized - independent (seq) | - | {d[0]:+.4f} [{d[1]:+.4f}, {d[2]:+.4f}] | - | - | - | - | - |')
    cov=coverage('test')
    lines+=['','## Coverage','',f"All {cov['total_attackers']} usable attackers appear in {cov['total_episodes']} test episodes. Every attacker has nine appearances across three positions and three draws. P1 uses only target-eligible attackers.", '',
            '| Fold | Unique test attackers | Episodes |','|---|---:|---:|']
    lines.extend(f"| {f} | {cov[f]['unique_attackers']} | {cov[f]['episodes']} |" for f in FOLDS)
    return '\n'.join(lines)+'\n',choices


def main():
    p=argparse.ArgumentParser();p.add_argument('--verify',action='store_true');a=p.parse_args()
    text,choices=render();path=F.OUT/'TEST_FIXED.md';cp=F.OUT/'VALIDATION_CHOICES.json'
    if a.verify:
        if path.read_text(encoding='utf-8')!=text or json.loads(cp.read_text(encoding='utf-8'))!=choices:
            raise ValueError('fixed report or validation choices differ from recomputation')
        print('FIXED REPORT VERIFY PASS: fold-local selection and regenerated table match')
    else:
        path.write_text(text,encoding='utf-8');cp.write_text(json.dumps(choices,indent=1,sort_keys=True),encoding='utf-8')
        print('Wrote corrected TEST_FIXED.md and VALIDATION_CHOICES.json')


if __name__=='__main__':main()
