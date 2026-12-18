"""Tests T1-T4 for coordination_audit.py (2026-12-18).
Run:  python "EEMARL v2 pilot (exploratory)/checks/test_coordination_audit.py"
Tests T1-T3 and the K invariant use small synthetic traces. T4 also uses the real eligible validation runs.
Trace item = (zone, wants_high, wants_lure)."""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import coordination_audit as A

HI, LU, NO = (True, False), (False, True), (False, False)
item = lambda z, kind: (z,) + kind


def run(traces, off, K, h, capacity=1):
    log = []
    return A.simulate(traces, off, K, h, capacity, log), log


def test_t1_two_lures_one_partner():
    # zones 0 and 1 both want a lure in the same tick; zones 2 and 3 are free
    tr = [[item(0, LU)], [item(1, LU)]]
    c, log = run(tr, (0, 0), K=1, h=1)
    partners = [e[3] for e in log if e[0] in ("partner", "new_partner")]
    assert all(p not in (0, 1) for p in partners), "a luring zone was used as a partner"
    assert c["partner_granted"] == 1 and c["partner_blocked_capacity"] == 1, c   # capacity 1: second lure blocked
    c2, _ = run(tr, (0, 0), K=2, h=1)
    assert c2["partner_granted"] == 2 and c2["partner_blocked_capacity"] == 0, c2  # K=2: second lure gets its own slot
    c3, _ = run(tr, (0, 0), K=1, h=1, capacity=2)
    assert c3["partner_granted"] == 2, c3                                         # capacity 2: both share one partner


def test_t2_hold_forces_high():
    tr = [[item(0, HI), item(0, LU)]]
    c, _ = run(tr, (0,), K=1, h=2)
    assert c["lure_suppressed_by_hold"] == 1 and c["lure_attempted"] == 0, c
    c1, _ = run(tr, (0,), K=1, h=1)
    assert c1["lure_suppressed_by_hold"] == 0 and c1["partner_granted"] == 1, c1  # 1-tick hold: no stale hold


def test_t3_denominators():
    c, _ = run([[item(0, HI)]], (0,), K=1, h=1)
    assert A.rates(c)["partner_of_attempted"] is None and A.rates(c)["lure_suppressed"] is None, A.rates(c)
    c, _ = run([[item(0, HI)], [item(0, LU)]], (0, 0), K=1, h=1)
    assert c["lure_requested"] == 1 and c["lure_suppressed_by_high"] == 1 and c["lure_attempted"] == 0, c


def test_t4_stream_order_does_not_matter():
    rng = np.random.default_rng(0)
    kinds = [HI, LU, NO]
    for _ in range(300):
        n = int(rng.integers(2, 4))
        tr = [[item(int(rng.integers(0, 4)), kinds[int(rng.integers(0, 3))]) for _ in range(int(rng.integers(1, 12)))] for _ in range(n)]
        off = tuple(int(x) for x in rng.integers(0, 4, n))
        for K, h in ((1, 1), (1, 3), (2, 2)):
            a, _ = run(tr, off, K, h)
            b, _ = run(tr[::-1], off[::-1], K, h)
            assert a == b, (tr, off, K, h, a, b)
    el = A.eligible()
    for rs in el.values():
        for n in (2, 3):
            for K, h in ((1, 1), (1, 3)):
                g = list(itertools.combinations(rs, n))
                assert A.audit(g, K, h) == A.audit([x[::-1] for x in g], K, h)


def test_k_invariant_random():
    rng = np.random.default_rng(1)
    kinds = [HI, LU, NO]
    for _ in range(300):
        tr = [[item(int(rng.integers(0, 4)), kinds[int(rng.integers(0, 3))]) for _ in range(10)] for _ in range(3)]
        for K in (1, 2):
            A.simulate(tr, (0, 1, 2), K, int(rng.integers(1, 4)))  # simulate asserts len(held) <= K every tick


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f(); print("PASS", name)
