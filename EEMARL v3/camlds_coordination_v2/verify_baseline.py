"""Stage 1: re-derive every numeric claim of the two review documents from the saved 7de818e22 artifacts.

Read-only over camlds_diagnostic/results. No training, no CUDA. Writes results/stage1/VERIFY_CLAIMS.{json,md}.
Usage: python verify_baseline.py [--workers N]
"""
import argparse, gzip, hashlib, itertools, json, sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
DIAG = HERE.parent / 'camlds_diagnostic'
RES = DIAG / 'results'
OUT = HERE / 'results' / 'stage1'
ENC = {'allpos': 'Transformer', 'gru_allpos': 'GRU', 'lstm_allpos': 'LSTM', 'no_history': 'NoHistory'}
LEARN = {'MAPPO_CF': 'MAPPO+CF', 'independent_IPPO': 'Independent IPPO'}
CHECKPOINTS = ('initial', 'final', 'selected')


def load(p):
    with gzip.open(p, 'rt', encoding='utf-8') as f:
        return json.load(f)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest(), p.stat().st_size


def aggregate(rows, focal):
    """Independent re-implementation of the study's focal metrics (checked against the saved cell summaries)."""
    streams = [s for r in rows for s in r['streams'] if s['run'] in focal]
    eligible = [s for s in streams if s['eligible']]
    engaged = sum(s['engaged'] for r in rows for s in r['streams'])
    return dict(E1=float(np.mean([s['engaged'] for s in streams])),
                P1=(sum(s['protected'] for s in eligible) / len(eligible)) if eligible else None,
                depth=float(np.mean([s['depth'] for s in streams])),
                cost=float(np.mean([r['cost'] for r in rows])),
                cost_per_engaged=sum(r['cost'] for r in rows) / engaged if engaged else None)


def cell_job(args):
    key, focal = args
    s, seed, arch, learner = key
    d = RES / 'cells' / ('S' + s) / f's{seed}' / arch / learner
    out = {}
    for cp in CHECKPOINTS:
        rows = load(d / f'{cp}_primary.json.gz')
        m = aggregate(rows, set(focal))
        m_all = aggregate(rows, {st['run'] for r in rows for st in r['streams']})
        mech = Counter()
        for r in rows:
            for t in r['trace_steps']:
                mech['high_executed_agent_ticks'] += sum(a in (2, 5) for a in t['executed'])
                mech['acks'] += len(t.get('acknowledgements', []))
            mech['handoffs'] += r['handoffs']; mech['collector_commands'] += r['collection_commands']
            mech['k_denials'] += r['denials']; mech['episodes'] += 1
            c = r['diagnostics']['counts']
            mech['request_without_ack_ticks'] += c.get('request_without_ack_ticks', 0)
        out[cp] = dict(metrics=m, metrics_all=m_all, mechanism=dict(mech))
    return key, out


def main():
    global OUT
    ap = argparse.ArgumentParser(); ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--out', default=str(OUT))
    args = ap.parse_args()
    OUT = Path(args.out)
    OUT.mkdir(parents=True, exist_ok=True)
    claims = []

    def claim(doc, text, expected, found, tol=None, note=''):
        if tol is None:
            ok = expected == found
        else:
            ok = found is not None and abs(float(expected) - float(found)) <= tol
        claims.append(dict(doc=doc, claim=text, expected=expected, found=found, ok=bool(ok), note=note))

    # ---- proof files -------------------------------------------------------------------------------------
    verify = json.load(open(RES / 'VERIFY.json')); selftest = json.load(open(RES / 'selftest.json'))
    smoke = json.load(open(RES / 'smoke.json'))
    claim('checklist', 'PC1 selftests', 22, selftest['tests']); claim('checklist', 'selftests passed', True, selftest['passed'])
    claim('checklist', 'PC1 smoke tests', 4, smoke['tests']); claim('checklist', 'smoke passed', True, smoke['passed'])
    claim('checklist', 'verified cells', 168, verify['cells']); claim('checklist', 'full replay', True, verify['full_replay'])
    claim('checklist', 'VERIFY passed', True, verify['passed'])
    claim('checklist', 'proof-listed files', 2570, len(verify['hashes']))
    mism, nbytes = [], 0
    for rel, h in sorted(verify['hashes'].items()):
        got, n = sha(RES / rel); nbytes += n
        if got != h:
            mism.append(rel)
    claim('checklist', 'SHA-256 mismatches over proof-listed files', 0, len(mism))
    claim('checklist', 'bytes checked', 555522677, nbytes)
    claim('checklist', 'stack is CUDA RTX 4080 SUPER', True, verify['stack'].get('device') == 'cuda' and '4080' in verify['stack'].get('gpu', ''))

    # ---- per-cell recomputation --------------------------------------------------------------------------
    sys.path.insert(0, str(DIAG))
    summary = json.load(open(RES / 'summary.json'))
    cells = {tuple(c['key']): c for c in summary['cells']}
    import common  # noqa: E402  (diagnostic helpers; read-only)
    common.C.setup()
    focal = {s: common.fold(s)['test_runs'] for s in common.CFG['scenarios']}
    jobs = [(k, focal[k[0]]) for k in sorted(cells)]
    rec = {}
    with ProcessPoolExecutor(args.workers) as pool:
        for key, out in pool.map(cell_job, jobs):
            rec[key] = out
    episodes = sum(rec[k][cp]['mechanism']['episodes'] for k in rec for cp in CHECKPOINTS)
    claim('checklist', 'stored initial/final/selected primary episodes', 14688, episodes)
    worst = 0.
    for k, out in rec.items():
        for cp in CHECKPOINTS:
            for scope, mine in (('focal', 'metrics'), ('bundle', 'metrics_all')):
                saved = cells[k]['primary'][f'{cp}/primary'][scope]
                for m in ('E1', 'P1', 'depth', 'cost', 'cost_per_engaged'):
                    a, b = out[cp][mine][m], saved[m]
                    if (a is None) != (b is None):
                        worst = float('inf')
                    elif a is not None:
                        worst = max(worst, abs(a - b))
    claim('checklist', 'max |recomputed - saved| cell metric (focal and all-stream summaries, 3 checkpoints)', 0.0, worst, tol=1e-9)

    # ---- grouped tables (scenario/seed/input macro, P1 over defined values) ------------------------------
    def macro(keys, cp, m):
        per_s = defaultdict(list)
        for k in keys:
            v = rec[k][cp]['metrics'][m]
            if v is not None:
                per_s[k[0]].append(v)
        return float(np.mean([np.mean(v) for v in per_s.values()])) if per_s else None

    tableA = {}
    for arch, learner in itertools.product(ENC, LEARN):
        keys = [k for k in rec if k[2] == arch and k[3] == learner]
        for cp in CHECKPOINTS:
            tableA[(arch, learner, cp)] = {m: macro(keys, cp, m) for m in ('E1', 'P1', 'depth', 'cost')}
    docA = {  # checklist appendix A
        ('allpos', 'MAPPO_CF'): [(2.371, 14.35, 3.159, 11.260), (2.268, 7.86, 2.951, 4.711), (2.388, 8.43, 3.018, 6.028)],
        ('allpos', 'independent_IPPO'): [(2.371, 14.35, 3.159, 11.260), (1.869, 4.27, 2.636, 2.985), (2.063, 7.10, 3.015, 3.353)],
        ('gru_allpos', 'MAPPO_CF'): [(2.397, 13.43, 3.257, 11.282), (2.088, 6.07, 2.833, 3.934), (2.354, 9.36, 3.058, 5.223)],
        ('gru_allpos', 'independent_IPPO'): [(2.397, 13.43, 3.257, 11.282), (1.951, 7.82, 2.679, 2.909), (1.983, 8.28, 2.661, 3.528)],
        ('lstm_allpos', 'MAPPO_CF'): [(2.322, 12.50, 3.124, 11.153), (2.344, 11.93, 3.151, 2.807), (2.204, 10.80, 3.030, 3.165)],
        ('lstm_allpos', 'independent_IPPO'): [(2.322, 12.50, 3.124, 11.153), (2.060, 11.99, 2.724, 2.815), (2.011, 10.29, 2.647, 3.193)],
        ('no_history', 'MAPPO_CF'): [(2.332, 14.35, 3.134, 10.657), (1.968, 12.54, 2.523, 3.993), (2.335, 9.41, 2.908, 5.727)],
        ('no_history', 'independent_IPPO'): [(2.332, 14.35, 3.134, 10.657), (2.011, 9.67, 2.672, 3.175), (2.131, 9.77, 2.823, 3.488)],
    }
    bad = 0
    for (arch, learner), vals in docA.items():
        for cp, (e1, p1, dep, cost) in zip(CHECKPOINTS, vals):
            got = tableA[(arch, learner, cp)]
            for exp, m, scale in ((e1, 'E1', 1), (p1, 'P1', 100), (dep, 'depth', 1), (cost, 'cost', 1)):
                if abs(got[m] * scale - exp) > (0.006 if m == 'P1' else 0.0006):
                    bad += 1
    claim('checklist', 'Appendix A: 96 numbers (8 arms x 3 checkpoints x 4 metrics) reproduced to printed precision', 0, bad)
    lowerP1 = sum(tableA[(a, l, 'selected')]['P1'] < tableA[(a, l, 'initial')]['P1'] for a in ENC for l in LEARN)
    claim('checklist', 'selected P1 below initial P1 in all 8 arms', 8, lowerP1)
    moreCost = sum(tableA[(a, 'MAPPO_CF', 'selected')]['cost'] > tableA[(a, 'independent_IPPO', 'selected')]['cost'] for a in ENC)
    claim('checklist', 'MAPPO+CF selected cost above IPPO in 3 of 4 inputs', 3, moreCost)
    e1wins = sum(tableA[(a, 'MAPPO_CF', 'selected')]['E1'] > tableA[(a, 'independent_IPPO', 'selected')]['E1'] for a in ENC)
    claim('checklist', 'MAPPO+CF selected E1 above IPPO (overall macro), inputs', 4, e1wins,
          note='"usually beats" holds overall; per scenario the sign varies (Appendix B)')

    rules = {(r['scenario'], r['rule']): r['metrics'] for r in summary['rules']}
    overall_rules = {r: rules.get(('overall', r)) or rules.get(('all', r)) for r in ('fixed_1', 'fixed_4', 'local_greedy', 'protocol', 'no_handoffs')}
    if any(v is None for v in overall_rules.values()):
        overall_rules = {}
        for r in ('fixed_1', 'fixed_4', 'local_greedy', 'protocol', 'no_handoffs'):
            per = [rules[(s, r)] for s in common.CFG['scenarios']]
            overall_rules[r] = {m: float(np.mean([x[m] for x in per if x[m] is not None])) for m in ('E1', 'P1', 'depth', 'cost')}
    docC = {'fixed_1': (2.466, 0.00, 3.609, 7.763), 'fixed_4': (2.805, 27.25, 3.722, 9.008),
            'local_greedy': (3.551, 3.33, 2.722, 13.854), 'protocol': (2.828, 12.29, 2.376, 12.826),
            'no_handoffs': (2.158, 11.19, 2.465, 11.203)}
    bad = 0
    for r, (e1, p1, dep, cost) in docC.items():
        got = overall_rules[r]
        bad += abs(got['E1'] - e1) > 6e-4; bad += abs(got['P1'] * 100 - p1) > 6e-3
        bad += abs(got['depth'] - dep) > 6e-4; bad += abs(got['cost'] - cost) > 6e-4
    claim('checklist', 'Appendix C overall rule rows (5 rules x 4 metrics)', 0, bad)
    best_learner_p1 = max(tableA[(a, l, 'selected')]['P1'] for a in ENC for l in LEARN)
    best_learner_depth = max(tableA[(a, l, 'selected')]['depth'] for a in ENC for l in LEARN)
    claim('checklist', 'fixed lure_file P1 above every selected learner arm', True, overall_rules['fixed_4']['P1'] > best_learner_p1)
    claim('checklist', 'fixed lure_file depth above every selected learner arm', True, overall_rules['fixed_4']['depth'] > best_learner_depth)

    # ---- mechanism counts (Appendix E) and unacknowledged request-ticks -----------------------------------
    mech = {}
    for learner in LEARN:
        for cp in CHECKPOINTS:
            c = Counter()
            for k in rec:
                if k[3] == learner:
                    c.update(rec[k][cp]['mechanism'])
            mech[(learner, cp)] = dict(c)
    for learner in LEARN:
        claim('checklist', f'{LEARN[learner]} initial high executed agent-ticks', 34939, mech[(learner, 'initial')]['high_executed_agent_ticks'])
        claim('checklist', f'{LEARN[learner]} initial K denials', 17592, mech[(learner, 'initial')]['k_denials'])
        claim('checklist', f'{LEARN[learner]} report episodes per checkpoint', 2448, mech[(learner, 'selected')]['episodes'])
        for cp in ('final', 'selected'):
            for m in ('high_executed_agent_ticks', 'acks', 'handoffs', 'collector_commands', 'k_denials'):
                claim('checklist', f'{LEARN[learner]} {cp} {m}', 0, mech[(learner, cp)][m])
        for m in ('acks', 'handoffs', 'collector_commands'):
            claim('checklist', f'{LEARN[learner]} initial {m}', 0, mech[(learner, 'initial')][m])
    claim('checklist', 'MAPPO+CF selected request-ticks without ACK', 31989, mech[('MAPPO_CF', 'selected')]['request_without_ack_ticks'])
    claim('checklist', 'IPPO selected request-ticks without ACK', 29607, mech[('independent_IPPO', 'selected')]['request_without_ack_ticks'])

    # ---- learning curves: executed high share and team reward, first/last 8 updates -----------------------
    for learner, (hs0, hs1, r0, r1) in {'MAPPO_CF': (14.0, 0.02, -0.695, -0.003), 'independent_IPPO': (21.4, 0.32, -0.807, -0.027)}.items():
        first, last, rf, rl = np.zeros(6), np.zeros(6), [], []
        for k, c in cells.items():
            if k[3] != learner:
                continue
            L = sorted(c['learning'], key=lambda x: x['update'])
            for u in L[:8]:
                first += np.asarray(u['executed']); rf.append(u['mean_team_reward'])
            for u in L[-8:]:
                last += np.asarray(u['executed']); rl.append(u['mean_team_reward'])
        share0 = 100 * (first[2] + first[5]) / first.sum(); share1 = 100 * (last[2] + last[5]) / last.sum()
        claim('checklist', f'{LEARN[learner]} high-response share first 8 updates (%)', hs0, round(share0, 2), tol=0.06)
        if learner == 'MAPPO_CF':
            claim('checklist', 'MAPPO+CF high-response share last 8 updates below 0.02%', True, bool(share1 < 0.02), note=f'found {share1:.4f}%')
        else:
            claim('checklist', 'IPPO high-response share last 8 updates (%)', hs1, round(share1, 3), tol=0.006)
        claim('checklist', f'{LEARN[learner]} mean team reward/tick, first 8', r0, round(float(np.mean(rf)), 4), tol=6e-4)
        claim('checklist', f'{LEARN[learner]} mean team reward/tick, last 8', r1, round(float(np.mean(rl)), 4), tol=6e-4)

    # ---- selection-set curve (validation bundles, not focal) ----------------------------------------------
    for learner, (e0, e1) in {'MAPPO_CF': (3.594, 5.099), 'independent_IPPO': (3.594, 4.814)}.items():
        ks = [k for k in cells if k[3] == learner]
        start = np.mean([cells[k]['curve'][0]['E1'] for k in ks])
        final = np.mean([cells[k]['curve'][-1]['E1'] for k in ks])
        sel = np.mean([next(p['E1'] for p in cells[k]['curve'] if p['update'] == cells[k]['selected_update']) for k in ks])
        claim('checklist', f'{LEARN[learner]} selection-set E1 at update 0', e0, round(float(start), 4), tol=6e-4)
        claim('checklist', f'{LEARN[learner]} selection-set E1 rises to', e1, round(float(final), 4), tol=6e-4,
              note=f'this is the FINAL update (128). At the selected update it is {sel:.3f}, chosen on these same 6 bundles (optimistic by construction)')

    # ---- Appendix D sensitivities, Appendix F spending and F1 ---------------------------------------------
    for learner in LEARN:
        ks = [k for k in cells if k[3] == learner]
        for cond in ('no_handoffs', 'failed_exposure_half', 'slow_network'):
            mx = max(abs(cells[k]['sensitivity_deltas'][cond][m]) for k in ks for m in ('E1', 'P1', 'depth', 'cost')
                     if cells[k]['sensitivity_deltas'][cond][m] is not None)   # P1 is NA (None) for S4
            claim('checklist', f'{LEARN[learner]} {cond} deltas exactly zero in every cell', 0.0, mx, tol=0.0)
    def macro_cell(ks, f):
        per = defaultdict(list)
        for k in ks:
            per[k[0]].append(f(cells[k]))
        return float(np.mean([np.mean(v) for v in per.values()]))
    costs = {}
    for learner in LEARN:
        ks = [k for k in cells if k[3] == learner]
        costs[learner] = {g: macro_cell(ks, lambda c, g=g: c['costs'].get(g, 0.)) for g in ('production', 'standby')}
    claim('checklist', 'MAPPO+CF production cost/bundle', 1.996, round(costs['MAPPO_CF']['production'], 3), tol=6e-4)
    claim('checklist', 'MAPPO+CF standby cost/bundle', 3.040, round(costs['MAPPO_CF']['standby'], 3), tol=6e-4)
    claim('checklist', 'IPPO production cost/bundle', 1.813, round(costs['independent_IPPO']['production'], 3), tol=6e-4)
    claim('checklist', 'IPPO standby cost/bundle', 1.577, round(costs['independent_IPPO']['standby'], 3), tol=6e-4)
    extra_total = sum(costs['MAPPO_CF'].values()) - sum(costs['independent_IPPO'].values())
    extra_standby = costs['MAPPO_CF']['standby'] - costs['independent_IPPO']['standby']
    claim('checklist', 'MAPPO+CF extra cost/bundle vs IPPO', 1.645, round(extra_total, 3), tol=1.5e-3)
    claim('checklist', 'standby part of the extra cost', 1.463, round(extra_standby, 3), tol=1.5e-3)
    for arch, (fm, fi) in {'allpos': (0.358, 0.359), 'gru_allpos': (0.531, 0.533), 'lstm_allpos': (0.527, 0.514)}.items():
        for learner, exp in (('MAPPO_CF', fm), ('independent_IPPO', fi)):
            ks = [k for k in cells if k[2] == arch and k[3] == learner]
            got = float(np.mean([cells[k]['visited_nonempty_local_history_micro_f1'] for k in ks]))
            claim('checklist', f'{ENC[arch]} {LEARN[learner]} visited-history micro-F1', exp, round(got, 3), tol=6e-4)

    # ---- design-document arithmetic ------------------------------------------------------------------------
    cfg = json.load(open(DIAG / 'config.json'))
    claim('design', 'on-policy ticks per cell = 128 x 16 x 64', 131072, cfg['updates'] * cfg['n_envs'] * cfg['rollout'])
    cf = {cells[k]['counterfactual_steps'] for k in cells if k[3] == 'MAPPO_CF'}
    claim('design', 'MAPPO+CF one-tick CF branches per cell', {524288}, cf)
    claim('design', 'IPPO CF branches per cell', {0}, {cells[k]['counterfactual_steps'] for k in cells if k[3] == 'independent_IPPO'})
    claim('design', 'evaluate every 16 updates', 16, cfg['evaluate_every'])
    runs = {s: len(common.fold(s)['test_runs']) for s in common.CFG['scenarios']}
    claim('design', 'focal runs per scenario S1..S7', {'1': 18, '2': 2, '3': 6, '4': 1, '5': 1, '6': 5, '7': 1}, runs)

    ok = sum(c['ok'] for c in claims)
    json.dump(dict(claims=claims, passed=ok, total=len(claims), mismatched_files=mism, bytes=nbytes,
                   tableA={'|'.join(k): v for k, v in tableA.items()}, mechanism={'|'.join(k): v for k, v in mech.items()},
                   costs=costs), open(OUT / 'VERIFY_CLAIMS.json', 'w'), indent=1, default=str)
    lines = ['# Stage 1: claim verification against saved 7de818e22 artifacts', '',
             f'{ok} of {len(claims)} checks agree. Read-only recomputation on the development PC (CPU); no CUDA rerun.', '',
             '| Doc | Claim | Expected | Found | Agrees | Note |', '|---|---|---|---|---|---|']
    for c in claims:
        lines.append(f"| {c['doc']} | {c['claim']} | {c['expected']} | {c['found']} | {'yes' if c['ok'] else '**NO**'} | {c['note']} |")
    (OUT / 'VERIFY_CLAIMS.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'{ok}/{len(claims)} claims agree')
    for c in claims:
        if not c['ok']:
            print('DISAGREE:', c)


if __name__ == '__main__':
    main()
