"""Rule policies and the feasibility gate (forked from aarf_v1_pilot/audit.py).

The gate asks, on validation SELECT draws only, whether the hand-written coordination protocol beats every tested
non-coordinating reference by the v0.2 margins in the corrected world. It is a feasibility check against tested
controls, not a proof that every uncoordinated policy is worse. If it fails, the run stops before cloning/PPO.
"""
import gzip
import json
import numpy as np
from rn_common import H, A, CFG, E, OUT, bundles, code_id, encoder, sha, write, assert_same, pairs
from rn_world import Bank, Network, TRAP, COLLECT, WorldRules, stress_rules

RULES = ('ordinary', 'fixed_1', 'fixed_2', 'fixed_3', 'fixed_4', 'fixed_5',
         'local_greedy', 'protocol', 'no_handoffs', 'no_requests', 'idle_fixed_1', 'idle_local_greedy',
         'adaptive_collection', 'adaptive_no_handoffs')
GATE_REFERENCES = ('fixed_1', 'fixed_2', 'fixed_3', 'fixed_4', 'fixed_5', 'local_greedy', 'no_handoffs', 'no_requests')
# What the corrections changed (diagnostics, never gate references): the same rule in the uncorrected aarf v0.2
# world, and with one correction removed at a time.
DIAGNOSTICS = ('protocol@legacy', 'no_handoffs@legacy', 'local_greedy@legacy',
               'protocol@no_F1', 'protocol@no_F2', 'protocol@no_F3', 'protocol@prior_v10')
class RuleBank:
    def features(self, logs):
        return np.zeros(H, np.float32), 1.


METRICS = ('E1', 'P1', 'depth', 'cost', 'cost_per_engaged', 'collection_commands', 'handoffs', 'exposure')
WITHOUT = {'prior_v10': {'collection_persistent': False, 'quality_exposure': False, 'topology_active': False}, 'no_F1': {'bait': 'free'}, 'no_F2': {'collection': 'full_image'}, 'no_F3': {'failed_exposure': False}}


def metric_checks(a, b):
    t = CFG['gate']
    return {'E1': a['E1'] - b['E1'] >= t['E1'], 'P1': a['P1'] - b['P1'] >= t['P1'],
            'depth': a['depth'] - b['depth'] >= t['depth'],
            'cost_per_engaged': a['cost_per_engaged'] <= (1 - t['cost_per_engaged_relative']) * b['cost_per_engaged']}


def actions(x, kind, scorer):
    """Each honeypot reads only its own row (a distributed endpoint protocol; no joint or global input)."""
    kind = kind.split('@')[0]
    if kind == 'ordinary':
        return np.zeros(A, np.int64)
    if kind.startswith('fixed_'):
        return np.full(A, int(kind[-1]), np.int64)
    adaptive = kind in ('adaptive_collection', 'adaptive_no_handoffs')
    if adaptive:
        kind = 'protocol'
    out = []
    for i, row in enumerate(x):
        if kind in ('idle_fixed_1', 'idle_local_greedy') and row[E.O_SIGHTED] <= 0:
            out.append(0); continue
        if kind == 'idle_fixed_1':
            out.append(1); continue
        if kind in ('local_greedy', 'idle_local_greedy'):
            lab = tuple(np.flatnonzero(row[E.O_TECH:E.O_TECH + E.NT]))
            out.append(max(range(1, 6), key=lambda a: (scorer.response_score(lab, a), -a)) if lab else 1)
            continue
        if kind not in ('protocol', 'no_handoffs', 'no_requests'):
            raise ValueError(kind)
        req = row[E.O_WIRED]
        if row[E.O_LOAD] > 0:
            lab = tuple(np.flatnonzero(row[E.O_TECH:E.O_TECH + E.NT]))
            op = max(range(1, 6), key=lambda a: (scorer.response_score(lab, a), -a)) if adaptive and lab else 5
        elif req > .75 and i in COLLECT:
            op = 5
        elif req > 0 and i in TRAP:
            op = 2
        elif row[E.O_MYCOMP] > 0:
            # Equal-price lure classes: use only the last locally observed labels.
            lab = tuple(np.flatnonzero(row[E.O_TECH:E.O_TECH + E.NT]))
            op = max((3, 4), key=lambda a: (scorer.response_score(lab, a), -a)) if lab else 3
        elif row[E.O_SIGHTED] > 0 and i in TRAP:
            op = 2
        else:
            op = 0  # no local demand, trap, collection or incoming warning: service off
        out.append(op)
    return np.asarray(out, np.int64)


def world_of(kind, rules=None):
    if rules is not None:
        return rules
    tag = kind.split('@')[1] if '@' in kind else None
    if tag is None:
        return WorldRules.default()
    if tag == 'legacy':
        return WorldRules.legacy()
    from dataclasses import replace
    return replace(WorldRules.default(), **WITHOUT[tag])


def play(bank, bs, kind, rules=None):
    out = []
    base = kind.split('@')[0]
    e = Network(bank, handoffs=base not in ('no_handoffs', 'adaptive_no_handoffs'), messages=base != 'no_requests', rules=world_of(kind, rules))
    for b in bs:
        e.reset(b)
        while not e.done:
            e.step(actions(e.local(), kind, e.scorer))
        out.append(dict(e.summary(), runs=[s.run_id for s in b[0]], offsets=list(b[1])))
    return out


def aggregate(rows):
    if not rows:
        raise ValueError('No evaluation rows')
    out = {k: float(np.mean([r[k] for r in rows])) for k in
           ('E1', 'depth', 'cost', 'handoffs', 'collection_commands', 'denials', 'exposure')}
    el = sum(r['eligible'] for r in rows)
    out['P1'] = sum(r['protected'] for r in rows) / el if el else None
    jp = [r['joint_protection'] for r in rows if r['joint_protection'] is not None]
    out['joint_protection'] = float(np.mean(jp)) if jp else None
    out['episodes'] = len(rows); out['eligible'] = el
    out['cost_per_engaged'] = sum(r['cost'] for r in rows) / max(1, sum(r['E1'] * 2 for r in rows))
    for k in ('follows', 'dead_ends', 'dead_end_exposures', 'failed_exposures', 'engaged_exposures', 'unobserved'):
        out[k] = float(np.mean([r['world'][k] for r in rows]))
    return out


def save_rows(path, rows):
    data = json.dumps(rows, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data, mtime=0))


def load_rows(path): return json.loads(gzip.decompress(path.read_bytes()))


def gate_from(summaries):
    gate = {}
    for f in CFG['folds']:
        means = {k: {m: float(np.mean([summaries[f'{f}/s{s}/{k}'][m] for s in CFG['seeds']])) for m in METRICS}
                 for k in RULES + DIAGNOSTICS}
        checks = {ref: metric_checks(means['protocol'], means[ref]) for ref in GATE_REFERENCES}
        checks['mechanism'] = {'collection_requires_handoff': means['protocol']['collection_commands'] > 0 and
                               means['no_handoffs']['collection_commands'] == 0}
        gate[f] = {'checks': checks, 'means': means, 'pass': all(v for d in checks.values() for v in d.values())}
    return gate


def run(rerun=False, bank_of=None):
    """All rules on the SELECT draws of every (fold, seed). rerun: replay and compare byte for byte."""
    episodes = 0; summaries = {}; hashes = {}
    saved = json.loads((OUT / 'AUDIT.json').read_text()) if rerun else None
    if rerun and saved['code'] != code_id():
        raise RuntimeError('Stale audit')
    for f, s in pairs():
        bank = bank_of(f, s) if bank_of else RuleBank()
        bs = bundles(f, s, CFG['select_repeats'])
        for kind in RULES + DIAGNOSTICS:
            key = f'{f}/s{s}/{kind}'; p = OUT / 'audit_rows' / f / f's{s}' / f'{kind}.json.gz'
            fresh = play(bank, bs, kind)
            if rerun:
                if sha(p) != saved['hashes'][key]:
                    raise RuntimeError('Audit hash changed: ' + key)
                assert_same(fresh, load_rows(p), key)
            else:
                save_rows(p, fresh)
            episodes += len(fresh); summaries[key] = aggregate(fresh); hashes[key] = sha(p)
        print(f'AUDIT {f}/s{s}: protocol and all controls complete', flush=True)
    gate = gate_from(summaries)
    passed = all(g['pass'] for g in gate.values())
    rec = {'code': code_id(), 'passed': passed, 'gate': gate, 'summaries': summaries, 'hashes': hashes,
           'gate_references': list(GATE_REFERENCES), 'gate_thresholds': CFG['gate'],
           'world': WorldRules.default().to_dict(), 'legacy_world': WorldRules.legacy().to_dict(),
           'scope': 'Feasibility against tested controls on validation SELECT draws only; not proof that all '
                    'uncoordinated policies are inferior. Cost per engaged is the efficiency endpoint.'}
    if rerun:
        if rec != saved:
            raise RuntimeError('Audit analysis changed')
        write(OUT / 'AUDIT_VERIFY.json', {'passed': True, 'gate_passed': passed, 'code': code_id(),
                                         'episodes': episodes})
    else:
        write(OUT / 'AUDIT.json', rec)
        (OUT / 'AUDIT.md').write_text(audit_markdown(rec), encoding='utf-8')
    print('AUDIT FULL REPLAY VERIFIED' if rerun else 'AUDIT COMPLETE', 'gate:', passed, flush=True)
    return passed


def audit_markdown(rec):
    lines = ['# Role network (corrected world): feasibility audit', '', rec['scope'], '',
             f"Means over seeds {min(CFG['seeds'])}-{max(CFG['seeds'])} of each fold, validation SELECT draws. "
             '`protocol@legacy` is the same protocol in '
             'the uncorrected aarf v0.2 world (diagnostic only, not a gate reference).', '',
             '| Fold | Rule | E1 | P1 | Depth | Cost | Cost/engaged | Collection commands | Handoffs | Exposure |',
             '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for f, g in rec['gate'].items():
        for k, m in g['means'].items():
            lines.append('| ' + f + ' | ' + k + ' | ' + ' | '.join(f'{m[x]:.4f}' for x in METRICS) + ' |')
        failed = [f'{ref}:{m}' for ref, d in g['checks'].items() for m, ok in d.items() if not ok]
        lines.append(f"\n**{f} feasibility gate: {'PASS' if g['pass'] else 'FAIL'}**" +
                     (f" (failed: {', '.join(failed)})" if failed else '') + '\n')
    lines += ['', 'If FAIL, the pipeline stops before cloning and PPO: the required advantage of coordination was not '
              'shown. Inspect the controls rather than relaxing the margins.']
    return '\n'.join(lines) + '\n'


def stress_rows(bank, bs, kind, name):
    return play(bank, bs, kind, rules=stress_rules(name))
