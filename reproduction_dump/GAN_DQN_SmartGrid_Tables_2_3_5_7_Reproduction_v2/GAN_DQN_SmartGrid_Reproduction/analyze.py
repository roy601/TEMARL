"""Reporting only: aggregate measured equivalent outcomes and keep faithful comparisons NOT ATTEMPTED.
Never imports simulator or training. Smoke produces no published-versus-generated comparison.
"""
import argparse,csv,json,statistics,math
from pathlib import Path
from scipy.stats import t
ROOT=Path(__file__).resolve().parent
METHODS={'DRL-only':'drl','GAN + DRL':'gan_drl','DRL + Deception':'drl_deception','Full Model (Proposed)':'full','Full Model':'full','Static IDS':'static','Anomaly Detector':'pca','Non-adaptive DRL':'drl','Randomized Deception':'random','Proposed GAN-DRL':'full','GAN-DRL (ours)':'full'}
def csvwrite(p,rows):
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def aggregate(vals):
    n=len(vals)
    if not n:return None,None,None,None
    mu=statistics.fmean(vals)
    if n<2:return mu,None,None,None
    sd=statistics.stdev(vals);half=float(t.ppf(.975,n-1))*sd/math.sqrt(n)
    return mu,sd,mu-half,mu+half

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',required=True);a=p.parse_args();d=Path(a.input);status=json.loads((d/'run_status.json').read_text());out=d/'analysis';out.mkdir(exist_ok=True)
    with (d/'seed_metrics.csv').open(newline='') as f:raw=list(csv.DictReader(f))
    rows=[]
    for method in status['methods']:
        for metric in ['MTTC','FPR','RRL','ASR','DUS_20pct','DUS_50pct','DUS_100pct']:
            group=[r for r in raw if r['method']==method];vals=[float(r[metric]) for r in group if r[metric]!=''];mu,sd,lo,hi=aggregate(vals)
            rows.append({'method':method,'metric':metric,'profile':status['profile'],'valid_seeds':len(vals),'expected_seeds':len(group),'mean':mu,'sample_sd':sd,'ci95_low':lo,'ci95_high':hi})
    csvwrite(out/'equivalent_aggregates.csv',rows)
    by={(r['method'],r['metric']):r for r in rows}
    for table in [2,3,5,7]:
        if table not in json.loads((d/'identity.json').read_text())['tables']:continue
        if table==2: pairs=[(m,k) for m in ['drl','gan_drl','drl_deception','full'] for k in ['MTTC','FPR','RRL']]
        elif table==3:pairs=[(m,'MTTC') for m in ['static','pca','drl','random','full']]
        elif table==5:pairs=[('full',k) for k in ['DUS_20pct','DUS_50pct','DUS_100pct']]
        else:pairs=[(m,'ASR') for m in ['static','drl','full']]
        selected=[by[p] for p in pairs];csvwrite(out/f'table{table}_equivalent.csv',selected)
        lines=[f'# Table {table} shape — {status["profile"]} equivalent only','','No published comparison or numerical match claim. Empty cells mean no event / insufficient seeds.','','| Method | Metric | Mean | SD | Valid seeds |','|---|---|---:|---:|---:|']
        for r in selected:
            fmt=lambda v:'undefined' if v is None else f'{v:.6g}'
            lines.append(f'| {r["method"]} | {r["metric"]} | {fmt(r["mean"])} | {fmt(r["sample_sd"])} | {r["valid_seeds"]}/{r["expected_seeds"]} |')
        (out/f'table{table}_equivalent.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    # Original registry is kept separate. No generated value because faithful mode blocked.
    with (ROOT/'reference/TARGETS.csv').open(newline='') as f:targets=list(csv.DictReader(f))
    csvwrite(out/'faithful_comparison_status.csv',[{**r,'generated_value':'','verdict':'NOT ATTEMPTED'} for r in targets])
    print('Wrote independent equivalent aggregates and faithful NOT ATTEMPTED registry:',out)
if __name__=='__main__':main()
