"""Complete-trajectory replay and diagnostic accounting. Privileged reads never enter actions."""
import hashlib
from collections import Counter
import numpy as np
from common import C, A, E, RuleBank
from world import environment
from run_ack import policy as rule_policy

COST_GROUPS = ('collection_hosting', 'reservation', 'trap', 'production', 'standby')


def evaluate(net, bank, bundles, condition='primary', rule=None):
    rows = []
    for bundle in bundles:
        e = environment(bank, 'no_handoffs' if rule == 'no_handoffs' else condition)
        e.reset(bundle)
        costs, counts = Counter(), Counter()
        ever = {s.spec.run_id: set() for s in e.ss}
        original_draws = [s.spec.u.copy() for s in e.ss]
        while not e.done:
            # Retain past-only histories for retrospective prediction scoring, never action modification.
            prior_logs = [{key: list(seq) for key, seq in log.items()} for log in e.logs]
            resident = {s.owner for s in e.active() if s.stage == 2 and not s.burned}
            traps = {s.owner for s in e.active() if s.stage == 1 and s.trap_left > 0}
            reserved = {p['dest'] for p in e.leases.values() if p['until'] >= e.tick}
            counts['outstanding_request_ticks'] += sum(p['until'] >= e.tick for p in e.requests.values())
            counts['request_without_ack_ticks'] += sum(p['until'] >= e.tick and key not in e.leases for key, p in e.requests.items())
            action = rule_policy(e, rule) if rule else net.actions(e.local()[None], greedy=True)[0][0]
            e.step(action)
            frame = e.trace[-1]
            production = {ev['agent'] for ev in frame['streams'] if ev['stage'] == 0 and ev['agent'] is not None}
            ledger = 0.
            for i, d in enumerate(frame['executed']):
                amount = float(e.costs[d]) + (max(0., float(e.costs[5] - e.costs[d])) if i in resident else 0.)
                group = 'collection_hosting' if i in resident else 'reservation' if i in reserved else 'trap' if i in traps else 'production' if i in production else 'standby'
                costs[group] += amount; ledger += amount
                if d in (2, 5) and not frame['ready'][i]:
                    costs['preparation_overlap'] += amount
                    counts['preparation_agent_ticks'] += 1
                counts['proposed_' + str(frame['proposed'][i])] += 1
                counts['executed_' + str(d)] += 1
                counts['action_rewritten'] += int(frame['proposed'][i] != d)
            if not np.isclose(ledger, frame['cost'], rtol=0, atol=1e-10):
                raise RuntimeError('Cost ledger does not reconcile')
            counts['acknowledgements'] += len(frame.get('acknowledgements', []))
            for ev in frame['streams']:
                rn = ev['rn']; phase = ('production', 'trap', 'collection')[ev['stage']]
                past = ever[ev['run']]; past.add(phase)
                if hasattr(bank, 'model') and ev['agent'] is not None and rn['observed']:
                    seq = prior_logs[ev['agent']].get(ev['run'], [])
                    counts['prediction_windows'] += 1
                    counts['prediction_empty_history'] += int(not seq)
                    if seq:
                        h = bank.h(seq)
                        logits = h @ bank.model.head.weight.detach().cpu().numpy().T + bank.model.head.bias.detach().cpu().numpy()
                        predicted = set(np.flatnonzero(np.exp(-np.logaddexp(0., -logits)) >= C.registry.THRESHOLD))
                        spec = next(s.spec for s in e.ss if s.spec.run_id == ev['run'])
                        truth = set(spec.commands[ev['index']])
                        counts['prediction_tp'] += len(predicted & truth)
                        counts['prediction_fp'] += len(predicted - truth)
                        counts['prediction_fn'] += len(truth - predicted)
                exposed = ev['exposed'] or rn['failed_exposed'] or rn['dead_end_exposed']
                if exposed:
                    counts['exposure_' + phase] += 1
                if ev['lost']:
                    reason = 'after_exposure' if exposed or rn['burned_before'] else 'after_collection' if 'collection' in past else 'after_trap' if 'trap' in past else 'production'
                    counts['goal_loss_' + reason] += 1
                if rn['at_target'] and rn['goal_command'] and ev['agent'] is not None:
                    counts['goal_response_' + str(rn['response'])] += 1
                if phase == 'collection' and not rn['burned_before'] and not ev['engaged']:
                    spec = next(s.spec for s in e.ss if s.spec.run_id == ev['run'])
                    scores = [e.cfg.efficacy * e.scorer.response_score(spec.commands[ev['index']], j) for j in range(6)]
                    counts['collector_miss_response_limited' if spec.u[E.U_ENGAGE, ev['index']] < max(scores) else 'collector_miss_even_best_score'] += 1
                counts['dead_end'] += int(rn['dead_end'])
            for item in frame.get('network', []):
                counts['network_transfer_ticks'] += 1
                counts['network_blocked_ticks'] += int(item['blocked'])
                counts['network_wait_ticks'] += int(not item['moved'] and not item['blocked'])
                counts['network_edges_traversed'] += int(item['moved'])
        for s, original in zip(e.ss, original_draws):
            np.testing.assert_array_equal(s.spec.u, original)
        row = e.summary()
        if not np.isclose(sum(costs[g] for g in COST_GROUPS), row['cost'], rtol=0, atol=1e-8):
            raise RuntimeError('Episode accounting mismatch')
        row.update(runs=[s.run_id for s in bundle[0]], offsets=list(bundle[1]),
                   draws_sha256=hashlib.sha256(b''.join(s.u.tobytes() for s in bundle[0])).hexdigest(),
                   diagnostics=dict(cost=dict(costs), counts=dict(counts)))
        rows.append(row)
    return C.paths._clean(rows)
