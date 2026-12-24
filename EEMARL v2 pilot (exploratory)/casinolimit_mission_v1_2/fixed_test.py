"""Independent test read-out: every mixture is chosen on the VALIDATION attackers (hull at 0.75B and B, B from
validation best_fixed) and applied unchanged to the TEST attackers. Paired bootstrap over test (fold, bundle).
  python fixed_test.py   -> results/TEST_FIXED.md   (needs rows.jsonl and rows_test.jsonl)"""
import frontier as F

def main():
    val, test = F.load_rows('val'), F.load_rows('test')
    tk = {r['key']: r for r in test}
    L = ['# Test attackers, rules fixed on validation (independent read-out)\n',
         'Mixtures (thresholds and weights) and budget B chosen on validation; applied unchanged to test. '
         'oracle / oracle_ever are REFERENCES. Intervals: paired bootstrap over the 60 test (fold, bundle) units.\n',
         '| setting | budget | rule | val P1 | test P1 | test E1 | test depth | test cost/bundle | test − best_fixed | test − random |',
         '|---|---|---|---|---|---|---|---|---|---|']
    for setting in F.SETTINGS:
        bf_v, nl_v = F.single(val, setting, 'best_fixed'), F.single(val, setting, 'null_policy')
        bf_t = tk[bf_v['key']]
        B = bf_v['metrics']['cost_per_bundle']
        L.append(f"| {setting} | — | best_fixed | {bf_v['metrics']['P1']:.3f} | {bf_t['metrics']['P1']:.3f} | {bf_t['metrics']['E1']:.2f} | {bf_t['metrics']['depth']:.2f} | {bf_t['metrics']['cost_per_bundle']:.1f} | — | — |")
        for f in (0.75, 1.0):
            arg_t = {}
            for sig in F.SIGNALS:
                _, pts = F.frontier_of(val, setting, 'independent', 0, sig, nl_v)
                v, arg = F.hull_at(pts, f * B)
                arg_t[sig] = (v, [(w, tk[r['key']]) for w, r in arg])
            for sig in F.SIGNALS:
                v, a = arg_t[sig]
                keys = sorted(a[0][1]['bundles'])
                p = F.mix_p1(a, keys)
                d1 = F.boot_mix(a, [(1.0, bf_t)])
                d2 = F.boot_mix(a, arg_t['random'][1]) if sig != 'random' else None
                L.append(f"| {setting} | {f}B | {sig} | {v:.3f} | {p:.3f} | {F.mix_metric(a,'E1'):.2f} | {F.mix_metric(a,'depth'):.2f} | {F.mix_metric(a,'cost_per_bundle'):.1f} | "
                         f"{d1[0]:+.3f} [{d1[1]:+.3f}, {d1[2]:+.3f}] | " + ('—' if d2 is None else f"{d2[0]:+.3f} [{d2[1]:+.3f}, {d2[2]:+.3f}]") + ' |')
        a_c = F.hull_at(F.frontier_of(val, setting, 'centralized', 0, 'seq', nl_v)[1], B)[1]
        a_i = F.hull_at(F.frontier_of(val, setting, 'independent', 0, 'seq', nl_v)[1], B)[1]
        d = F.boot_mix([(w, tk[r['key']]) for w, r in a_c], [(w, tk[r['key']]) for w, r in a_i])
        L.append(f"| {setting} | B | centralized − independent (seq) | | {d[0]:+.3f} [{d[1]:+.3f}, {d[2]:+.3f}] | | | | | |")
    (F.OUT / 'TEST_FIXED.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('wrote', F.OUT / 'TEST_FIXED.md')

if __name__ == '__main__':
    main()
