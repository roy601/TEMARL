"""Bound check for the planner's depth-bonus shortcut (added 2026-12-18).

dp.py counts a technique as new at its first APPEARANCE in the attack.
The environment counts it as new at its first ENGAGEMENT.
At every step the true bonus lies between two extremes:
never giving it, and giving it on every engagement.
This script solves the planner under the shortcut and under both extremes, on the same 29 runs as dp.py.
If all three give the same result, the shortcut is very unlikely to matter.
This is not a formal proof: the true rule depends on history.

Run from the 'EEMARL v.1' folder:
    python "../EEMARL v2 pilot (exploratory)/checks/depth_bound.py"
Result on 2026-12-18: all three rows E1 16.12, P1 0.522, exposure 0.32, cost 7.8, lures 2.38.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import dp

base = dict(w_x=5, w_c=1, w_ch=1, L=0, g=0.99)

old = []
for i in dp.PRIMARY29:
    seen, n = set(), 0
    for c in dp.SPEC[i].commands:
        if c and not (set(c) - seen):
            n += 1
        seen |= set(c)
    old.append(n)
print("commands per run whose techniques all appeared earlier: %.1f" % np.mean(old))

dp.table("shortcut as used (first appearance)", w_e=1, w_d=1, **base)
dp.table("upper extreme (every engagement)", w_e=2, w_d=0, **base)
dp.table("lower extreme (never)", w_e=1, w_d=0, **base)
