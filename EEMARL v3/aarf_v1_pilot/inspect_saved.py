"""Read-only trace accounting. No environment, encoder, torch or experiment imports.

This audits the original v0.1 saved files, not a fresh simulation or a counterfactual
estimate of gains. Can run on a machine without the original encoder weights.
"""
import argparse
import ast
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def json_sha(path):
    obj=json.loads(Path(path).read_text(encoding='utf-8'))
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def inspect(source,out):
    source,out=Path(source),Path(out)
    if source.resolve()==out.resolve() or source.resolve() in out.resolve().parents:
        raise ValueError('Analysis output must be outside the read-only source directory')
    audit=json.loads((source/'AUDIT.json').read_text(encoding='utf-8'))
    proof=json.loads((source/'AUDIT_VERIFY.json').read_text(encoding='utf-8'))
    if not proof['passed'] or proof['code']!=audit['code']:raise RuntimeError('Original replay verification absent/mismatched')
    if (out/'trace_accounting.json').exists():
        pin=json.loads((out/'trace_accounting.json').read_text(encoding='utf-8'))
        if 'source_audit_canonical_sha256' in pin and (pin['source_code']!=audit['code'] or
                pin['source_audit_canonical_sha256']!=json_sha(source/'AUDIT.json') or
                pin['source_verify_canonical_sha256']!=json_sha(source/'AUDIT_VERIFY.json')):
            raise RuntimeError('Original evidence differs from the committed analysis pin; refused to replace it')
    rule_path=HERE.parents[1]/'EEMARL v.1'/'eemarl'/'envs'/'rules.py'
    tree=ast.parse(rule_path.read_text(encoding='utf-8'))
    defs={n.target.id:ast.literal_eval(n.value) for c in tree.body if isinstance(c,ast.ClassDef) and c.name=='Rules'
          for n in c.body if isinstance(n,ast.AnnAssign) and n.target.id in ('cost_low','cost_high')}
    costs=[0.,defs['cost_low'],defs['cost_high'],defs['cost_low'],defs['cost_low'],defs['cost_high']]
    verified={};rows_by_key={};total=0
    for key,digest in audit['hashes'].items():
        p=source/'audit_rows'/Path(key+'.json.gz')
        if sha(p)!=digest:raise RuntimeError('Original trace hash mismatch: '+key)
        rr=json.loads(gzip.decompress(p.read_bytes()))
        for row in rr:
            raw=json.dumps(row['trace_steps'],sort_keys=True,separators=(',',':')).encode()
            if hashlib.sha256(raw).hexdigest()!=row['trace_sha256']:raise RuntimeError('Tick trace digest differs: '+key)
            if len(row['trace_steps'])!=row['ticks']:raise RuntimeError('Missing tick: '+key)
            if sum(len(t['streams']) for t in row['trace_steps'])!=row['commands']:raise RuntimeError('Missing command: '+key)
            if sum(e['engaged'] for t in row['trace_steps'] for e in t['streams'])!=2*row['E1']:
                raise RuntimeError('Engagement count mismatch: '+key)
            if abs(sum(t['cost'] for t in row['trace_steps'])-row['cost'])>1e-8:raise RuntimeError('Cost ledger mismatch: '+key)
            for t in row['trace_steps']:
                if abs(sum(costs[d] for d in t['executed'])-t['cost'])>1e-8:
                    raise RuntimeError('Declared service costs do not reconstruct original trace: '+key)
        verified[key]=digest;rows_by_key[key]=rr;total+=len(rr)
    if total!=proof['episodes']:raise RuntimeError('Original total episode count differs')
    folds={}
    for fold in ('S2','S3'):
        c=Counter();examples={};per_seed={}
        for key,rr in sorted(rows_by_key.items()):
            if not key.startswith(fold+'/') or not key.endswith('/protocol'):continue
            sc=Counter()
            for index,r in enumerate(rr):
                sc['episodes']+=1;sc['ticks']+=r['ticks'];sc['cost']+=r['cost'];sc['denials']+=r['denials']
                prev=[dict(stage=0,owner=-1,done=False,burned=False,trap_left=0) for _ in r['streams']]
                pending=[];seen=set()
                for t in r['trace_steps']:
                    present={e['agent'] for e in t['streams'] if e['agent'] is not None}
                    for i,d in enumerate(t['executed']):
                        incoming=[p for p in pending if p['dest']==i and p['until']>=t['tick']]
                        owns=any(s['owner']==i and not s['done'] and
                            (s['stage']==2 or (s['stage']==1 and s['trap_left']>0)) for s in prev)
                        if i not in seen and not incoming and not owns:
                            sc['locally_idle_cost']+=costs[d];sc['locally_idle_paid_actions']+=int(d!=0)
                        if i not in present and not incoming and not owns:
                            sc['no_current_command_or_request_cost']+=costs[d]
                        here=[e for e in t['streams'] if e['agent']==i]
                        if here and all(prev[r['runs'].index(e['run'])]['burned'] for e in here):
                            sc['burned_only_current_service_cost']+=costs[d]
                        if d in (2,5):
                            sc['high_deployments']+=1
                            if not t['ready'][i]:
                                sc['cold_high_deployments']+=1;sc['cold_high_cost']+=costs[d]
                    for i,s in enumerate(t['state_after']):
                        if prev[i]['burned']:sc['post_exposure_commands']+=sum(
                            e['run']==r['streams'][i]['run'] for e in t['streams'])
                        if s['stage']==1:
                            sc['trap_state_ticks']+=1
                            offer=any(p['role']==2 and p['run']==r['streams'][i]['run'] for p in t['pending_after'])
                            if not offer:
                                sc['trap_state_ticks_without_offer']+=1
                                examples.setdefault('missing_offer',dict(key=key,episode=index,tick=t['tick'],runs=r['runs']))
                            if s['trap_left']>0 and not s['done']:
                                sc['live_trap_ticks']+=1
                                sc['live_trap_ticks_without_offer']+=int(not offer)
                        if prev[i]['stage']==2 and s['stage']==0 and not s['burned'] and not prev[i]['done']:
                            sc['unburned_collection_release']+=1
                        for e in t['streams']:
                            if e['run']==r['streams'][i]['run'] and e['stage']==1 and not e['transferred']:
                                a=t['executed'][e['agent']]
                                if a in (3,4):
                                    sc['trap_lure_commands']+=1;sc['trap_lure_commands_not_engaged']+=int(not e['engaged'])
                    prev=t['state_after'];pending=t['pending_after'];seen=present
            per_seed[key.split('/')[1]]=dict(sc);c.update(sc)
        folds[fold]={'counts':dict(c),'per_seed':per_seed,'examples':examples}
    result={'source_code':audit['code'],'source_audit_sha256':sha(source/'AUDIT.json'),
        'source_audit_canonical_sha256':json_sha(source/'AUDIT.json'),
        'source_verify_canonical_sha256':json_sha(source/'AUDIT_VERIFY.json'),
        'source_verify_sha256':sha(source/'AUDIT_VERIFY.json'),'verified_files':verified,'verified_episodes':total,
        'source_replay_passed':True,'new_simulation_performed':False,'costs':costs,'folds':folds,
        'caveat':'Counters describe original trajectories. They do not establish counterfactual performance gains; '
                 'new rules/environment need fresh PC2 audit and exact replay. Repeats reuse attacks.'}
    out.mkdir(parents=True,exist_ok=True)
    (out/'trace_accounting.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    lines=['# Original v0.1 saved trace accounting','',result['caveat'],'',
        f"Original saved artifact integrity: {len(verified)} files, {total} episodes; all hashes/tick ledgers checked. "
        'Original PC2 full replay proof was present; this analysis does not rerun the simulator.','',
        '| Fold | Protocol episodes | Actual cost | Locally idle cost | Cold high deployments | Cold high cost | Trap-state ticks without offer / all | Live trap ticks without offer / all |',
        '|---|---:|---:|---:|---:|---:|---|---|']
    for f,data in folds.items():
        c=data['counts']
        lines.append(f"| {f} | {c['episodes']} | {c['cost']:.1f} | {c['locally_idle_cost']:.1f} | "
            f"{c['cold_high_deployments']} | {c['cold_high_cost']:.1f} | "
            f"{c['trap_state_ticks_without_offer']} / {c['trap_state_ticks']} | "
            f"{c['live_trap_ticks_without_offer']} / {c['live_trap_ticks']} |")
    lines+=['','Locally idle means no sighting in the preceding tick, no own live trap/collection and no unexpired incoming request. '
        'It uses past endpoint-visible information, not the next command. Cold preparation is not necessarily useless: '
        'some preparation is required for a later handoff. Cost categories can overlap and must not be added.',
        '', '## First missing-offer examples','']
    for f,data in folds.items():lines.append(f"- {f}: `{json.dumps(data['examples'].get('missing_offer'),sort_keys=True)}`")
    lines+=['','Implementation findings and versioned changes are described in S3_FIX_REVIEW.md. Gate thresholds, '
        'payoffs, cost schedule, K, trap duration and evaluation draws are not relaxed.']
    (out/'TRACE_ACCOUNTING.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('\n'.join(lines))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=HERE/'results')
    p.add_argument('--out',type=Path,default=HERE/'analysis_v0_2')
    a=p.parse_args();inspect(a.source,a.out)
