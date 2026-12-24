"""No-training development audit. Standard library only, no encoder weights required."""
import argparse
from dataclasses import asdict, replace
import gzip
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import random
import statistics
import sys
import unittest

from mission import Config, episode, MACHINE_ZONE, ZONES

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = REPO/'casinolimit_real/out/steps.jsonl'
SPLIT = REPO/'casinolimit_encoder/cl_split.py'
MODES = ('independent_local','independent_patrol','coordinated_messages')
SETTINGS = {'primary':Config(), 'no_messages':Config(messages=False),
            'no_handoffs':Config(handoffs=False), 'K4':Config(k=4),
            'terminate_on_containment':Config(safe_collection=False)}


def digest(path):
    # Git may check text out as CRLF on PC2. Hash canonical LF bytes on every host.
    return hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()


def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)


def corpus():
    rows = [json.loads(line) for line in DATA.read_text(encoding='utf-8').splitlines() if line.strip()]
    if not rows or any(s['machine'] not in MACHINE_ZONE for s in rows):
        raise ValueError('missing data or unknown CasinoLimit machine')
    spec=importlib.util.spec_from_file_location('mission_split',SPLIT)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    folds=module.folds(rows)
    runs={}
    for s in rows:
        runs.setdefault(s['run'],[]).append(s)
    result={}
    for rid, seq in runs.items():
        seq=sorted(seq,key=lambda s:s['exec_index'])
        if len({s['exec_index'] for s in seq})!=len(seq):
            raise ValueError('duplicate command index')
        result[rid]=dict(id=rid,commands=[dict(labels=tuple(s['techniques_parent']),
                                             recorded_machine=s['machine'], source_row=s['source_row']) for s in seq])
    return result,folds


def manifest():
    return dict(version=2, data_sha256=digest(DATA), split_sha256=digest(SPLIT),
                files={p.name:digest(p) for p in (HERE/'mission.py',HERE/'run_audit.py')},
                modes=MODES,settings={k:asdict(v) for k,v in SETTINGS.items()},
                split='each legacy fold validation attackers; development audit, no new holdout claim')


def plan(bundles, repeats):
    runs,folds=corpus()
    jobs=[]
    for fi,f in enumerate(folds):
        ids=sorted(r for r in f['val_runs'] if len(runs[r]['commands'])>=8)
        if len(ids)<3:
            raise ValueError('three usable validation attackers required')
        rng=random.Random(479010+fi)
        for b in range(bundles):
            picked=rng.sample(ids,3)
            for repeat in range(repeats):
                jobs.append(dict(fold='CL'+str(fi+1),bundle=b,repeat=repeat,runs=picked,
                                 seed=fi*1000000+b*100+repeat))
    return runs,jobs


def aggregate(rows):
    metrics=('E1','synthetic_P1','depth','cost_per_bundle','exposed','compromise','unresolved','handoffs','high_denials')
    out={k:statistics.mean(r['metrics'][k] for r in rows) for k in metrics}
    cost=sum(r['metrics']['cost_per_bundle'] for r in rows)
    engaged=sum(r['metrics']['engaged_total'] for r in rows)
    out['cost_per_engaged']=cost/engaged if engaged else None
    return out


def report(rows, path):
    text=['# CasinoLimit safe collection after containment: rule audit','',
          'Development rule evaluation only. Four fixed honeypots, K=1 primary, three simultaneous recorded command streams. '
          'Mission movement and objectives are synthetic. Isolated sessions can process remaining recorded commands '
          'in the decoy until trace exhaustion or deception exposure. No MAPPO/IPPO training is reported.', '',
          'Every legacy fold contributes validation attackers. These sets overlap with other folds\' training/test roles; '
          'folds and stochastic repeats are not independent new attacks. No significance or automatic PASS claim.', '',
          '| Setting | Rule | E1/stream | Synthetic P1 | Depth/stream | Cost/bundle | Cost/engaged | Compromised | Unresolved | Handoffs/bundle |',
          '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for setting, mode in itertools.product(SETTINGS,MODES):
        a=aggregate([r for r in rows if r['setting']==setting and r['mode']==mode])
        c='N/A' if a['cost_per_engaged'] is None else f"{a['cost_per_engaged']:.4f}"
        text.append(f"| {setting} | {mode} | {a['E1']:.4f} | {a['synthetic_P1']:.4f} | {a['depth']:.4f} | {a['cost_per_bundle']:.4f} | {c} | {a['compromise']:.4f} | {a['unresolved']:.4f} | {a['handoffs']:.4f} |")
    text+=['','## Primary paired differences, coordinated minus independent local','',
           '| Fold | E1 | Synthetic P1 | Depth | Cost/bundle |','|---|---:|---:|---:|---:|']
    for fold in ('CL1','CL2','CL3','CL4','CL5'):
        a=aggregate([r for r in rows if r['setting']=='primary' and r['mode']=='coordinated_messages' and r['job']['fold']==fold])
        b=aggregate([r for r in rows if r['setting']=='primary' and r['mode']=='independent_local' and r['job']['fold']==fold])
        text.append('| '+fold+' | '+' | '.join(f'{a[k]-b[k]:+.4f}' for k in ('E1','synthetic_P1','depth','cost_per_bundle'))+' |')
    text+=['','## Safe collection minus terminate on containment, paired bundles','',
           '| Rule | E1 delta | Depth delta | Synthetic P1 delta | Cost/bundle delta | Pre-containment E1 | Post-containment E1 | Post-containment commands/stream |',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    for mode in MODES:
        safe=[r for r in rows if r['setting']=='primary' and r['mode']==mode]
        a=aggregate(safe)
        b=aggregate([r for r in rows if r['setting']=='terminate_on_containment' and r['mode']==mode])
        text.append('| '+mode+' | '+' | '.join(f'{a[k]-b[k]:+.4f}' for k in ('E1','depth','synthetic_P1','cost_per_bundle'))+
                    ' | '+' | '.join(f"{statistics.mean(r['metrics'][k] for r in safe):.4f}" for k in ('pre_E1','post_E1','post_commands'))+' |')
    text+=['','Synthetic P1 counts explicit decoy containment only. Compromise, containment, and unresolved sum to one. '
           'Trace exhaustion or exposure alone never counts as containment. Costs include message overhead.', '',
           'Containment is an absorbing production-isolation condition. Collection can stop on exposure while protection remains. '
           'Collection consumes the same shared response slots as other sessions, so it can change other streams\' outcomes. '
           'E1 equals pre-containment plus post-containment engagements. Depth is a union over the whole stream, '
           'so overlapping techniques are never added twice.', '',
           'Coordinated and independent rules have the same local sensors and response classes. '
           'The coordinated rule additionally uses permitted delayed messages; independent rules use local information only. '
           'This measures the rule/message mechanism and does not establish MAPPO superiority.', '',
           'A message-disable result retains communication-aware rule priorities. It is an intervention, '
           'not a retuned replacement policy. Independent patrol is an additional local baseline.']
    path.write_text('\n'.join(text)+'\n',encoding='utf-8')


def execute(out,bundles,repeats):
    if bundles<1 or repeats<1 or repeats>100:
        raise ValueError('positive bundle/repeat counts; at most 100 repeats')
    runs,jobs=plan(bundles,repeats)
    identity=dict(manifest=manifest(),bundles=bundles,repeats=repeats,jobs=jobs)
    out.mkdir(parents=True,exist_ok=True)
    identity_path=out/'MANIFEST.json'
    if identity_path.exists() and canonical(json.loads(identity_path.read_text()))!=canonical(identity):
        raise ValueError('existing output identity differs; choose another --output directory')
    if (out/'rows.json.gz').exists():
        verify(out)
        return
    identity_path.write_text(json.dumps(identity,indent=2),encoding='utf-8')
    rows=[]
    for j,job in enumerate(jobs):
        selected=[runs[r] for r in job['runs']]
        for setting,cfg in SETTINGS.items():
            for mode in MODES:
                metrics,events=episode(selected,job['seed'],cfg,mode)
                rows.append(dict(job=job,setting=setting,mode=mode,metrics=metrics,
                                 events_sha256=hashlib.sha256(canonical(events).encode()).hexdigest()))
        if (j+1)%12==0:
            print(f'{j+1}/{len(jobs)} matched bundles completed',flush=True)
    with gzip.open(out/'rows.json.gz','wt',encoding='utf-8') as f:
        json.dump(rows,f,allow_nan=False)
    report(rows,out/'SUMMARY.md')
    print(f'RULE AUDIT COMPLETE: {len(rows)} evaluations; {out}',flush=True)


def verify(out):
    m=json.loads((out/'MANIFEST.json').read_text())
    if canonical(m['manifest'])!=canonical(manifest()):
        raise ValueError('code/data/config identity mismatch')
    runs,jobs=plan(m['bundles'],m['repeats'])
    if jobs!=m['jobs']:
        raise ValueError('job plan mismatch')
    with gzip.open(out/'rows.json.gz','rt',encoding='utf-8') as f:
        rows=json.load(f)
    expected={(canonical(j),s,mode) for j in jobs for s in SETTINGS for mode in MODES}
    actual={(canonical(r['job']),r['setting'],r['mode']) for r in rows}
    if expected!=actual or len(rows)!=len(expected):
        raise ValueError('missing, duplicate or unexpected results')
    for r in rows:
        metrics,events=episode([runs[i] for i in r['job']['runs']],r['job']['seed'],SETTINGS[r['setting']],r['mode'])
        if metrics!=r['metrics'] or hashlib.sha256(canonical(events).encode()).hexdigest()!=r['events_sha256']:
            raise ValueError('full replay mismatch')
    temp=out/'SUMMARY.recomputed.md'
    report(rows,temp)
    if temp.read_text(encoding='utf-8')!=(out/'SUMMARY.md').read_text(encoding='utf-8'):
        raise ValueError('summary mismatch')
    temp.unlink()
    print(f'VERIFY PASS: {len(rows)} full deterministic replays and summary match',flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=('selftest','preflight','run','verify'))
    p.add_argument('--output',type=Path,default=HERE/'results')
    p.add_argument('--bundles',type=int,default=12)
    p.add_argument('--repeats',type=int,default=3)
    a=p.parse_args()
    if a.stage=='selftest':
        suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_mission.py')
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    if a.stage=='preflight':
        runs,jobs=plan(a.bundles,a.repeats)
        print(f'PREFLIGHT PASS: {len(runs)} recorded attackers; {len(jobs)} development bundles; {len(jobs)*len(MODES)*len(SETTINGS)} evaluations')
    if a.stage=='run':execute(a.output,a.bundles,a.repeats)
    if a.stage=='verify':verify(a.output)
    return 0


if __name__=='__main__':
    sys.exit(main())
