"""Stage 3: no-training coordination audit on all 7 scenarios (seeds 10-12), same draws for every policy.

For every declared world (config.json) it runs the local controls, the corrected coordinated rules (handoffs on and
off, and with messages off) and the parent protocol, then reports endpoints, team return, the handoff funnel with
denominators and first-failure causes, request-ticks without ACK by reason, a cost frontier and the declared gate.
If the gate fails it writes results/stage3/STOP.json and the pipeline stops (no pilot, no 12-combination run).
Usage: python audit_v2.py [--workers N] [--out results/stage3]
"""
import argparse, copy, hashlib, itertools, json, sys, time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import world_v2 as W                                   # noqa: E402  (also puts the parent folders on sys.path)
import rules_v2                                        # noqa: E402

CFG = json.load(open(HERE / 'config.json'))
METRICS = ('E1', 'P1', 'depth', 'cost', 'cost_per_engaged', 'return', 'exposure')


def conditions(world):
    spec = CFG['worlds'][world]
    out = []
    bounds = not spec['deployable'] and world.startswith('U')
    if not bounds:
        out += [(p, True, True) for p in CFG['local_controls']]
    for p in CFG['coordinated_rules']:
        out += [(p, True, True), (p, False, True)]
    if spec['deployable']:
        out += [(p, True, False) for p in CFG['communication_controls']['rules']]
    if world in CFG['parent_protocol_worlds']:
        out += [('protocol', True, True), ('protocol', False, True)]
    return out


def make_world(world, handoffs, messages):
    import common
    spec = CFG['worlds'][world]
    rules = replace(W.WorldRules.default(), **spec['rules'])
    return W.Network(common.RuleBank(), rules=rules, handoffs=handoffs, messages=messages, v2=W.V2Rules(**spec['v2']))


def stale(s, lease, served, direct):
    if s.burned or s.done:
        return True
    if lease['role'] == 1 or (direct and s.stage == 0):
        return s.stage != 0 or served.get(s.spec.run_id, lease['source']) != lease['source']
    return s.stage != 1 or s.owner != lease['source'] or s.trap_left <= 0


def why_no_ack(e, key, r, proposed, executed, ready):
    if not e.messages or not e.handoffs:
        return 'handshake_disabled'
    dst, need = r['dest'], W.NEED[r['role']]
    occupied = {s.owner for s in e.active() if s.stage and (s.stage == 2 or s.trap_left > 0)}
    if dst in occupied:
        return 'receiver_busy'
    if any(k != key and p['dest'] == dst for k, p in e.leases.items()):
        return 'receiver_reserved'
    if executed[dst] != need:
        if proposed[dst] == need:
            return 'receiver_denied_by_K'
        return 'receiver_other_high' if executed[dst] in (2, 5) else 'receiver_not_preparing'
    if not ready[dst]:
        return 'receiver_not_ready_yet'
    resident = {s.owner for s in e.active() if s.stage == 2}
    if len({p['dest'] for p in e.leases.values()} | resident | {dst}) > W.CFG['k']:
        return 'K_full'
    return 'other'


def dead_end_cause(e, f, net, lease_before, executed, ready, tick):
    if net is not None and net['blocked']:
        return 'route_blocked'
    if net is not None and net['wait'] >= W.CFG['request_ttl']:
        return 'route_wait'
    if not e.handoffs:
        return 'handoffs_off'
    valid = bool(lease_before and lease_before['source'] == f['source'] and lease_before['role'] == f['role']
                 and lease_before['until'] >= tick)
    if e.rules.acknowledgement and not valid:
        return 'lease_invalid'
    if executed[f['dest']] != W.NEED[f['role']]:
        return 'receiver_not_serving'
    if not ready[f['dest']]:
        return 'receiver_not_ready'
    return 'receiver_busy'


def episode(e, bundle, policy):
    e.reset(bundle)
    F = Counter(); journey = {s.spec.run_id: dict(follow=False, admitted=False, burned_stage=None, lost=False,
                                                  eligible=bool(s.spec.p1)) for s in e.ss}
    while not e.done:
        follows = {s.spec.run_id: dict(s.follow) for s in e.ss if s.follow is not None}
        leases_before = {k: dict(v) for k, v in e.leases.items() if v['until'] >= e.tick}
        e.step(policy(e))
        t = e.trace[-1]; ex, rd, pr = t['executed'], t['ready'], t['proposed']
        F['high_agent_ticks'] += sum(x in (2, 5) for x in ex)
        F['rewritten_agent_ticks'] += sum(p != x for p, x in zip(pr, ex))
        F['acks'] += len(t.get('acknowledgements', []))
        served = {ev['run']: ev['agent'] for ev in t['streams']}
        nets = {n['run']: n for n in t.get('network', [])}
        for ev in t['streams']:
            rn = ev['rn']; st = ev['stage']; key = ev['run']; j = journey[key]
            exp = bool(ev['exposed'] or rn['failed_exposed'] or rn['dead_end_exposed'])
            F[f'commands_stage{st}'] += 1
            if st == 0 and ev['engaged'] and rn['response'] in (3, 4):
                F['lure_engaged_production'] += 1
                if not rn['bait_taken']:
                    F['lure_engaged_no_follow'] += 1
            if rn['bait_taken']:
                F[f'follow_started_from_stage{st}'] += 1; j['follow'] = True
            if key in follows and not ev['transferred'] and not rn['dead_end']:
                F['in_flight_commands'] += 1; F['in_flight_engaged'] += ev['engaged']
                F['in_flight_exposed'] += exp; F['in_flight_goal_lost'] += ev['lost']
            if ev['transferred']:
                F[f"admitted_role{follows[key]['role'] if key in follows else '?'}"] += 1; j['admitted'] = True
            if rn['dead_end']:
                f = follows.get(key)
                cause = dead_end_cause(e, f, nets.get(key), leases_before.get(key), ex, rd, t['tick']) if f else 'unknown'
                F['dead_end:' + cause] += 1; F['dead_end_exposed'] += rn['dead_end_exposed']
            if st in (1, 2):
                name = ('', 'trap', 'collection')[st]
                F[f'{name}_commands'] += 1; F[f'{name}_engaged'] += ev['engaged']
                F[f'{name}_exposed_engaged'] += ev['exposed']; F[f'{name}_exposed_failed'] += rn['failed_exposed']
            if exp:
                F[f'exposure_stage{st}'] += 1
                if j['burned_stage'] is None:
                    j['burned_stage'] = ('production', 'trap', 'collection')[st] if not rn['dead_end_exposed'] else 'dead_end'
            if ev['lost']:
                F['goal_lost'] += 1; j['lost'] = True
        for key, r in sorted(e.requests.items()):
            if r['until'] < t['tick']:
                continue
            F['request_ticks'] += 1
            if key in e.leases:
                F['request_ticks_with_lease'] += 1
            else:
                F['request_ticks_no_ack:' + why_no_ack(e, key, r, pr, ex, rd)] += 1
        for key, lease in e.leases.items():
            s = next(x for x in e.ss if x.spec.run_id == key)
            if s.follow is None and stale(s, lease, served, e.v2.direct_redirect):
                F['stale_lease_ticks_after_step'] += 1
    F['stale_leases_released'] += e.stale_released
    for key, j in journey.items():
        if not j['follow']:
            continue
        F['streams_with_follow'] += 1
        F['streams_admitted'] += j['admitted']
        end = ('burned_' + j['burned_stage']) if j['burned_stage'] else ('goal_lost' if j['lost'] else 'survived')
        F[('admitted:' if j['admitted'] else 'not_admitted:') + end] += 1
    row = e.summary()
    row['return'] = sum(x['reward'] for x in row['trace_steps'])
    return row, F


def job(args):
    world, s, seed = args
    import common
    common.C.setup()
    seqs = [r['commands'] for r in common.runs(s, 'train')]
    focal = set(common.fold(s)['test_runs'])
    bundles = common.bundles(s, seed)
    out = {}
    for name, handoffs, messages in conditions(world):
        e = make_world(world, handoffs, messages)
        policy = rules_v2.build(name, e.scorer, seqs, direct=CFG['worlds'][world]['v2'].get('direct_redirect', False))
        rows, F, hashes = [], Counter(), []
        for b in bundles:
            row, f = episode(e, b, policy)
            F.update(f); hashes.append(row['trace_sha256'])
            row.pop('trace_steps'); rows.append(row)
        a = common.aggregate(rows, focal)
        m = dict(E1=a['E1'], P1=a['P1'], depth=a['depth'], cost=a['cost'], cost_per_engaged=a['cost_per_engaged'],
                 exposure=a['exposure'], eligible=a['eligible'], streams=a['streams'], episodes=len(rows),
                 **{'return': float(np.mean([r['return'] for r in rows]))},
                 handoffs=float(np.mean([r['handoffs'] for r in rows])),
                 collection_commands=float(np.mean([r['collection_commands'] for r in rows])),
                 denials=float(np.mean([r['denials'] for r in rows])))
        out[f'{name}|h={int(handoffs)}|m={int(messages)}'] = dict(metrics=m, funnel=dict(F), hashes=hashes)
    return world, s, seed, out


def macro(per_s, metric):
    vals = [np.mean([x[metric] for x in lst if x[metric] is not None]) for lst in per_s.values()
            if any(x[metric] is not None for x in lst)]
    return float(np.mean(vals)) if vals else None


KEYS = ('E1', 'P1', 'depth')


def dominated_equal_cost(x, locals_):
    """AS DECLARED: a local point with cost <= x, or a two-rule mixture at exactly x's cost, is >= on E1, P1, depth."""
    for n, l in locals_.items():
        if l['cost'] <= x['cost'] + 1e-12 and all(l[k] >= x[k] - 1e-12 for k in KEYS):
            return n
    for (n1, a), (n2, b) in itertools.combinations(locals_.items(), 2):
        lo, hi = (a, b) if a['cost'] <= b['cost'] else (b, a)
        if not lo['cost'] <= x['cost'] <= hi['cost'] or hi['cost'] == lo['cost']:
            continue
        lam = (hi['cost'] - x['cost']) / (hi['cost'] - lo['cost'])
        if all(lam * lo[k] + (1 - lam) * hi[k] >= x[k] - 1e-12 for k in KEYS):
            return f'mixture({n1},{n2})'
    return None


def dominated(x, locals_):
    """REVISION 1 (stricter): some mixture lam*a + (1-lam)*b of two local controls (lam in [0,1], a point when
    a == b) has E1, P1, depth >= x at cost <= x. Each constraint is linear in lam, so intersect intervals."""
    items = list(locals_.items())
    for (n1, a), (n2, b) in itertools.combinations_with_replacement(items, 2):
        lo, hi = 0., 1.
        for k, sense in (('E1', 1), ('P1', 1), ('depth', 1), ('cost', -1)):
            # sense*(lam*a_k + (1-lam)*b_k) >= sense*x_k  <=>  lam*sense*(a_k-b_k) >= sense*(x_k-b_k)
            c = sense * (a[k] - b[k]); r = sense * (x[k] - b[k]) - 1e-12
            if abs(c) < 1e-15:
                if r > 0:
                    lo, hi = 1., 0.
                continue
            if c > 0:
                lo = max(lo, r / c)
            else:
                hi = min(hi, r / c)
        if lo <= hi:
            if n1 == n2:
                return n1
            lam = (lo + hi) / 2
            return f'mixture({n1}:{lam:.2f},{n2}:{1 - lam:.2f})'
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=8); ap.add_argument('--out', default=str(HERE / 'results' / 'stage3'))
    ap.add_argument('--worlds', default='all')
    args = ap.parse_args()
    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    import common
    worlds = list(CFG['worlds']) if args.worlds == 'all' else args.worlds.split(',')
    jobs = [(w, s, seed) for w in worlds for s in CFG['population']['scenarios'] for seed in CFG['population']['seeds']]
    jobs.sort(key=lambda j: (j[1] != '1', j))          # S1 (largest) first for load balance
    t0 = time.time()
    raw = defaultdict(lambda: defaultdict(dict))
    with ProcessPoolExecutor(args.workers) as pool:
        for w, s, seed, out in pool.map(job, jobs):
            for cond, v in out.items():
                raw[w][cond][(s, seed)] = v
    runtime = time.time() - t0
    # ---- aggregate ------------------------------------------------------------------------------------------
    table, funnels, per_scenario, digests = {}, {}, {}, {}
    for w in worlds:
        for cond, cells in raw[w].items():
            per_s = defaultdict(list)
            for (s, seed), v in cells.items():
                per_s[s].append(v['metrics'])
            row = {m: macro(per_s, m) for m in METRICS + ('handoffs', 'collection_commands', 'denials')}
            table[(w, cond)] = row
            per_scenario[(w, cond)] = {s: {m: (float(np.mean([x[m] for x in lst if x[m] is not None]))
                                              if any(x[m] is not None for x in lst) else None) for m in METRICS + ('handoffs',)}
                                       for s, lst in sorted(per_s.items())}
            F = Counter()
            for v in cells.values():
                F.update(v['funnel'])
            funnels[(w, cond)] = dict(F, bundles=sum(v['metrics']['episodes'] for v in cells.values()))
            h = hashlib.sha256()
            for key in sorted(cells):
                h.update(''.join(cells[key]['hashes']).encode())
            digests[f'{w}|{cond}'] = h.hexdigest()
    # ---- gate -----------------------------------------------------------------------------------------------
    G = CFG['gate']; verdicts = []
    pair = {'U0_parent_oracle_collector': 'W0_parent', 'U3_direct_oracle_collector': 'W3_direct_redirect'}
    for w in worlds:
        local_world = pair.get(w, w)
        locals_ = {c.split('|')[0]: table[(local_world, c)] for (ww, c) in table if ww == local_world
                   and c.split('|')[0] in CFG['local_controls'] and c.endswith('|h=1|m=1')}
        if not locals_:
            continue
        best_local_return = max(v['return'] for v in locals_.values())
        for c in [c for (ww, c) in table if ww == w and c.endswith('|h=1|m=1') and c.split('|')[0] not in CFG['local_controls']]:
            x = table[(w, c)]; off = table.get((w, c.replace('|h=1|', '|h=0|')))
            g1 = x['handoffs'] >= G['G1_mechanism_used']['handoffs_per_bundle_min']
            g2_declared = off is not None and all(x[k] > off[k] for k in ('return', 'E1', 'P1'))
            g3_declared = dominated_equal_cost(x, locals_) is None
            dom = dominated(x, locals_); off_dom = dominated(off, locals_) if off is not None else None
            g3 = dom is None
            g2 = g3 and off_dom is not None          # revision 1: handoffs are what lifts the rule above the local frontier
            g4 = x['return'] > best_local_return
            verdicts.append(dict(world=w, rule=c.split('|')[0], deployable=CFG['worlds'][w]['deployable'],
                                 G1=g1, G2=g2, G3=g3, G4=g4, passes=g1 and g2 and g3 and g4, dominated_by=dom,
                                 G2_declared=g2_declared, G3_declared=g3_declared,
                                 passes_declared=g1 and g2_declared and g3_declared and g4, off_dominated_by=off_dom,
                                 handoffs=x['handoffs'], E1=x['E1'], P1=x['P1'], depth=x['depth'], cost=x['cost'],
                                 ret=x['return'], off_E1=off and off['E1'], off_P1=off and off['P1'], off_return=off and off['return'],
                                 best_local_return=best_local_return))
    deployable_pass = [v for v in verdicts if v['deployable'] and (v['passes'] or v['passes_declared'])]
    bound_pass = [v for v in verdicts if not v['deployable'] and (v['passes'] or v['passes_declared'])]
    gate = dict(passed=bool(deployable_pass), deployable_passing=deployable_pass, bound_passing=bound_pass,
                runtime_s=round(runtime, 1), episodes=sum(f['bundles'] for f in funnels.values()))
    # line endings normalised so that a CRLF checkout (git core.autocrlf) gives the same identity
    result = dict(config_sha256=hashlib.sha256((HERE / 'config.json').read_bytes().replace(b'\r\n', b'\n')).hexdigest(),
                  table={f'{w}|{c}': v for (w, c), v in table.items()},
                  per_scenario={f'{w}|{c}': v for (w, c), v in per_scenario.items()},
                  funnels={f'{w}|{c}': v for (w, c), v in funnels.items()}, verdicts=verdicts, gate=gate)
    json.dump(result, open(out_dir / 'audit.json', 'w'), indent=1)
    json.dump(dict(digests=digests, global_digest=hashlib.sha256(''.join(f'{k}:{v}' for k, v in sorted(digests.items())).encode()).hexdigest()),
              open(out_dir / 'digest.json', 'w'), indent=1)
    json.dump(dict(passed=gate['passed'], deployable_passing=[(v['world'], v['rule']) for v in deployable_pass],
                   bound_passing=[(v['world'], v['rule']) for v in bound_pass], episodes=gate['episodes']),
              open(out_dir / 'GATE.json', 'w'), indent=1)
    if not gate['passed']:
        json.dump(dict(stop=True, reason='Stage 3 gate failed: no deployable coordinated rule is useful against the strongest local controls',
                       next='Stage 4 pilot and Stage 5 12-combination run are NOT built or launched', see='FINDINGS.md'),
                  open(out_dir / 'STOP.json', 'w'), indent=1)
    elif (out_dir / 'STOP.json').exists():
        (out_dir / 'STOP.json').unlink()
    print(f"gate passed: {gate['passed']}  episodes: {gate['episodes']}  runtime: {runtime:.0f}s")
    for v in verdicts:
        print(f"{v['world']:28s} {v['rule']:36s} dep={int(v['deployable'])} G1={int(v['G1'])} G2={int(v['G2'])}/{int(v['G2_declared'])} "
              f"G3={int(v['G3'])}/{int(v['G3_declared'])} G4={int(v['G4'])} E1={v['E1']:.2f} P1={v['P1']:.3f} depth={v['depth']:.2f} "
              f"cost={v['cost']:.2f} ret={v['ret']:.2f} hand={v['handoffs']:.2f} dom={v['dominated_by']}")


if __name__ == '__main__':
    main()
