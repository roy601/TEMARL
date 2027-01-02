"""NON-DEPLOYABLE upper bound for request-class handlers (camlds_coordination_v3 is imported, never edited).

Every profile answers a request of class c with the single response that has the highest mean payoff-table score
over ALL 904 recorded commands of class c (all folds, labels read) = the best any class-based handler could do.
Local and coordinated rules get the same handler. The frozen v3 gate is applied to the two primary worlds.
If this bound fails the gate, no learned/calibrated class handler can pass it either.
"""
import json, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
V3 = HERE.parent / 'camlds_coordination_v3'
sys.path.insert(0, str(V3))
import world_v3 as W, services as SV, audit_v3 as AU  # noqa: E402


def class_map():
    import common
    e = W.make(AU.SPEC['worlds']['C2_direct'], common.RuleBank()); table = SV.request_table()
    seen, scores = set(), defaultdict(lambda: [0.] * 6)
    n = defaultdict(int)
    for s in common.CFG['scenarios']:
        for split in ('train', 'val', 'test'):
            for r in common.runs(s, split):
                if r['id'] in seen: continue
                seen.add(r['id'])
                for lab, c in zip(r['commands'], table[r['id']]):
                    n[c] += 1
                    for k in range(1, 6): scores[c][k] += e.scorer.response_score(lab, k)
    return {c: max(range(1, 6), key=lambda k: scores[c][k]) for c in scores}, {c: [round(x / n[c], 3) for x in v[1:]] for c, v in scores.items()}


def init(mapping):
    SV.handle = lambda cat, profile, klass: mapping[klass]
    SV.supports = lambda cat, profile, klass: True


def main():
    mapping, means = class_map()
    print('class -> response', mapping); print('mean score per response 1..5', means)
    worlds = ['C1_chain', 'C2_direct']
    AU.SPEC['worlds'] = {w: AU.SPEC['worlds'][w] for w in worlds}
    jobs = [(w, s, seed) for w in worlds for s in AU.SPEC['population']['scenarios'] for seed in AU.SPEC['population']['seeds']]
    raw = defaultdict(lambda: defaultdict(dict))
    with ProcessPoolExecutor(8, initializer=init, initargs=(mapping,)) as pool:
        for w, s, seed, out in pool.map(AU.job, jobs):
            for cond, v in out.items(): raw[w][cond][f'{s}|{seed}'] = v
    table, *_ = AU.aggregate(raw)
    g, verdicts = AU.gate(table)
    res = dict(mapping=mapping, mean_scores=means, gate=g, verdicts=verdicts,
               table={k: {m: v[m] for m in ('E1', 'P1', 'depth', 'cost', 'return', 'handoffs')} for k, v in table.items()})
    (HERE / 'CLASS_BOUND.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print('GATE', g['passed'], g['passing'], 'useful', g['useful_tradeoff'])
    for v in verdicts:
        print(v['world'], v['rule'], v['G1'], v['G2'], v['G3'], v['G4'], 'E1 %.3f P1 %.3f d %.3f c %.2f ret %.2f best %.2f' % (v['E1'], v['P1'], v['depth'], v['cost'], v['ret'], v['best_local_return']))
    for n in AU.SPEC['local_controls']:
        t = table[f'C2_direct|{n}|h=1|m=1']; print('local', n, 'E1 %.3f P1 %.3f ret %.2f' % (t['E1'], t['P1'] or 0, t['return']))


if __name__ == '__main__':
    main()
