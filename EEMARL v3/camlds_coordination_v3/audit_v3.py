"""Version-3 no-training coordination audit (frozen specification AUDIT_SPEC.json + AUDIT_SPEC.lock.json).

    python audit_v3.py --out results/dev/audit [--workers N]            run the audit, write the gate
    python audit_v3.py --out results/dev/audit --verify [--workers N]   full replay; every hash/aggregate must match

All 7 scenarios x seeds 10-12 x the report bundles, the same draws for every policy and world. Evaluation-side
instrumentation only (instrument.py); rules see only their own local information (rules_v3.py).
"""
import argparse, gzip, hashlib, json, sys, time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import world_v3 as W                                   # noqa: E402
import rules_v3                                        # noqa: E402
import services as SV                                  # noqa: E402
import instrument                                      # noqa: E402
import audit_v2                                        # noqa: E402  (dominance helpers, read-only import)

SPEC_PATH, LOCK_PATH = HERE / 'AUDIT_SPEC.json', HERE / 'AUDIT_SPEC.lock.json'
SPEC = json.loads(SPEC_PATH.read_text(encoding='utf-8'))
KEYS = ('E1', 'P1', 'depth')


def lf_sha(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def spec_sha():
    return lf_sha(SPEC_PATH)


def code_identity():
    files = sorted(HERE.glob('*.py')) + [SPEC_PATH, HERE / 'Run-PC1.ps1']
    files += [HERE.parent / 'camlds_coordination_v2' / f for f in ('world_v2.py', 'rules_v2.py', 'audit_v2.py')]
    files += [HERE.parent / 'role_network_ack' / 'ack_world.py', HERE.parent / 'role_network_ack' / 'run_ack.py',
              HERE.parent / 'camlds_diagnostic' / 'world.py', HERE.parent / 'camlds_diagnostic' / 'common.py']
    blob = ''.join(f'{p.relative_to(HERE.parent).as_posix()}:{lf_sha(p)}\n' for p in files if p.exists())
    return hashlib.sha256(blob.encode()).hexdigest()


def check_lock():
    if not LOCK_PATH.exists():
        raise RuntimeError('AUDIT_SPEC.json is not frozen (run: python run_v3.py freeze)')
    lock = json.loads(LOCK_PATH.read_text(encoding='utf-8'))
    if lock['spec_sha256'] != spec_sha():
        raise RuntimeError('AUDIT_SPEC.json changed after freezing; record an amendment and re-freeze before any run')
    if lock['services_identity'] != SV.identity():
        raise RuntimeError('service taxonomy/catalogue changed after freezing')
    return lock


def direct(world):
    return bool(SPEC['worlds'][world]['v3'].get('direct_redirect'))


def conditions(world):
    spec = SPEC['worlds'][world]; role = spec['role']
    rules = SPEC['coordinated_rules'] + ([] if direct(world) else SPEC['chain_only_rules'])
    out = [] if role == 'bound' else [(p, True, True) for p in SPEC['local_controls']]
    for p in rules:
        out += [(p, True, True), (p, False, True)]
    if role == 'primary':
        out += [(p, True, False) for p in rules]
    return out


def cond_key(name, handoffs, messages):
    return f'{name}|h={int(handoffs)}|m={int(messages)}'


def summarize(rows, funnel, focal):
    import common
    f = common.aggregate(rows, focal); b = common.aggregate(rows)
    pick = ('E1', 'P1', 'depth', 'exposure', 'cost', 'cost_per_engaged', 'joint_protection', 'eligible', 'streams')
    m = {k: f[k] for k in pick}
    m.update({'bundle_' + k: b[k] for k in pick})
    m.update({'return': float(np.mean([r['return'] for r in rows])), 'episodes': len(rows),
              'handoffs': float(np.mean([r['handoffs'] for r in rows])),
              'productive_collection': float(np.mean([r['productive_collection'] for r in rows])),
              'collection_commands': float(np.mean([r['collection_commands'] for r in rows])),
              'denials': float(np.mean([r['denials'] for r in rows])),
              'dwell': funnel['dwell_ticks_admitted'] / funnel['streams_admitted'] if funnel['streams_admitted'] else None,
              'components': {k: float(np.mean([r['components'].get(k, 0) for r in rows]))
                             for k in ('engaged', 'new', 'exposure', 'chain', 'goal_loss', 'cost')}})
    return m


def job(args):
    world, s, seed = args
    import common
    common.C.setup()
    seqs = [r['commands'] for r in common.runs(s, 'train')]
    focal = set(common.fold(s)['test_runs'])
    bundles = common.bundles(s, seed)
    out = {}
    for name, handoffs, messages in conditions(world):
        e = W.make(SPEC['worlds'][world], common.RuleBank(), handoffs=handoffs, messages=messages)
        policy = rules_v3.build(name, e.scorer, seqs, direct=direct(world))
        rows, F, hashes = [], Counter(), []
        for b in bundles:
            row, f = instrument.episode(e, b, policy)
            F.update(f); hashes.append(row['trace_sha256'])
            row.pop('trace_steps'); rows.append(row)
        out[cond_key(name, handoffs, messages)] = dict(metrics=summarize(rows, F, focal), funnel=dict(F), hashes=hashes)
    return world, s, seed, out


def macro(per_s, metric):
    vals = [np.mean([x[metric] for x in lst if x[metric] is not None]) for lst in per_s.values()
            if any(x[metric] is not None for x in lst)]
    return float(np.mean(vals)) if vals else None


AGG = ('E1', 'P1', 'depth', 'exposure', 'cost', 'cost_per_engaged', 'bundle_E1', 'bundle_P1', 'bundle_depth',
       'bundle_exposure', 'bundle_joint_protection', 'bundle_cost_per_engaged', 'return', 'handoffs',
       'productive_collection', 'collection_commands', 'denials', 'dwell')


def run_all(workers, worlds=None):
    worlds = worlds or list(SPEC['worlds'])
    jobs = [(w, s, seed) for w in worlds for s in SPEC['population']['scenarios'] for seed in SPEC['population']['seeds']]
    jobs.sort(key=lambda j: (j[1] != '1', j))
    raw = defaultdict(lambda: defaultdict(dict))
    with ProcessPoolExecutor(workers) as pool:
        for w, s, seed, out in pool.map(job, jobs):
            for cond, v in out.items():
                raw[w][cond][f'{s}|{seed}'] = v
    return raw


def aggregate(raw):
    table, per_scenario, funnels, hashes, digests = {}, {}, {}, {}, {}
    for w in raw:
        for cond, cells in raw[w].items():
            per_s = defaultdict(list)
            for ss, v in cells.items():
                per_s[ss.split('|')[0]].append(v['metrics'])
            row = {m: macro(per_s, m) for m in AGG}
            comps = defaultdict(list)
            for lst in per_s.values():
                for k in lst[0]['components']:
                    comps[k].append(np.mean([x['components'][k] for x in lst]))
            row['components'] = {k: float(np.mean(v)) for k, v in comps.items()}
            key = f'{w}|{cond}'
            table[key] = row
            per_scenario[key] = {s: {m: (float(np.mean([x[m] for x in lst if x[m] is not None]))
                                        if any(x[m] is not None for x in lst) else None)
                                     for m in ('E1', 'P1', 'depth', 'cost', 'return', 'handoffs', 'bundle_joint_protection')}
                                 for s, lst in sorted(per_s.items())}
            F = Counter()
            for v in cells.values():
                F.update(v['funnel'])
            funnels[key] = dict(F, bundles=sum(v['metrics']['episodes'] for v in cells.values()))
            hashes[key] = {ss: cells[ss]['hashes'] for ss in sorted(cells)}
            h = hashlib.sha256()
            for ss in sorted(cells):
                h.update(''.join(cells[ss]['hashes']).encode())
            digests[key] = h.hexdigest()
    glob = hashlib.sha256(''.join(f'{k}:{v}' for k, v in sorted(digests.items())).encode()).hexdigest()
    return table, per_scenario, funnels, hashes, digests, glob


def gate(table):
    G = SPEC['gate']; verdicts = []
    locals_of = {}
    for w, spec in SPEC['worlds'].items():
        lw = spec.get('base', w) if spec['role'] == 'bound' else w
        locals_of[w] = {n: table[f'{lw}|{cond_key(n, True, True)}'] for n in SPEC['local_controls']
                        if f'{lw}|{cond_key(n, True, True)}' in table}
    for w, spec in SPEC['worlds'].items():
        locals_ = locals_of[w]
        if not locals_:
            continue
        best_local_return = max(v['return'] for v in locals_.values())
        rules = SPEC['coordinated_rules'] + ([] if direct(w) else SPEC['chain_only_rules'])
        for name in rules:
            x = table.get(f'{w}|{cond_key(name, True, True)}'); off = table.get(f'{w}|{cond_key(name, False, True)}')
            if x is None:
                continue
            g1 = x['handoffs'] >= G['G1_mechanism_used']['handoffs_per_bundle_min']
            dom = audit_v2.dominated(x, locals_); off_dom = audit_v2.dominated(off, locals_) if off else None
            g3 = dom is None; g2 = g3 and off_dom is not None
            g2d = off is not None and all(x[k] > off[k] for k in ('return', 'E1', 'P1'))
            g3d = audit_v2.dominated_equal_cost(x, locals_) is None
            g4 = x['return'] > best_local_return
            verdicts.append(dict(world=w, role=spec['role'], rule=name, deployable=spec['deployable'],
                                 G1=g1, G2=g2, G3=g3, G4=g4, passes=g1 and g2 and g3 and g4,
                                 G2_declared=g2d, G3_declared=g3d, passes_declared=g1 and g2d and g3d and g4,
                                 useful_tradeoff=g1 and g2 and g3, dominated_by=dom, off_dominated_by=off_dom,
                                 handoffs=x['handoffs'], E1=x['E1'], P1=x['P1'], depth=x['depth'], cost=x['cost'],
                                 ret=x['return'], off_E1=off and off['E1'], off_P1=off and off['P1'],
                                 off_return=off and off['return'], best_local_return=best_local_return))
    passing = [v for v in verdicts if v['role'] == 'primary' and v['deployable'] and (v['passes'] or v['passes_declared'])]
    best = max(passing, key=lambda v: (v['ret'], v['world'] == 'C2_direct')) if passing else None
    return dict(passed=bool(passing), passing=[(v['world'], v['rule']) for v in passing],
                pilot_world=best['world'] if best else None,
                useful_tradeoff=[(v['world'], v['rule']) for v in verdicts if v['useful_tradeoff'] and v['role'] == 'primary'],
                sensitivity_passing=[(v['world'], v['rule']) for v in verdicts if v['role'] == 'sensitivity' and (v['passes'] or v['passes_declared'])],
                bound_passing=[(v['world'], v['rule']) for v in verdicts if v['role'] == 'bound' and (v['passes'] or v['passes_declared'])]), verdicts


def blocker(table, verdicts):
    """Exact blocker: per primary world, the best value of each endpoint among local controls vs coordinated rules."""
    out = {}
    for w in (k for k, v in SPEC['worlds'].items() if v['role'] == 'primary'):
        loc = {n: table[f'{w}|{cond_key(n, True, True)}'] for n in SPEC['local_controls']}
        rules = SPEC['coordinated_rules'] + ([] if direct(w) else SPEC['chain_only_rules'])
        co = {n: table[f'{w}|{cond_key(n, True, True)}'] for n in rules}
        best = {}
        for m, sense in (('E1', 1), ('P1', 1), ('depth', 1), ('return', 1), ('cost', -1)):
            lb = max(loc.items(), key=lambda kv: sense * kv[1][m]); cb = max(co.items(), key=lambda kv: sense * kv[1][m])
            best[m] = dict(local=lb[0], local_value=lb[1][m], coordinated=cb[0], coordinated_value=cb[1][m])
        fails = Counter()
        for v in verdicts:
            if v['world'] == w:
                for g in ('G1', 'G2', 'G3', 'G4'):
                    fails[g] += not v[g]
        out[w] = dict(best=best, rules=len(co), failing=dict(fails))
    return out


def write(out_dir, payload, name):
    (out_dir / name).write_text(json.dumps(payload, indent=1, sort_keys=False), encoding='utf-8', newline='\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True); ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--verify', action='store_true')
    args = ap.parse_args()
    lock = check_lock()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    raw = run_all(args.workers)
    table, per_scenario, funnels, hashes, digests, glob = aggregate(raw)
    result_gate, verdicts = gate(table)
    runtime = time.time() - t0
    if args.verify:
        saved = json.loads((out / 'audit.json').read_text(encoding='utf-8'))
        with gzip.open(out / 'hashes.json.gz', 'rt', encoding='utf-8') as f:
            saved_hashes = json.load(f)
        checks = dict(code_identity=saved['code_identity'] == code_identity(), spec=saved['spec_sha256'] == spec_sha(),
                      episode_hashes=saved_hashes == hashes, global_digest=json.loads((out / 'digest.json').read_text())['global_digest'] == glob,
                      table=json.loads(json.dumps(table)) == saved['table'], funnels=json.loads(json.dumps(funnels)) == saved['funnels'],
                      gate=json.loads(json.dumps(result_gate)) == json.loads((out / 'GATE.json').read_text())['gate'])
        episodes = sum(len(v) for c in hashes.values() for v in c.values())
        write(out, dict(passed=all(checks.values()), checks=checks, episodes=episodes, runtime_s=round(runtime, 1),
                        global_digest=glob, code_identity=code_identity()), 'AUDIT_VERIFY.json')
        print(('VERIFIED' if all(checks.values()) else 'VERIFY FAILED'), checks, f'{episodes} episodes {runtime:.0f}s')
        sys.exit(0 if all(checks.values()) else 1)
    episodes = sum(len(v) for c in hashes.values() for v in c.values())
    write(out, dict(spec_sha256=spec_sha(), lock=lock, services_identity=SV.identity(), code_identity=code_identity(),
                    episodes=episodes, runtime_s=round(runtime, 1), table=table, per_scenario=per_scenario,
                    funnels=funnels, verdicts=verdicts, gate=result_gate), 'audit.json')
    with gzip.open(out / 'hashes.json.gz', 'wt', encoding='utf-8') as f:
        json.dump(hashes, f)
    write(out, dict(digests=digests, global_digest=glob), 'digest.json')
    write(out, dict(gate=result_gate, episodes=episodes, spec_sha256=spec_sha()), 'GATE.json')
    if result_gate['passed']:
        if (out / 'STOP.json').exists():
            (out / 'STOP.json').unlink()
    else:
        write(out, dict(stop=True, reason='No deployable coordinated rule in a primary world passes G1-G4 against the '
                        'local frontier that includes the same bounded collector.', blocker=blocker(table, verdicts),
                        next='no training; the three-arm pilot and the 12-combination run are not started'), 'STOP.json')
    print(f"gate passed: {result_gate['passed']}  episodes: {episodes}  runtime: {runtime:.0f}s  digest {glob[:16]}")


if __name__ == '__main__':
    main()
