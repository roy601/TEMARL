"""Independent reward ledger.

Rebuilds every tick's cost and team reward from the stored trace plus the replay specification, without using
the world's own reward, depth set or goal counters:
  cost   = sum_i price[executed_i] + sum_{resident collectors i} max(0, price[5] - price[executed_i])
  reward = -cost + sum_streams [engaged + 1*new_technique - 5*exposure + 1*(engaged and transferred) - 5*goal_loss]
new_technique is recomputed from the spec's command labels; goal loss from the spec's target/goal flags; engagement
and exposure from the spec's random draws and the response score. Any disagreement raises.

Also validates the earlier scratch cost-reweighting analysis (cost weight 1.0 vs 0.5) by recomputing
R(w) = sum_t reward_t + (1 - w) * cost_t from this ledger.
Usage: python ledger.py [--workers N]   (read-only over camlds_diagnostic/results)
"""
import argparse, gzip, hashlib, itertools, json, sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
DIAG = HERE.parent / 'camlds_diagnostic'
for p in (DIAG, HERE.parent / 'role_network_full', HERE.parent / 'role_network_ack'):
    sys.path.insert(0, str(p))
OUT = HERE / 'results' / 'stage1'
PARTS = ('engaged', 'new_technique', 'exposure', 'chain', 'goal_loss', 'cost')


def constants():
    import common
    cfg = common.C.cells.config()[0]; v1 = common.C.cells.config()[1]
    c = dict(depth_bonus=float(cfg.depth_bonus), exposure_penalty=float(cfg.exposure_penalty), chain=float(v1.chain_bonus),
             goal_loss=float(common.C.CFG['goal_loss_penalty']), efficacy=float(cfg.efficacy), beta=float(cfg.beta),
             goal_steps=int(cfg.goal_steps), reward=cfg.reward)
    if c['reward'] != 'proposal' or c['goal_steps'] != 1:
        raise RuntimeError('Ledger written for reward=proposal, goal_steps=1')
    return c


def decompose(row, specs, prices, const, scorer, rules, physics=True):
    """Return per-part totals for one episode; raises on any disagreement with the stored trace."""
    by = {s.run_id: s for s in specs}
    if row.get('runs') and list(row['runs']) != [s.run_id for s in specs]:
        raise RuntimeError('row/spec order differs')
    depth = {k: set() for k in by}
    burned = {k: False for k in by}
    prev, parts = None, Counter()
    E = __import__('common').E
    for t in row['trace_steps']:
        ex = t['executed']
        resident = set()
        if prev is not None:
            resident = {st['owner'] for st in prev if st['stage'] == 2 and not st['burned'] and not st['done']}
        cost = sum(prices[d] for d in ex) + sum(max(0., prices[5] - prices[ex[i]]) for i in resident)
        if abs(cost - t['cost']) > 1e-9:
            raise RuntimeError(f"cost mismatch tick {t['tick']}: {cost} vs {t['cost']}")
        r = -cost
        for ev in t['streams']:
            spec = by[ev['run']]; i = ev['index']; lab = spec.commands[i]; rn = ev['rn']; eng = bool(ev['engaged'])
            if physics:
                was_burned = burned[ev['run']] or rn['dead_end_exposed']
                ag = ev['agent']; d = ex[ag] if ag is not None else 0
                if ev['stage'] == 2 and rules.collection == 'full_image':
                    sc = max(scorer.response_score(lab, j) for j in range(1, 6))
                else:
                    actual = 1 if d in (2, 5) and not t['ready'][ag] else d
                    sc = scorer.response_score(lab, actual) if ag is not None else 0.
                rho = const['efficacy'] * sc
                u = spec.u[:, i]
                eng_re = ag is not None and not was_burned and u[E.U_ENGAGE] < rho
                exp_re = eng_re and u[E.U_BURN] < const['beta'] * (1 - rho)
                fail_re = (rules.failed_exposure and ev['virtual'] and not eng_re and not was_burned and
                           u[E.U_BURN] < min(1., const['beta'] * rules.failed_scale * (1 - rho)))
                if (eng_re, exp_re, fail_re) != (eng, bool(ev['exposed']), bool(rn['failed_exposed'])):
                    raise RuntimeError(f"physics mismatch {ev['run']} cmd {i}")
                if rn['response'] != d:
                    raise RuntimeError('recorded response differs from executed action')
            new = eng and bool(set(lab) - depth[ev['run']])
            if eng:
                depth[ev['run']] |= set(lab)
            exposure = bool(ev['exposed'] or rn['failed_exposed'] or rn['dead_end_exposed'])
            lost_re = (not eng) and (not ev['virtual']) and int(spec.positions[i]) == spec.target \
                and bool(spec.goal_cmd[i]) and bool(spec.p1)
            if lost_re != bool(ev['lost']):
                raise RuntimeError(f"goal-loss mismatch {ev['run']} cmd {i}")
            chain = eng and bool(ev['transferred'])
            parts['engaged'] += eng; parts['new_technique'] += new; parts['exposure'] += exposure
            parts['chain'] += chain; parts['goal_loss'] += lost_re
            r += eng + const['depth_bonus'] * new - const['exposure_penalty'] * exposure + const['chain'] * chain \
                - const['goal_loss'] * lost_re
            if exposure:
                burned[ev['run']] = True
        if abs(r - t['reward']) > 1e-9:
            raise RuntimeError(f"reward mismatch tick {t['tick']}: {r} vs {t['reward']}")
        parts['cost'] += cost; parts['reward'] += t['reward']; parts['ticks'] += 1
        prev = t['state_after']
    # depth metric: distinct labels engaged per stream, recomputed
    for s in row['streams']:
        if len(depth[s['run']]) != s['depth']:
            raise RuntimeError('depth metric mismatch')
    return dict(parts)


def job(args):
    s, seed = args
    import common
    from ack_world import WorldRules
    import world
    common.C.setup()
    const = constants()
    e = world.Network(common.RuleBank())
    prices = [float(x) for x in e.costs]; scorer = e.scorer; rules = WorldRules.default()
    specs = [b[0] for b in common.bundles(s, seed)]
    out = defaultdict(list)
    def check(rows, label):
        if len(rows) != len(specs):
            raise RuntimeError('episode count differs')
        for row, sp in zip(rows, specs):
            sha = hashlib.sha256(b''.join(x.u.tobytes() for x in sp)).hexdigest()
            if row.get('draws_sha256') and row['draws_sha256'] != sha:
                raise RuntimeError('draws differ')
            out[label].append(decompose(row, sp, prices, const, scorer, rules))
    audit = common.load_rows(common.OUT / 'audit' / ('S' + s) / f's{seed}.json.gz')
    for rule, rows in audit.items():
        check(rows, 'rule:' + rule)
    for arch in common.ARCHS:
        for learner in common.CFG['learners']:
            d = common.cell_dir((s, seed, arch, learner))
            for cp in ('initial', 'final', 'selected'):
                check(common.load_rows(d / f'{cp}_primary.json.gz'), f'learned:{learner}:{cp}')
    return s, seed, {k: v for k, v in out.items()}


def main():
    global OUT
    ap = argparse.ArgumentParser(); ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--out', default=str(OUT))
    args = ap.parse_args()
    OUT = Path(args.out)
    OUT.mkdir(parents=True, exist_ok=True)
    import common
    common.C.setup()
    res = defaultdict(lambda: defaultdict(list))
    episodes = 0
    with ProcessPoolExecutor(args.workers) as pool:
        for s, seed, out in pool.map(job, list(itertools.product(common.CFG['scenarios'], common.CFG['seeds']))):
            for label, eps in out.items():
                res[label][s] += eps; episodes += len(eps)

    def macro(label, f):
        return float(np.mean([np.mean([f(p) for p in res[label][s]]) for s in sorted(res[label])]))
    table = {}
    for label in sorted(res):
        table[label] = {k: macro(label, lambda p, k=k: p.get(k, 0)) for k in PARTS + ('reward',)}
        table[label]['R_cost_1.0'] = table[label]['reward']
        table[label]['R_cost_0.5'] = macro(label, lambda p: p.get('reward', 0) + 0.5 * p.get('cost', 0))
        table[label]['non_cost_part'] = table[label]['reward'] + table[label]['cost']
    # earlier scratch claims (selected learners, saved rules), macro over 7 scenarios
    earlier = {'learned:MAPPO_CF:selected': (-1.57, 0.95), 'learned:independent_IPPO:selected': (-0.86, 0.84),
               'rule:fixed_4': (-5.47, -0.97), 'rule:protocol': (-16.50, -10.09)}
    checks = []
    for label, (r1, r05) in earlier.items():
        g1, g05 = table[label]['R_cost_1.0'], table[label]['R_cost_0.5']
        checks.append(dict(population=label, earlier_R1=r1, ledger_R1=round(g1, 3), earlier_R05=r05, ledger_R05=round(g05, 3),
                           agrees=abs(g1 - r1) < 0.006 and abs(g05 - r05) < 0.006))
    json.dump(dict(episodes=episodes, reconciled='every tick: cost, reward, engagement/exposure draws, goal loss, depth',
                   constants=constants(), table=table, earlier_half_cost_checks=checks), open(OUT / 'LEDGER.json', 'w'), indent=1)
    lines = ['# Stage 1: independent reward ledger', '',
             f'Episodes reconciled tick by tick: {episodes} (saved rule audit rows + initial/final/selected learner rows).',
             'Every tick: recomputed cost, team reward, engagement, engaged exposure, failed-decoy exposure, goal loss and',
             'depth agree exactly with the stored trace. Values below: macro mean per bundle over 7 scenarios.', '',
             '| Population | engaged | new tech | exposures | chain | goal losses | cost | return R(1.0) | R(0.5) |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for label, v in table.items():
        lines.append(f"| {label} | {v['engaged']:.2f} | {v['new_technique']:.2f} | {v['exposure']:.2f} | {v['chain']:.2f} | "
                     f"{v['goal_loss']:.2f} | {v['cost']:.2f} | {v['R_cost_1.0']:.2f} | {v['R_cost_0.5']:.2f} |")
    lines += ['', '## Earlier scratch half-cost numbers re-derived from this ledger', '',
              '| Population | earlier R(1.0) | ledger R(1.0) | earlier R(0.5) | ledger R(0.5) | agrees |', '|---|---:|---:|---:|---:|---|']
    for c in checks:
        lines.append(f"| {c['population']} | {c['earlier_R1']} | {c['ledger_R1']} | {c['earlier_R05']} | {c['ledger_R05']} | {'yes' if c['agrees'] else '**NO**'} |")
    (OUT / 'LEDGER.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'{episodes} episodes reconciled'); [print(c) for c in checks]


if __name__ == '__main__':
    main()
