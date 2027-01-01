"""Evaluation-side instrumentation shared by the rule audit and learned-policy evaluation.

Reads the world's trace and hidden state AFTER each step only, for accounting. Nothing here feeds an action.
Per episode it returns the world summary plus:
  components   reward ledger (engaged, new technique, exposure, chain, goal loss, cost); reconciled exactly
  funnel       request -> preparation -> ACK -> lure -> transfer -> admission -> protection, with the first
               failure of every request instance, no-ACK reasons per request-tick, dead-end causes, dwell time,
               productive collection, profile handling (supported / fallback / unready) and action counts
"""
from collections import Counter
import numpy as np
import world_v3 as W
import services as SV


def why_no_ack(e, key, r, proposed, executed, ready):
    if not e.messages or not e.handoffs:
        return 'handshake_disabled'
    dst = r['dest']
    occupied = {s.owner for s in e.active() if s.stage and (s.stage == 2 or s.trap_left > 0)}
    if dst in occupied:
        return 'receiver_busy'
    if any(k != key and p['dest'] == dst for k, p in e.leases.items()):
        return 'receiver_reserved'
    if not e.serves(executed[dst], r['role']):
        if e.serves(proposed[dst], r['role']):
            return 'receiver_denied_by_K'
        return 'receiver_other_high' if e.high(executed[dst]) else 'receiver_not_preparing'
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
    if not e.serves(executed[f['dest']], f['role']):
        return 'receiver_not_serving'
    if not ready[f['dest']]:
        return 'receiver_not_ready'
    return 'receiver_busy'


def _close(F, inst, how):
    """First failure of one request instance, in funnel order."""
    if how.startswith('cancelled'):
        cause = how
    elif inst['admitted']:
        cause = 'admitted'
    elif inst['dead_end']:
        cause = 'dead_end:' + inst['dead_end']
    elif inst['lured']:
        cause = 'lured_not_arrived'
    elif inst['acked']:
        cause = 'acked_no_lure'
    elif inst['prepared']:
        cause = 'no_ack:' + (inst['no_ack'] or 'other')
    else:
        cause = 'receiver_never_prepared' if inst['handshake'] else 'no_ack:handshake_disabled'
    F['request_instances'] += 1
    F['request_first_failure:' + cause] += 1
    for stage in ('prepared', 'acked', 'lured', 'admitted'):
        F['request_reached_' + stage] += bool(inst[stage])


def episode(e, bundle, act):
    """Run one episode with `act(e) -> joint action`. Returns (row, funnel)."""
    e.reset(bundle)
    cfg = e.cfg
    F = Counter()
    draws = [s.spec.u.copy() for s in e.ss]
    journey = {s.spec.run_id: dict(follow=False, admitted=False, burned_stage=None, lost=False, dwell=0,
                                   eligible=bool(s.spec.p1)) for s in e.ss}
    depth = {s.spec.run_id: set() for s in e.ss}
    labels = {s.spec.run_id: s.spec.commands for s in e.ss}
    comp = Counter()
    live = {}                                             # (run, source, dest, role) -> instance
    while not e.done:
        follows = {s.spec.run_id: dict(s.follow) for s in e.ss if s.follow is not None}
        leases_before = {k: dict(v) for k, v in e.leases.items() if v['until'] >= e.tick}
        action = act(e)
        e.step(action)
        t = e.trace[-1]; ex, rd, pr = t['executed'], t['ready'], t['proposed']
        comp['cost'] += t['cost']
        for i in range(4):
            F[f'proposed_{pr[i]}'] += 1; F[f'executed_{ex[i]}'] += 1
        F['high_agent_ticks'] += sum(e.high(x) for x in ex)
        F['rewritten_agent_ticks'] += sum(p != x for p, x in zip(pr, ex))
        F['acks'] += len(t.get('acknowledgements', []))
        nets = {n['run']: n for n in t.get('network', [])}
        acked = {(a['run'], a['source'], a['dest'], a['role']) for a in t.get('acknowledgements', [])}
        cancelled = {c['run']: c['reason'] for c in t.get('cancellations', [])}
        for c in t.get('cancellations', []):
            F['requests_cancelled:' + c['reason']] += 1
        for ev in t['streams']:
            rn = ev['rn']; st = ev['stage']; key = ev['run']; j = journey[key]
            exp = bool(ev['exposed'] or rn['failed_exposed'] or rn['dead_end_exposed'])
            lab = labels[key][ev['index']]
            new = ev['engaged'] and bool(set(lab) - depth[key])
            if ev['engaged']:
                depth[key].update(lab)
            comp['engaged'] += ev['engaged']; comp['new'] += new; comp['exposure'] += exp
            comp['chain'] += bool(ev['engaged'] and ev['transferred']); comp['goal_loss'] += bool(ev['lost'])
            F[f'commands_stage{st}'] += 1
            if e.profiles and rn['response'] >= 6 and ev['agent'] is not None:
                klass = e.request_class(next(s for s in e.ss if s.spec.run_id == key), ev['index'])
                prof = SV.profile_of(rn['response'])
                F['profile_commands'] += 1
                if not rn['ready']:
                    F['profile_unready'] += 1
                elif SV.supports(e.v3.profiles, prof, klass):
                    F['profile_supported'] += 1; F['profile_supported_engaged'] += ev['engaged']
                else:
                    F['profile_fallback'] += 1; F['profile_fallback_engaged'] += ev['engaged']
            if st == 0 and ev['engaged'] and rn['response'] in (3, 4):
                F['lure_engaged_production'] += 1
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
                for k, inst in live.items():
                    if k[0] == key and inst['lured'] and not inst['admitted']:
                        inst['dead_end'] = cause
            if st in (1, 2):
                name = ('', 'trap', 'collection')[st]
                F[f'{name}_commands'] += 1; F[f'{name}_engaged'] += ev['engaged']
                F[f'{name}_exposed_engaged'] += ev['exposed']; F[f'{name}_exposed_failed'] += rn['failed_exposed']
                if st == 2:
                    j['dwell'] += 1
            if exp:
                F[f'exposure_stage{st}'] += 1
                if j['burned_stage'] is None:
                    j['burned_stage'] = ('production', 'trap', 'collection')[st] if not rn['dead_end_exposed'] else 'dead_end'
            if ev['lost']:
                F['goal_lost'] += 1; j['lost'] = True
            for k, inst in live.items():
                if k[0] == key and rn['bait_taken'] and inst['acked'] and follows.get(key) is None:
                    inst['lured'] = True
                if k[0] == key and ev['transferred']:
                    inst['admitted'] = True
        # request instances: preparation, ACK, lure, transfer; first failure when an instance disappears
        pending = {(p['run'], p['source'], p['dest'], p['role']) for p in t['pending_after'] if p['until'] >= t['tick']}
        for p in t['pending_after']:
            k = (p['run'], p['source'], p['dest'], p['role'])
            if k not in live:
                live[k] = dict(prepared=False, acked=False, lured=False, admitted=False, dead_end=None, no_ack=None,
                               handshake=bool(e.messages and e.handoffs))
                F['requests_created'] += 1
        for k, inst in live.items():
            if e.serves(ex[k[2]], k[3]):
                inst['prepared'] = True
            if k in acked or (k[0] in e.leases and e.leases[k[0]]['dest'] == k[2] and e.leases[k[0]]['source'] == k[1]):
                inst['acked'] = True
        for k in [k for k in live if k not in pending and not (k[0] in e.leases and e.leases[k[0]]['source'] == k[1]
                                                                and e.leases[k[0]]['dest'] == k[2])
                  and not any(s.spec.run_id == k[0] and s.follow is not None and s.follow['dest'] == k[2] for s in e.ss)]:
            inst = live.pop(k)
            _close(F, inst, 'cancelled:' + cancelled[k[0]] if k[0] in cancelled else 'ended')
        for key, r in sorted(e.requests.items()):
            if r['until'] < t['tick']:
                continue
            F['request_ticks'] += 1
            if key in e.leases:
                F['request_ticks_with_lease'] += 1
            else:
                reason = why_no_ack(e, key, r, pr, ex, rd)
                F['request_ticks_no_ack:' + reason] += 1
                inst = live.get((key, r['source'], r['dest'], r['role']))
                if inst is not None:
                    inst['no_ack'] = reason
    for inst in live.values():
        _close(F, inst, 'episode_end')
    for s, u in zip(e.ss, draws):
        if not np.array_equal(s.spec.u, u):
            raise RuntimeError('draws changed during an episode')
    F['stale_leases_released'] += e.stale_released
    F['requests_cancelled'] += e.cancelled
    for key, j in journey.items():
        if not j['follow']:
            continue
        F['streams_with_follow'] += 1
        F['streams_admitted'] += j['admitted']
        end = ('burned_' + j['burned_stage']) if j['burned_stage'] else ('goal_lost' if j['lost'] else 'survived')
        F[('admitted:' if j['admitted'] else 'not_admitted:') + end] += 1
        if j['admitted']:
            F['dwell_ticks_admitted'] += j['dwell']
            F['admitted_protected'] += bool(j['eligible'] and not j['lost'])
            F['admitted_eligible'] += bool(j['eligible'])
    row = e.summary()
    row['return'] = float(sum(x['reward'] for x in row['trace_steps']))
    expected = (comp['engaged'] + cfg.depth_bonus * comp['new'] - cfg.exposure_penalty * comp['exposure']
                + e.v1.chain_bonus * comp['chain'] - W.CFG['goal_loss_penalty'] * comp['goal_loss'] - comp['cost'])
    if cfg.reward != 'proposal' or abs(expected - row['return']) > 1e-8:
        raise RuntimeError(f'reward ledger does not reconcile: {expected} != {row["return"]}')
    row['components'] = dict(comp)
    row['productive_collection'] = F['collection_engaged']
    return row, F
