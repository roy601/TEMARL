"""Synthetic 29-node graph. Physical directed paths determine handoff latency and feasibility.
Recorded production movement is annotated only; this is not a packet traffic simulator.
"""
from collections import deque
from functools import lru_cache
import hashlib
import json
from rn_common import HERE, E

DATA = json.loads((HERE / 'topology.json').read_text())
NODES = {n['id']: n for n in DATA['nodes']}
ADJ = {n: [] for n in NODES}
for a, b in DATA['physical_edges']:
    ADJ[a].append(b)


def host(run, zone):
    if zone < 0 or zone >= len(E.POSITIONS):
        return 'gw_Internet'  # unknown is uncontrolled, never negative-index Admin
    name = E.POSITIONS[zone]
    if name in ('Internet', 'Firewall'):
        return 'gw_' + name
    code = int(hashlib.sha256((run + '/' + name).encode()).hexdigest()[:8], 16) % 4
    return f'{name}_host{code}'


def decoy(agent, stage=1):
    names = {0: 'dmz_trap', 1: 'lan_trap', 2: 'user_trap', 3: 'admin_collect'}
    if stage == 0:
        return {0: 'dmz_warning', 2: 'user_warning'}.get(agent, names[agent])
    if stage == 2:
        return {1: 'lan_collect', 3: 'admin_collect'}[agent]
    return names[agent]


@lru_cache(maxsize=2048)
def route(a, b):
    todo = deque([(a, [a])]); seen = {a}
    while todo:
        node, path = todo.popleft()
        if node == b:
            return path
        for nxt in ADJ[node]:
            if nxt not in seen:
                seen.add(nxt); todo.append((nxt, path + [nxt]))
    raise RuntimeError(f'Unroutable synthetic endpoint {a}->{b}')


def gateway_links():
    """Zone pairs whose gateways are directly linked."""
    out = set()
    for a, b in DATA['physical_edges']:
        if NODES[a]['role'] == 'gateway' and NODES[b]['role'] == 'gateway':
            out.add((NODES[a]['zone'], NODES[b]['zone']))
    return out


def transfer_route(a, b, blocked=()):
    """Directed shortest feasible route. No cache: a topology edit must affect the next decision."""
    denied = {tuple(e) for e in blocked}
    todo = deque([(a, (a,))]); seen = {a}
    while todo:
        node, path = todo.popleft()
        if node == b:
            return path
        for nxt in ADJ.get(node, ()):
            if (node, nxt) not in denied and nxt not in seen:
                seen.add(nxt); todo.append((nxt, path + (nxt,)))
    return ()
