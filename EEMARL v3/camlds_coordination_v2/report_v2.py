"""Write results/stage3/AUDIT.md from results/stage3/audit.json (no simulation)."""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'results' / 'stage3'
CFG = json.load(open(HERE / 'config.json'))
A = json.load(open(OUT / 'audit.json')); D = json.load(open(OUT / 'digest.json'))
T, F, S, V = A['table'], A['funnels'], A['per_scenario'], A['verdicts']
LOCAL = CFG['local_controls']; COORD = CFG['coordinated_rules']
DEPLOY = [w for w, s in CFG['worlds'].items() if s['deployable']]
BOUNDS = [w for w, s in CFG['worlds'].items() if not s['deployable']]
L = []


def f(x, n=3):
    return 'NA' if x is None else f'{x:.{n}f}'


def row(w, c):
    v = T[f'{w}|{c}']
    return (f"| {c} | {f(v['E1'])} | {f(v['P1'])} | {f(v['depth'])} | {f(v['cost'], 2)} | {f(v['cost_per_engaged'])} | "
            f"{f(v['return'], 2)} | {f(v['return'] + v['cost'], 2)} | {f(v['handoffs'], 2)} |")


HEAD = ['| Policy (h = handoffs, m = messages) | E1 | P1 | depth | cost/bundle | cost/engaged | team return | return + cost | handoffs/bundle |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
g = A['gate']
L += ['# Stage 3: no-training coordination audit (development data)', '',
      f"Population: all 7 scenarios, seeds 10-12, the diagnostic report bundles (focal run x 3 validation companions x 2 draws), "
      f"same draws for every policy. {g['episodes']} episodes, {g['runtime_s']} s on the development PC (CPU, rules only).",
      f"Global trace digest: `{D['global_digest']}`. Macro mean over scenarios; P1 over the 6 eligible scenarios (S4 NA).", '',
      f"**Gate: {'PASS' if g['passed'] else 'FAIL'}.** Deployable rules passing (declared or revision 1): "
      f"{[(v['world'], v['rule']) for v in g['deployable_passing']] or 'none'}. "
      f"Non-deployable bounds passing: {[(v['world'], v['rule']) for v in g['bound_passing']] or 'none'}.", '']

L += ['## 1. Best value of each endpoint: local controls versus coordinated rules (deployable worlds)', '',
      '| World | Endpoint | best local control | value | best coordinated rule (handoffs on) | value |', '|---|---|---|---:|---|---:|']
for w in DEPLOY:
    loc = {c.split('|')[0]: T[f'{w}|{c}'] for c in [x + '|h=1|m=1' for x in LOCAL]}
    co = {c.split('|')[0]: T[f'{w}|{c}'] for c in [x + '|h=1|m=1' for x in COORD + ['protocol']] if f'{w}|{c}' in T}
    for m, better in (('E1', max), ('P1', max), ('depth', max), ('return', max), ('cost_per_engaged', min)):
        pool_l = {k: v[m] for k, v in loc.items() if v[m] is not None and (m != 'cost_per_engaged' or v['E1'] > 1)}
        pool_c = {k: v[m] for k, v in co.items() if v[m] is not None}
        bl = better(pool_l, key=pool_l.get); bc = better(pool_c, key=pool_c.get)
        L.append(f'| {w} | {m} | {bl} | {f(pool_l[bl])} | {bc} | {f(pool_c[bc])} |')
L += ['', 'cost/engaged excludes locals with E1 <= 1 (fixed_0 engages almost nothing at zero price).', '']

L += ['## 2. Gate verdicts (handoffs on, deployable worlds first)', '',
      'G1 handoffs >= 0.25/bundle; G2 handoffs lift the rule above the local frontier (revision 1) / declared: return, E1, P1 above its handoffs-off twin; '
      'G3 not dominated by any local control or cheaper two-rule mixture (revision 1) / declared: equal-cost mixture; G4 team return above every local control.', '',
      '| World | Rule | G1 | G2 rev/decl | G3 rev/decl | G4 | E1 | P1 | depth | cost | return | best local return | dominated by |',
      '|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|']
for v in sorted(V, key=lambda v: (not v['deployable'], v['world'], v['rule'])):
    yn = lambda b: 'yes' if b else 'no'
    L.append(f"| {v['world']} | {v['rule']} | {yn(v['G1'])} | {yn(v['G2'])}/{yn(v['G2_declared'])} | {yn(v['G3'])}/{yn(v['G3_declared'])} | "
             f"{yn(v['G4'])} | {f(v['E1'])} | {f(v['P1'])} | {f(v['depth'])} | {f(v['cost'], 2)} | {f(v['ret'], 2)} | "
             f"{f(v['best_local_return'], 2)} | {v['dominated_by'] or '-'} |")
L.append('')

L += ['## 3. All policies per deployable world', '']
for w in DEPLOY:
    L += [f"### {w}: {CFG['worlds'][w]['kind']}", ''] + HEAD
    for c in [x + '|h=1|m=1' for x in LOCAL]:
        L.append(row(w, c))
    for x in COORD + ['protocol']:
        for suf in ('|h=1|m=1', '|h=0|m=1', '|h=1|m=0'):
            if f'{w}|{x}{suf}' in T:
                L.append(row(w, x + suf))
    L.append('')

L += ['## 4. Handoff funnel (per bundle; denominators in the first columns)', '',
      'A follow starts when a lure engages while the source holds a valid ACK lease. Outcomes are per stream that started a follow.', '',
      '| World | Rule | lure-engaged production cmds | follows started | admitted | admitted: burned in trap | burned in collection | burned back in production | goal lost | survived | not admitted: goal lost in flight | not admitted: other | decoy cmds | decoy engaged | decoy failed-response exposures | decoy engaged exposures |',
      '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for w in DEPLOY + ['U0_parent_oracle_collector', 'U3_direct_oracle_collector', 'S3_failed_zero']:
    for x in COORD[:3] + ['protocol']:
        k = f'{w}|{x}|h=1|m=1'
        if k not in F:
            continue
        q = F[k]; b = q['bundles']; n = lambda key: q.get(key, 0) / b
        follows = n('follow_started_from_stage0') + n('follow_started_from_stage1')
        other = n('not_admitted:burned_production') + n('not_admitted:burned_trap') + n('not_admitted:burned_dead_end') + n('not_admitted:survived')
        dc = n('trap_commands') + n('collection_commands')
        L.append(f"| {w} | {x} | {n('lure_engaged_production'):.2f} | {follows:.2f} | {n('streams_admitted'):.2f} | "
                 f"{n('admitted:burned_trap'):.2f} | {n('admitted:burned_collection'):.2f} | {n('admitted:burned_production'):.2f} | "
                 f"{n('admitted:goal_lost'):.2f} | {n('admitted:survived'):.2f} | {n('not_admitted:goal_lost'):.2f} | {other:.2f} | "
                 f"{dc:.2f} | {n('trap_engaged') + n('collection_engaged'):.2f} | "
                 f"{n('trap_exposed_failed') + n('collection_exposed_failed'):.2f} | {n('trap_exposed_engaged') + n('collection_exposed_engaged'):.2f} |")
L.append('')

L += ['## 5. Request-ticks without an ACK, by first blocking reason (per bundle)', '',
      'These are request-ticks, not unique sessions (one request can wait several ticks).', '',
      '| World | Rule | request-ticks | with lease | receiver not preparing | preparing, not ready yet | denied by K | other high service | receiver reserved | receiver busy | K full |',
      '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for w in DEPLOY:
    for x in COORD[:3] + ['protocol']:
        k = f'{w}|{x}|h=1|m=1'
        if k not in F:
            continue
        q = F[k]; b = q['bundles']; n = lambda key: q.get(key, 0) / b
        r = 'request_ticks_no_ack:'
        L.append(f"| {w} | {x} | {n('request_ticks'):.2f} | {n('request_ticks_with_lease'):.2f} | {n(r + 'receiver_not_preparing'):.2f} | "
                 f"{n(r + 'receiver_not_ready_yet'):.2f} | {n(r + 'receiver_denied_by_K'):.2f} | {n(r + 'receiver_other_high'):.2f} | "
                 f"{n(r + 'receiver_reserved'):.2f} | {n(r + 'receiver_busy'):.2f} | {n(r + 'K_full'):.2f} |")
L.append('')

L += ['## 6. Lease lifecycle correction (W0 parent versus W1 lease fix)', '',
      '| Rule | stale lease-ticks/bundle W0 | W1 | leases released by the fix/bundle (W1) | E1 W0 -> W1 | P1 W0 -> W1 | cost W0 -> W1 | return W0 -> W1 |',
      '|---|---:|---:|---:|---|---|---|---|']
for x in COORD[:3] + ['protocol']:
    a0, a1 = F[f'W0_parent|{x}|h=1|m=1'], F[f'W1_lease_fix|{x}|h=1|m=1']
    t0, t1 = T[f'W0_parent|{x}|h=1|m=1'], T[f'W1_lease_fix|{x}|h=1|m=1']
    L.append(f"| {x} | {a0.get('stale_lease_ticks_after_step', 0) / a0['bundles']:.2f} | {a1.get('stale_lease_ticks_after_step', 0) / a1['bundles']:.2f} | "
             f"{a1.get('stale_leases_released', 0) / a1['bundles']:.2f} | {f(t0['E1'])} -> {f(t1['E1'])} | {f(t0['P1'])} -> {f(t1['P1'])} | "
             f"{f(t0['cost'], 2)} -> {f(t1['cost'], 2)} | {f(t0['return'], 2)} -> {f(t1['return'], 2)} |")
L += ['', 'W1 still shows a few stale lease-ticks: a lease granted at the end of a tick for a request whose attacker had already moved is released one tick later.', '']

L += ['## 7. Bounds and assumption sensitivities (not deployable; cannot pass the gate)', ''] + HEAD
for w in BOUNDS:
    L.append(f"| **{w}**: {CFG['worlds'][w]['kind']} | | | | | | | | |")
    for x in COORD[:3] + ['protocol']:
        if f'{w}|{x}|h=1|m=1' in T:
            L.append(row(w, x + '|h=1|m=1'))
L.append('')

L += ['## 8. Per scenario (W3 direct redirect world, handoffs on for coordinated rules)', '',
      '| Scenario | Policy | E1 | P1 | depth | cost/bundle | team return | handoffs/bundle |', '|---|---|---:|---:|---:|---:|---:|---:|']
for s in CFG['population']['scenarios']:
    for c in ('fixed_3|h=1|m=1', 'fixed_4|h=1|m=1', 'local_greedy|h=1|m=1', 'coord:lure_file|h=1|m=1', 'coord:greedy|h=1|m=1'):
        v = S[f'W3_direct_redirect|{c}'][s]
        L.append(f"| S{s} | {c.split('|')[0]} | {f(v['E1'])} | {f(v['P1'])} | {f(v['depth'])} | {f(v['cost'], 2)} | {f(v['return'], 2)} | {f(v['handoffs'], 2)} |")
L.append('')
(OUT / 'AUDIT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('wrote', OUT / 'AUDIT.md', len(L), 'lines')
