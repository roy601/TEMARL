"""REPORT.md from verified outputs only (selftest.json, audit/, pilot/). Never changes a number.

    python report_v3.py --root results/dev
The four verdicts are kept separate: (1) implementation, (2) coordination value of bounded collection under matched
resources (hand-written rules), (3) acquisition by learners, (4) counterfactual-credit increment over plain MAPPO.
"""
import argparse, json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / 'AUDIT_SPEC.json').read_text(encoding='utf-8'))


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8')) if Path(p).exists() else None


def f(x, d=3):
    return 'NA' if x is None else f'{x:.{d}f}' if isinstance(x, float) else str(x)


def table(head, rows):
    out = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    out += ['| ' + ' | '.join(f(c) for c in r) + ' |' for r in rows]
    return out


def ck(name, h=1, m=1):
    return f'{name}|h={h}|m={m}'


def rules_of(w):
    direct = SPEC['worlds'][w]['v3'].get('direct_redirect')
    return SPEC['coordinated_rules'] + ([] if direct else SPEC['chain_only_rules'])


def audit_section(a, v, g, stop):
    T, FN, PS = a['table'], a['funnels'], a['per_scenario']
    L = [f"Audit: {a['episodes']} episodes, spec sha256 `{a['spec_sha256'][:16]}`, code identity `{a['code_identity'][:16]}`, "
         f"full replay: **{'VERIFIED' if v and v['passed'] else 'NOT VERIFIED'}** (global digest `{v['global_digest'][:16] if v else 'NA'}`).", '']
    metric_head = ['rule', 'E1', 'P1', 'depth', 'expo', 'b.E1', 'b.P1', 'b.depth', 'joint', 'cost', 'cost/eng', 'return',
                   'handoffs', 'prod.coll', 'dwell']
    keys = ('E1', 'P1', 'depth', 'exposure', 'bundle_E1', 'bundle_P1', 'bundle_depth', 'bundle_joint_protection', 'cost',
            'bundle_cost_per_engaged', 'return', 'handoffs', 'productive_collection', 'dwell')
    for w in (k for k, s in SPEC['worlds'].items() if s['role'] == 'primary'):
        L += [f'### Primary world {w}', '', SPEC['worlds'][w].get('kind', ''), '',
              'Focal = the held-out scenario stream; b. = bundle (both streams). Macro mean over 7 scenarios.', '']
        rows = [[n] + [T[f'{w}|{ck(n)}'][k] for k in keys] for n in SPEC['local_controls'] + rules_of(w)]
        L += table(metric_head, rows) + ['']
        L += ['Matching controls (return / E1 / P1): handoffs on, handoffs off (no-handoff twin), messages off '
              '(removes warnings, packets and the ACK handshake together).', '']
        rows = []
        for n in rules_of(w):
            on, off, mo = T[f'{w}|{ck(n)}'], T[f'{w}|{ck(n, 0)}'], T[f'{w}|{ck(n, 1, 0)}']
            rows.append([n] + [x[k] for x in (on, off, mo) for k in ('return', 'E1', 'P1')])
        L += table(['rule', 'ret', 'E1', 'P1', 'ret h=0', 'E1 h=0', 'P1 h=0', 'ret m=0', 'E1 m=0', 'P1 m=0'], rows) + ['']
        L += ['Funnel (summed over every bundle; denominators in the first columns). Reached = request instances that '
              'reached the stage at least once; first failure = where an instance ended.', '']
        rows = []
        for n in rules_of(w):
            F = Counter(FN[f'{w}|{ck(n)}'])
            fails = sorted(((k.split(':', 1)[1], c) for k, c in F.items() if k.startswith('request_first_failure:')),
                           key=lambda kv: -kv[1])[:3]
            dead = sorted(((k.split(':', 1)[1], c) for k, c in F.items() if k.startswith('dead_end:')), key=lambda kv: -kv[1])[:2]
            rows.append([n, F['bundles'], F['requests_created'], F['request_reached_prepared'], F['request_reached_acked'],
                         F['request_reached_lured'], F['request_reached_admitted'], F['streams_admitted'], F['admitted_protected'],
                         F['admitted_eligible'], '; '.join(f'{k} {c}' for k, c in fails),
                         '; '.join(f'{k} {c}' for k, c in dead) or '-',
                         f"{F['profile_supported']}/{F['profile_fallback']}/{F['profile_unready']}",
                         f"{F['exposure_stage0']}/{F['exposure_stage1']}/{F['exposure_stage2']}",
                         sum(c for k, c in F.items() if k.startswith('requests_cancelled:'))])
        L += table(['rule', 'bundles', 'requests', 'prepared', 'acked', 'lured', 'admitted', 'streams adm.', 'adm. protected',
                    'adm. eligible', 'first failure (top 3)', 'dead ends (top 2)', 'profile sup/fallback/unready',
                    'exposure prod/trap/coll', 'cancelled'], rows) + ['']
        L += ['Local controls, profile handling (supported / fallback / unready profile commands):', '']
        rows = [[n, f"{Counter(FN[f'{w}|{ck(n)}'])['profile_supported']}/{Counter(FN[f'{w}|{ck(n)}'])['profile_fallback']}/"
                    f"{Counter(FN[f'{w}|{ck(n)}'])['profile_unready']}", T[f'{w}|{ck(n)}']['E1'], T[f'{w}|{ck(n)}']['cost']]
                for n in SPEC['local_controls'] if n.startswith('local_profile')]
        L += table(['local rule', 'sup/fallback/unready', 'E1', 'cost'], rows) + ['']
    L += ['### Gate (frozen in AUDIT_SPEC.json; primary worlds only can pass)', '']
    rows = [[x['world'], x['rule'], x['G1'], x['G2'], x['G3'], x['G4'], x['passes'], x['G2_declared'], x['G3_declared'],
             x['passes_declared'], x['useful_tradeoff'], x['dominated_by'] or '-', x['ret'], x['best_local_return']]
            for x in a['verdicts'] if x['role'] == 'primary']
    L += table(['world', 'rule', 'G1', 'G2', 'G3', 'G4', 'pass', 'G2 decl', 'G3 decl', 'pass decl', 'useful trade-off',
                'dominated by', 'return', 'best local return'], rows) + ['']
    L += [f"**Gate: {'PASS' if g['passed'] else 'FAIL'}.** Passing: {g['passing'] or 'none'}. Useful trade-off (non-gating): "
          f"{g['useful_tradeoff'] or 'none'}.", '']
    if stop:
        L += ['Exact blocker (best value of each endpoint, local controls vs coordinated rules, same world):', '']
        rows = []
        for w, b in stop['blocker'].items():
            for m, x in b['best'].items():
                rows.append([w, m, x['local'], x['local_value'], x['coordinated'], x['coordinated_value']])
        L += table(['world', 'endpoint', 'best local', 'value', 'best coordinated', 'value'], rows) + ['']
        L += [f"Failing gate parts per world (count of rules failing each): "
              + '; '.join(f"{w}: {b['failing']}" for w, b in stop['blocker'].items()), '']
    L += ['### Sensitivities (predeclared, reported separately, cannot pass the gate)', '']
    rows = []
    for w, s in SPEC['worlds'].items():
        if s['role'] not in ('sensitivity', 'bound'):
            continue
        vs = [x for x in a['verdicts'] if x['world'] == w]
        locals_ = [n for n in SPEC['local_controls'] if f'{s.get("base", w) if s["role"] == "bound" else w}|{ck(n)}' in T]
        lw = s.get('base', w) if s['role'] == 'bound' else w
        bl = max(locals_, key=lambda n: T[f'{lw}|{ck(n)}']['return'])
        bc = max(vs, key=lambda x: x['ret'])
        rows.append([w, s['role'], bl, T[f'{lw}|{ck(bl)}']['return'], bc['rule'], bc['ret'], bc['E1'], bc['P1'],
                     bc['handoffs'], sum(x['passes'] or x['passes_declared'] for x in vs), sum(x['useful_tradeoff'] for x in vs)])
    L += table(['world', 'role', 'best local (return)', 'return', 'best coordinated', 'return', 'E1', 'P1', 'handoffs',
                'rules passing G1-G4', 'useful trade-offs'], rows) + ['']
    L += ['### Per scenario (primary worlds): best local and best coordinated rule by team return', '']
    rows = []
    for w in (k for k, s in SPEC['worlds'].items() if s['role'] == 'primary'):
        bl = max(SPEC['local_controls'], key=lambda n: T[f'{w}|{ck(n)}']['return'])
        bc = max(rules_of(w), key=lambda n: T[f'{w}|{ck(n)}']['return'])
        for s in SPEC['population']['scenarios']:
            a_, b_ = PS[f'{w}|{ck(bl)}'][s], PS[f'{w}|{ck(bc)}'][s]
            rows.append([w, s, bl, a_['return'], a_['E1'], a_['P1'], bc, b_['return'], b_['E1'], b_['P1'], b_['handoffs']])
    L += table(['world', 'S', 'best local', 'ret', 'E1', 'P1', 'best coordinated', 'ret', 'E1', 'P1', 'handoffs'], rows) + ['']
    return L


def pilot_section(root):
    plan, pv = read(root / 'pilot' / 'PILOT_PLAN.json'), read(root / 'pilot' / 'PILOT_VERIFY.json')
    if plan is None:
        return None, ['Not run.', '']
    import train_v3
    cells = {}
    for key in train_v3.plan():
        r = read(train_v3.cell_dir(key, root / 'pilot') / 'result.json')
        if r is not None:
            cells[key] = r
    L = [f"Pilot world {plan['options']['world']}; {len(cells)}/{len(plan['cells'])} cells complete; full replay "
         f"**{'VERIFIED' if pv and pv['passed'] else 'NOT VERIFIED'}**. Development evidence (the audit bundles).", '']
    rows = []
    for key, r in sorted(cells.items()):
        S = r['summaries']; sel, nh = S['selected/primary'], S['selected/no_handoffs']
        rows.append(list(key[:2]) + [key[3], r['selected_update'], sel['bundle']['E1'], sel['bundle']['P1'], sel['bundle']['depth'],
                    sel['bundle']['cost'], sel['ret'], sel['bundle']['handoffs'], sel['funnel'].get('streams_admitted', 0),
                    sel['ret'] - nh['ret'], sel['bundle']['E1'] - nh['bundle']['E1'], S['initial/primary']['ret'],
                    r['counterfactual_steps'], r['structure']['shared_actor']])
    L += table(['S', 'seed', 'learner', 'sel. update', 'b.E1', 'b.P1', 'b.depth', 'cost', 'return', 'handoffs/bundle', 'admitted streams',
                'ret − no_handoffs', 'E1 − no_handoffs', 'initial return', 'CF branches', 'shared actor'], rows) + ['']
    by = defaultdict(dict)
    for key, r in cells.items():
        by[key[:2]][key[3]] = r['summaries']['selected/primary']
    pairs = [(k, v) for k, v in sorted(by.items()) if 'MAPPO' in v and 'MAPPO_CF' in v]
    if pairs:
        rows = [[k[0], k[1], v['MAPPO_CF']['ret'] - v['MAPPO']['ret'], v['MAPPO_CF']['bundle']['E1'] - v['MAPPO']['bundle']['E1'],
                 (v['MAPPO_CF']['bundle']['P1'] or 0) - (v['MAPPO']['bundle']['P1'] or 0),
                 v['MAPPO_CF']['bundle']['handoffs'] - v['MAPPO']['bundle']['handoffs']] for k, v in pairs]
        L += ['CF increment (MAPPO_CF − MAPPO, same seed and scenario; descriptive, no significance claim):', '']
        L += table(['S', 'seed', 'Δ return', 'Δ E1', 'Δ P1', 'Δ handoffs/bundle'], rows) + ['']
    return cells, L


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--root', required=True)
    root = Path(ap.parse_args().root)
    st, a = read(root / 'selftest.json'), read(root / 'audit' / 'audit.json')
    v, g, stop = read(root / 'audit' / 'AUDIT_VERIFY.json'), read(root / 'audit' / 'GATE.json'), read(root / 'audit' / 'STOP.json')
    g = g['gate'] if g else None
    L = ['# camlds_coordination_v3 report (generated by report_v3.py from verified files)', '',
         f'Machine folder: `{root.name}`. Exploratory development audit on the diagnostic report bundles; '
         'not a held-out test and not a thesis confirmation.', '']
    cells, pl = pilot_section(root) if g and g['passed'] else (None, ['Not started: the frozen gate did not pass.', ''])
    L += ['## Four separate verdicts', '',
          f"1. **Implementation correct?** Tests: {('PASS, ' + str(st['tests']) + ' tests') if st and st['passed'] else 'not passed'}; "
          f"audit full replay: {'VERIFIED' if v and v['passed'] else 'not verified'}"
          + (f"; pilot full replay: {'VERIFIED' if read(root / 'pilot' / 'PILOT_VERIFY.json') else 'not verified'}" if cells is not None else '')
          + '. This is evidence of internal consistency and reproducibility, not a proof that the model is realistic.',
          f"2. **Does bounded collection create useful coordination under matched resources?** "
          + ('Gate PASS for ' + str(g['passing']) if g and g['passed'] else
             'No coordinated hand-written rule passed the frozen gate against local rules with the same bounded collector'
             if g else 'not decided') + '. Only hand-written rules were tested; this does not show that no learned policy can coordinate.',
          '3. **Do learners acquire it?** ' + ('See the pilot section (selected policy: admitted streams and primary − no_handoffs).'
                                              if cells else 'Not tested: training is blocked by design when the gate fails.'),
          '4. **CF increment over plain MAPPO?** ' + ('See the paired table in the pilot section (descriptive, 9 pairs).'
                                                     if cells else 'Not tested (no pilot).'), '']
    L += ['## Audit (no training)', ''] + (audit_section(a, v, g, stop) if a else ['Not run.', ''])
    L += ['## Three-arm pilot (conditional)', ''] + pl
    (root / 'REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8', newline='\n')
    print('wrote', root / 'REPORT.md')


if __name__ == '__main__':
    main()
