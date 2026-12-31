"""Results for the thesis checklist, from verified files only: mean +- std over seeds, paired contrasts with
P(better) / interval / Holm, learning curves, ablations, stress tests, what the corrections changed, failure
causes with examples, an explainability analysis, compute, parameter counts, inference time and the stack.
Figures need matplotlib; without it every number is still written (summary.json) and the figures are skipped.
"""
import gzip
import json
import os
import platform
import time
from pathlib import Path
import numpy as np
import torch

from rn_common import A, H, CFG, OUT, E, PREVIEW, encoder, bundles, sha, write, pairs, plan, dest, code_id
from rn_stats import decide, mean_std, METRICS, BETTER
import rn_rules as RR

ARMS = CFG['arms']
PRIMARY = CFG['primary_arm']
SHOW = ('E1', 'P1', 'depth', 'cost_per_engaged', 'cost', 'exposure', 'joint_protection', 'handoffs',
        'collection_commands', 'dead_ends', 'failed_exposures')
CONTRASTS = [  # (label, arm or rule, comparator, kind of comparator); decided by the draft rule, frozen by the owner
    ('C1 primary: EEMARL (MAPPO with CF credit) vs matched protocol', PRIMARY, 'protocol', 'rule'),
    ('C2: EEMARL vs best simple rule (local_greedy, named in advance)', PRIMARY, 'local_greedy', 'rule'),
    ('C3: EEMARL vs strict independent learners (v1_IPPO)', PRIMARY, 'v1_IPPO', 'arm'),
    ('C4: central critic, same credit (v1_MAPPO_CF vs v1_IPPO_CF)', PRIMARY, 'v1_IPPO_CF', 'arm'),
    ('C5: credit rule, local critic (v1_IPPO_CF vs v1_IPPO)', 'v1_IPPO_CF', 'v1_IPPO', 'arm'),
    ('C6: credit rule, central critic (v1_MAPPO_CF vs v1_MAPPO)', PRIMARY, 'v1_MAPPO', 'arm'),
    ('C7: PPO vs its own clone start (selected vs update 0)', PRIMARY, 'initial', 'control'),
]


def load_verified():
    proof = json.loads((OUT / 'VERIFY.json').read_text())
    if not proof['passed'] or not proof['full_replay'] or proof['code'] != code_id():
        raise RuntimeError('Full verification required before the summary')
    cells = {}
    for a, f, s in plan():
        p = dest(a, f, s) / 'result.json'
        if sha(p) != proof['result_hashes'][f'{a}/{f}/s{s}']:
            raise RuntimeError('Result changed since verification: ' + str(p))
        cells[(a, f, s)] = json.loads(p.read_text())
    if sha(OUT / 'MATCHED_RULES.json') != proof['matched_sha256']:
        raise RuntimeError('Matched rules changed since verification')
    rules = json.loads((OUT / 'MATCHED_RULES.json').read_text())['controls']
    return proof, cells, rules


def per_unit(cells, rules):
    """{name: {fold: {seed: summary}}} for arms (selected), their controls, ablations, stress, and every rule."""
    per = {}
    for (a, f, s), r in cells.items():
        per.setdefault(a, {}).setdefault(f, {})[s] = r['summary']
        for label in ('initial', 'final'):
            per.setdefault(f'{a}:{label}', {}).setdefault(f, {})[s] = r['controls'][label]['summary']
        for name, v in r['evaluations'].items():
            if name != 'rows':
                per.setdefault(f'{a}:{name}', {}).setdefault(f, {})[s] = v
    for key, v in rules.items():
        f, s, kind = key.split('/')
        per.setdefault(kind, {}).setdefault(f, {})[int(s[1:])] = v['summary']
    return per


def fmt(m, v):
    if v is None:
        return 'n/a'
    return f'{v:.3f}'


def table_levels(per, names, metrics=SHOW):
    lines = ['| Policy | ' + ' | '.join(metrics) + ' |', '|---|' + '---:|' * len(metrics)]
    for n in names:
        if n not in per:
            continue
        cells = []
        for m in metrics:
            if any(v.get(m) is None for s in per[n].values() for v in s.values()):
                cells.append('n/a'); continue
            (mu, sd), _ = mean_std(per[n], m)
            cells.append(f'{mu:.3f} ± {sd:.3f}')
        lines.append(f'| {n} | ' + ' | '.join(cells) + ' |')
    return lines


def table_by_fold(per, names, m):
    folds = CFG['folds']
    lines = [f'| Policy | ' + ' | '.join(f'{f} {m}' for f in folds) + ' |', '|---|' + '---:|' * len(folds)]
    for n in names:
        if n not in per:
            continue
        _, by = mean_std(per[n], m)
        lines.append(f'| {n} | ' + ' | '.join(f'{by[f][0]:.3f} ± {by[f][1]:.3f}' for f in folds) + ' |')
    return lines


def contrast_section(per):
    out = {}; lines = []
    for label, x, comp, kind in CONTRASTS:
        a = per[f'{x}:initial'] if kind == 'control' else per[comp]
        res, ok = decide(per[x], a)
        out[label] = dict(arm=x, comparator=comp, passed_all=ok, endpoints=res)
        lines += ['', f'### {label}', '', f'All four endpoints pass the draft rule: **{"YES" if ok else "NO"}**', '',
                  '| Endpoint | difference (arm - comparator) [95% CI] | P(better) [95% CI] (wins/ties/n) | Holm p | folds better | passes |',
                  '|---|---|---|---:|---:|---|']
        for m in METRICS:
            d = res[m]
            if 'contrast' not in d:
                lines.append(f'| {m} | no data | | | | no |'); continue
            c, pb = d['contrast'], d['prob_better']
            ci = f"[{c['low']:+.3f}, {c['high']:+.3f}]" if c['low'] is not None else '[n/a]'
            lines.append(f"| {m} | {c['mean']:+.3f} {ci} | {pb['p']:.2f} [{pb['low']:.2f}, {pb['high']:.2f}] "
                         f"({pb['wins']}/{pb['ties']}/{pb['n']}) | {d['holm_p']:.4f} | {d['folds_better']}/{c['folds']} | "
                         f"{'yes' if d['passed'] else 'no (' + ', '.join(k for k, v in d['checks'].items() if not v) + ')'} |"
                         if d['holm_p'] is not None else f"| {m} | {c['mean']:+.3f} | | n/a | | no |")
    return out, lines


def curves(cells):
    """Selection-draw learning curves: {arm: {fold: {update: [values over seeds]}}} for E1, P1, cost/engaged."""
    out = {}
    for (a, f, s), r in cells.items():
        for pt in r['curve']:
            for m in ('E1', 'P1', 'depth', 'cost_per_engaged'):
                out.setdefault(m, {}).setdefault(a, {}).setdefault(f, {}).setdefault(pt['update'], []).append(pt[m])
    return out


def plot_curves(cv, path):
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError:
        return 'matplotlib missing: figure skipped (data in summary.json)'
    metrics = ('E1', 'P1', 'cost_per_engaged')
    fig, axes = plt.subplots(len(metrics), len(CFG['folds']), figsize=(4.2 * len(CFG['folds']), 3.2 * len(metrics)),
                             squeeze=False)
    for i, m in enumerate(metrics):
        for j, f in enumerate(CFG['folds']):
            ax = axes[i][j]
            for a in ARMS:
                pts = sorted(cv[m][a][f].items())
                xs = [u for u, _ in pts]; mu = np.array([np.mean(v) for _, v in pts]); sd = np.array([np.std(v, ddof=1) for _, v in pts])
                ax.plot(xs, mu, label=a, lw=1.6); ax.fill_between(xs, mu - sd, mu + sd, alpha=.15)
            ax.set_title(f'{f}: {m} (selection draws)', fontsize=9); ax.set_xlabel('PPO update', fontsize=8)
            ax.tick_params(labelsize=7)
            if i == 0 and j == 0:
                ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)
    return str(path.name)


def failure_analysis(cells, arm=PRIMARY, root=OUT):
    """Why each protection-eligible attack stream was protected or lost (report draws of every cell of `arm`)."""
    causes = {}; examples = {'lost': [], 'protected': []}
    for (a, f, s), r in sorted(cells.items()):
        if a != arm:
            continue
        rows = json.loads(gzip.decompress((dest(a, f, s, root) / 'rows.json.gz').read_bytes()))
        for bi, row in enumerate(rows):
            events = [ev for t in row['trace_steps'] for ev in t['streams']]
            for st in row['streams']:
                if not st['eligible']:
                    continue
                evs = [ev for ev in events if ev['run'] == st['run']]
                goal = [ev for ev in evs if ev['rn']['goal_command'] and ev['rn']['at_target']]
                if st['protected']:
                    held = sum(ev['virtual'] for ev in goal); eng = sum(ev['engaged'] and not ev['virtual'] for ev in goal)
                    key = ('protected: every goal command ran inside a decoy' if goal and held == len(goal) else
                           'protected: goal commands engaged at production' if goal and held == 0 else
                           'protected: mixed decoy and production engagement' if goal else
                           'protected: no goal command reached the target zone')
                else:
                    lost = next(ev for ev in evs if ev['lost'])
                    if lost['rn']['burned_before']:
                        first = next((ev for ev in evs if ev['exposed'] or ev['rn']['failed_exposed'] or ev['rn']['dead_end_exposed']), None)
                        why = ('a failed command inside a decoy' if first and first['rn']['failed_exposed'] else
                               'a dead-end bait' if first and first['rn']['dead_end_exposed'] else
                               'an engaged command (beta x (1 - rho))' if first else 'unknown')
                        key = f'lost: deception exposed earlier by {why}'
                    elif lost['agent'] is None:
                        key = 'lost: goal command in a zone without a honeypot'
                    elif lost['rn']['response'] == 0:
                        key = 'lost: no response at the target honeypot'
                    elif lost['rn']['response'] in (2, 5) and not lost['rn']['ready']:
                        key = 'lost: high response still preparing (cold)'
                    else:
                        key = 'lost: response served but the command was not engaged'
                causes[key] = causes.get(key, 0) + 1
                bucket = 'protected' if st['protected'] else 'lost'
                if len(examples[bucket]) < 3:
                    examples[bucket].append(dict(cell=f'{a}/{f}/s{s}', bundle=bi, run=st['run'], cause=key,
                        timeline=[(ev['index'], ev['agent'], ev['stage'], ev['rn']['response'],
                                   'E' if ev['engaged'] else '-', 'X' if ev['exposed'] or ev['rn']['failed_exposed']
                                   or ev['rn']['dead_end_exposed'] else '', 'B' if ev['rn']['bait_taken'] else '',
                                   'T' if ev['transferred'] else '', 'G' if ev['rn']['goal_command'] and ev['rn']['at_target'] else '',
                                   'L' if ev['lost'] else '') for ev in evs]))
    return causes, examples


GROUPS = {'own-zone techniques': (E.O_TECH, E.O_TECH + E.NT), 'attacker sighted': (E.O_SIGHTED, E.O_SIGHTED + 1),
          'incoming warning': (E.O_WIRED, E.O_WIRED + 1), 'holds a trap': (E.O_MYCOMP, E.O_MYCOMP + 1),
          'hosts collection': (E.O_LOAD, E.O_LOAD + 1), 'own last response': (E.O_MYDECOY, E.O_MYDECOY + E.N_ACTIONS),
          'own engagement': (E.O_MYENGAGED, E.O_MYENGAGED + 1), 'time step': (E.O_STEP, E.O_STEP + 1)}


def explain(cells, device='cpu', arm=PRIMARY, max_cells=None, root=OUT):
    """Occlusion importance of input groups for the selected actors (report draws) and one decision timeline per
    fold with action probabilities and the GMU history weight."""
    from rn_learning import Learners, checked_load
    from rn_world import Bank, Network, LOCAL
    imp = {g: [0., 0., 0] for g in list(GROUPS) + ['history embedding', 'history reliability']}
    timelines = {}
    keys = [k for k in sorted(cells) if k[0] == arm][:max_cells]
    for a, f, s in keys:
        model, _ = encoder(f, s); bank = Bank(model)
        net = Learners(a, s, device, model); net.load(checked_load(dest(a, f, s, root) / 'actor.pt')['networks'])
        xs = []; e = Network(bank); report = bundles(f, s, CFG['report_repeats'], True)
        for bi, b in enumerate(report):
            e.reset(b); tl = []
            while not e.done:
                x = e.local(); xs.append(x)
                if f not in timelines:
                    p, g = net.probabilities(x[None]); tl.append(dict(tick=e.tick, probs=p.tolist(), history_weight=(1 - g).tolist()))
                act, _ = net.actions(x[None], greedy=True); e.step(act[0])
                if f not in timelines:
                    tl[-1]['executed'] = e.trace[-1]['executed']
                    tl[-1]['events'] = [dict(run=ev['run'], agent=ev['agent'], engaged=ev['engaged'], transferred=ev['transferred'],
                                             exposed=ev['exposed'] or ev['rn']['failed_exposed'] or ev['rn']['dead_end_exposed'],
                                             lost=ev['lost'], virtual=ev['virtual']) for ev in e.trace[-1]['streams']]
            if f not in timelines and (e.handoffs_done > 0 or bi == len(report) - 1):
                timelines[f] = dict(cell=f'{a}/{f}/s{s}', bundle=bi, steps=tl)
        X = torch.as_tensor(np.concatenate(xs), dtype=torch.float32, device=device)
        with torch.no_grad():
            base = net.actors[0](X[:, :LOCAL], X[:, LOCAL:LOCAL + H], recent=X[:, -1]).softmax(-1)
            choice = base.argmax(-1)
            spans = dict(GROUPS); spans['history embedding'] = (LOCAL, LOCAL + H); spans['history reliability'] = (LOCAL + H, LOCAL + H + 1)
            for g, (lo, hi) in spans.items():
                Z = X.clone(); Z[:, lo:hi] = 0 if g != 'history reliability' else 1.
                p = net.actors[0](Z[:, :LOCAL], Z[:, LOCAL:LOCAL + H], recent=Z[:, -1]).softmax(-1)
                imp[g][0] += float((base.gather(1, choice[:, None]) - p.gather(1, choice[:, None])).abs().sum())
                imp[g][1] += float((p.argmax(-1) != choice).sum()); imp[g][2] += len(X)
    importance = {g: dict(mean_abs_change_chosen_probability=v[0] / max(1, v[2]), greedy_action_changed=v[1] / max(1, v[2]),
                          decisions=v[2]) for g, v in imp.items()}
    return importance, timelines


def plot_timeline(tl, path):
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError:
        return 'matplotlib missing: figure skipped (data in summary.json)'
    names = ['ordinary', 'low_network', 'high_environment', 'lure_credential', 'lure_file', 'high_persona']
    steps = tl['steps']; ticks = [s['tick'] for s in steps]
    fig, axes = plt.subplots(A, 1, figsize=(10, 2.0 * A), sharex=True)
    zones = ['DMZ', 'LAN', 'User', 'Admin']
    for i in range(A):
        ax = axes[i]; probs = np.array([s['probs'][i] for s in steps])
        ax.stackplot(ticks, probs.T, labels=names, alpha=.85)
        ax.plot(ticks, [s['history_weight'][i] for s in steps], color='k', lw=1, ls='--', label='history weight (1-g)')
        for s in steps:
            for ev in s['events']:
                if ev['agent'] == i:
                    mark = 'v' if ev['exposed'] else ('*' if ev['transferred'] else ('o' if ev['engaged'] else 'x'))
                    ax.plot(s['tick'], 1.04, mark, color='crimson' if ev['lost'] or ev['exposed'] else 'navy', ms=5, clip_on=False)
        ax.set_ylim(0, 1.08); ax.set_ylabel(zones[i], fontsize=8); ax.tick_params(labelsize=7)
        if i == 0:
            ax.legend(fontsize=6, ncol=4, loc='lower left')
    axes[-1].set_xlabel('tick (o engaged, x missed, * arrived by handoff, v exposed; red = exposure or goal lost)', fontsize=8)
    fig.suptitle(f"Selected EEMARL actor, {tl['cell']}, report bundle {tl['bundle']}: action probabilities", fontsize=9)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)
    return str(path.name)


def timing(devices=('cpu', 'cuda'), reps=2000):
    """Inference time per decision tick (4 honeypots) and parameter counts, on this machine."""
    from rn_learning import Learners, checked_load
    from rn_world import Bank, Network, D, LOCAL
    a, f, s = next(k for k in plan() if k[0] == PRIMARY)
    model, rec = encoder(f, s); res = {'cell': f'{a}/{f}/s{s}', 'devices': {}}
    nets = {arm: Learners(arm, s, 'cpu', model) for arm in ARMS}
    res['parameters'] = {'actor (GMU, shared by the four honeypots)': sum(p.numel() for p in nets[PRIMARY].actors.parameters()),
                         'central critic (MAPPO arms)': sum(p.numel() for p in nets['v1_MAPPO'].critics.parameters()),
                         'local critic (IPPO arms)': sum(p.numel() for p in nets['v1_IPPO'].critics.parameters()),
                         'history encoder (frozen, allpos Transformer)': int(sum(p.numel() for p in model.parameters()))}
    bank = Bank(model); e = Network(bank); xs = []
    for b in bundles(f, s, 1, True)[:3]:
        e.reset(b)
        while not e.done:
            xs.append(e.local()); e.step(np.zeros(A, np.int64))
    for device in devices:
        if device == 'cuda' and not torch.cuda.is_available():
            res['devices'][device] = 'unavailable'; continue
        net = Learners(PRIMARY, s, device, model); net.load(checked_load(dest(a, f, s) / 'actor.pt')['networks'])
        x = xs[0][None]
        for _ in range(50):
            net.actions(x, greedy=True)
        if device == 'cuda':
            torch.cuda.synchronize()
        t = []
        for _ in range(reps):
            t0 = time.perf_counter(); net.actions(x, greedy=True)
            if device == 'cuda':
                torch.cuda.synchronize()
            t.append(time.perf_counter() - t0)
        e2 = Network(Bank(model)); e2.reset(bundles(f, s, 1, True)[0]); full = []
        while not e2.done:
            t0 = time.perf_counter(); obs = e2.local(); act, _ = net.actions(obs[None], greedy=True); e2.step(act[0])
            full.append(time.perf_counter() - t0)
        W = __import__('rn_common').cells.data.W
        xw = torch.zeros(1, W, E.NT); mw = torch.ones(1, W); hist = []
        with torch.no_grad():
            for _ in range(200):
                t0 = time.perf_counter(); model.history(xw, mw); hist.append(time.perf_counter() - t0)
        res['devices'][device] = {'actor_forward_ms_median': 1e3 * float(np.median(t)),
            'actor_forward_ms_p95': 1e3 * float(np.percentile(t, 95)),
            'decision_tick_ms_median (observation + encoder history + actor + world step)': 1e3 * float(np.median(full)),
            'encoder_history_ms_median (CPU, one window)': 1e3 * float(np.median(hist)), 'reps': reps}
    res['machine'] = dict(platform=platform.platform(), processor=platform.processor(), cpu_count=os.cpu_count(),
                          python=platform.python_version(), torch=str(torch.__version__), cuda=torch.version.cuda,
                          gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None)
    write(OUT / 'TIMING.json', res)
    return res


def summary(device='cpu', explain_cells=None):
    proof, cells, rules = load_verified()
    per = per_unit(cells, rules)
    audit = json.loads((OUT / 'AUDIT.json').read_text())
    figs = OUT / 'figures'; figs.mkdir(exist_ok=True)
    cv = curves(cells)
    contrasts, clines = contrast_section(per)
    causes, examples = failure_analysis(cells)
    importance, timelines = explain(cells, device, max_cells=explain_cells)
    fig_notes = {'learning_curves': plot_curves(cv, figs / 'learning_curves.png')}
    for f, tl in timelines.items():
        fig_notes[f'timeline_{f}'] = plot_timeline(tl, figs / f'timeline_{f}.png')
    timing_rec = json.loads((OUT / 'TIMING.json').read_text()) if (OUT / 'TIMING.json').exists() else None
    gate_failed = not audit['passed']
    n_units = len(CFG['folds']) * len(CFG['seeds'])
    seeds = f"{min(CFG['seeds'])}-{max(CFG['seeds'])}"
    L = ['# Role network (corrected world): full CAM-LDS run' + (' — DEVELOPMENT PREVIEW, not results' if PREVIEW else ''), '',
         ('**EXPLORATORY: the coordination feasibility gate FAILED (AUDIT.md); this run went past it on the study '
          "owner's decision (--ignore-gate).**" if gate_failed else 'The coordination feasibility gate passed (AUDIT.md).'), '',
         f'Validation attacks of each fold (the same attacks as development) with new draws from seeds {seeds}: '
         f"a re-confirmation on new draws, not a test on unseen attacks. {len(CFG['folds'])} folds x {len(CFG['seeds'])} seeds = "
         f'{n_units} paired units. '
         'v1 IPPO is parameter-shared with a local critic. "EEMARL" here = v1_MAPPO_CF, MAPPO with counterfactual '
         'credit. Cost per engaged command is the efficiency endpoint (lower is better).', '',
         f'## Levels: mean ± std over the {n_units} (fold, seed) units, report draws', '']
    L += table_levels(per, ARMS + [f'{a}:initial' for a in ARMS] + list(RR.RULES))
    L += ['', '## Per fold (E1 and P1)', ''] + table_by_fold(per, ARMS + ['protocol', 'local_greedy', 'no_handoffs'], 'E1')
    L += [''] + table_by_fold(per, ARMS + ['protocol', 'local_greedy', 'no_handoffs'], 'P1')
    L += ['', '## Paired contrasts (draft rule: P(better) ≥ 0.75, Holm p < 0.05, every fold better, guards)'] + clines
    L += ['', '## Ablations of the selected learners (same report draws)', '']
    L += table_levels(per, [f'{a}:{k}' for a in ARMS for k in ('muted', 'no_handoffs')] + ARMS,
                      ('E1', 'P1', 'depth', 'cost_per_engaged', 'handoffs', 'collection_commands'))
    L += ['', '## Robustness: evaluation-only stress worlds (CAGE 4 style; no retraining)', '',
          'stealthy_attacker: production commands seen with probability 0.5; better_decoy_detection: beta x 2; '
          'slow_deployment: two preparation ticks; lenient_identification: failed decoy commands exposed at beta/2; '
          'full_image_collection: the uncorrected v0.2 collection payload.', '']
    L += table_levels(per, [f'{a}:stress_{n}' for n in CFG['stress'] for a in (PRIMARY, 'v1_IPPO')] +
                      [f'{k}@{n}' for n in CFG['stress'] for k in ('protocol', 'local_greedy')],
                      ('E1', 'P1', 'depth', 'cost_per_engaged', 'exposure'))
    L += ['', '## What the corrections changed (rules, validation SELECT draws, AUDIT.json)', '',
          '| Fold | Rule | E1 | P1 | depth | cost/engaged | handoffs | exposure |', '|---|---|---:|---:|---:|---:|---:|---:|']
    for f, g in audit['gate'].items():
        for k in ('protocol', 'protocol@legacy', 'protocol@no_F1', 'protocol@no_F2', 'protocol@no_F3', 'no_handoffs',
                  'no_handoffs@legacy', 'local_greedy', 'local_greedy@legacy'):
            m = g['means'][k]
            L.append(f"| {f} | {k} | {m['E1']:.3f} | {m['P1']:.3f} | {m['depth']:.3f} | {m['cost_per_engaged']:.3f} | "
                     f"{m['handoffs']:.3f} | {m['exposure']:.3f} |")
    L += ['', '## Why attack streams were protected or lost (EEMARL, all report draws)', '',
          '| Outcome and cause | Streams |', '|---|---:|']
    L += [f'| {k} | {v} |' for k, v in sorted(causes.items(), key=lambda kv: -kv[1])]
    L += ['', 'Examples (index, honeypot, stage, response, engaged, exposed, bait, handoff, goal, lost):', '']
    for b in ('protected', 'lost'):
        for ex in examples[b]:
            L.append(f"- {b} — {ex['cell']} bundle {ex['bundle']} {ex['run']}: {ex['cause']}")
            L.append('  `' + ' '.join(f"{t[0]}:{t[1]}/{t[2]}/r{t[3]}{''.join(t[4:])}" for t in ex['timeline']) + '`')
    L += ['', '## Explainability: occlusion of input groups (selected EEMARL actors, report draws)', '',
          'Each group is removed (set to zero; the history reliability factor is set to 1) for every recorded decision.', '',
          '| Input group removed | mean absolute change of p(chosen action) | greedy action changed |', '|---|---:|---:|']
    L += [f"| {g} | {v['mean_abs_change_chosen_probability']:.4f} | {v['greedy_action_changed']:.2%} |"
          for g, v in sorted(importance.items(), key=lambda kv: -kv[1]['mean_abs_change_chosen_probability'])]
    L += ['', 'Figures: ' + ', '.join(f'{k}: {v}' for k, v in fig_notes.items()), '',
          '## Selected checkpoints and compute', '', '| Arm | kept the clone (update 0) | mean seconds/cell | CF steps/cell |',
          '|---|---:|---:|---:|']
    for a in ARMS:
        rs = [r for (aa, _, _), r in cells.items() if aa == a]
        L.append(f"| {a} | {sum(r['selected_update'] == 0 for r in rs)}/{len(rs)} | {np.mean([r['seconds'] for r in rs]):.0f} | "
                 f"{int(np.mean([r['counterfactual_steps'] for r in rs]))} |")
    stacks = sorted({json.dumps(r['stack'], sort_keys=True) for r in cells.values()})
    L += ['', '## Parameters, inference time and stack', '']
    if timing_rec:
        L += ['| Component | parameters |', '|---|---:|'] + [f'| {k} | {v:,} |' for k, v in timing_rec['parameters'].items()]
        L += ['', '| Device | measure | ms |', '|---|---|---:|']
        for dv, v in timing_rec['devices'].items():
            if isinstance(v, dict):
                L += [f'| {dv} | {k} | {x:.3f} |' for k, x in v.items() if k != 'reps']
            else:
                L.append(f'| {dv} | {v} | |')
        L += ['', 'Machine: ' + json.dumps(timing_rec['machine'])]
    else:
        L.append('TIMING.json missing: run the timing stage on the lab PC.')
    L += ['', 'Training stacks: ' + '; '.join(stacks)]
    L += ['', 'No generalisation claim: the evaluation attacks are the validation attacks of each fold. The test '
          'split stays closed until CRITERIA.md is frozen and a separate instruction is given.']
    out = dict(code=code_id(), gate_failed=gate_failed, contrasts=contrasts, per_unit=per, curves=cv, causes=causes,
               examples=examples, importance=importance, timelines=timelines, figures=fig_notes, timing=timing_rec,
               verify=proof)
    write(OUT / 'summary.json', out)
    (OUT / 'SUMMARY.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('\n'.join(L[:60]), flush=True)
    return out
