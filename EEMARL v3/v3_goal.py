# -*- coding: utf-8 -*-
"""Trace-grounded attacker goal for CasinoLimit (EEMARL v3, Stage 0).

CasinoLimit records no attacker goal (CL-D1.0), so the transfer world has no P1. v3 needs one definition of P1 for
both datasets: an eligible attack is PROTECTED if it ends without reaching its goal, and it reaches its goal when one of
its GOAL COMMANDS executes, unengaged, in its TARGET zone (env_cmd / sim.py, unchanged; goal_steps = 1).

TARGET  Tushit Roy's rule from casinolimit_mission_v1_2_corrected/mission.py (`target_of`, copied below and checked
        against that file in test_v3.py): the machine of the attacker's LAST first arrival at a machine (command index
        above 0). An attacker that never leaves its first machine has no target and is not P1-eligible.

GOAL COMMANDS (one rule per study; the study owner confirms it before the v3 freeze)
  privesc   (default) the commands on the target machine with a technique whose tactic is Privilege Escalation
            (cl_world.tactic_table(): one tactic per technique). In the CTF this is the step to root on the deepest
            machine reached. It follows CAM-LDS's own rule: goal commands are the commands of the scenario's goal
            tactic, counted in the target zone. Counts: CAM-LDS median 3.5 per run, CasinoLimit median 3.
  arrival   the first command on the target machine (the foothold)
  all       every command on the target machine (mission v1.2.1's breach rule without its hardening). The target
            machine holds a median of 32 commands, so P1 is close to 0 by the world rules. Reference only.
  none      no goal: the frozen CasinoLimit transfer world, spec for spec

Nothing here reads an outcome, a uniform or a response. The goal decides only which commands count for P1 and when a
stream ends (sim.py ends a stream when it reaches its goal, as on CAM-LDS).
"""
from __future__ import annotations

import dataclasses

import numpy as np

RULES = ("privesc", "arrival", "all", "none")
DEFAULT = "privesc"
GOAL_TACTIC = "Privilege Escalation"


def target_of(machines):
    """(index, machine) of the attacker's last first arrival at a machine, or (None, None).
    Copied from casinolimit_mission_v1_2_corrected/mission.py (test_v3.py checks the two agree on every run)."""
    seen, last = set(), (None, None)
    for i, m in enumerate(machines):
        if m not in seen and i > 0:
            last = (i, m)
        seen.add(m)
    return last


def goal_flags(commands, machines, rule, goal_labels=frozenset()):
    """-> (target machine or None, goal flag of every command). `goal_labels`: label indices of the goal tactic."""
    if rule not in RULES:
        raise ValueError(f"unknown goal rule {rule!r}; rules: {RULES}")
    n = len(commands)
    if len(machines) != n:
        raise ValueError("one machine per command")
    none = np.zeros(n, bool)
    if rule == "none":
        return None, none
    first, m = target_of(machines)
    if m is None:
        return None, none
    on = np.array([x == m for x in machines], bool)
    if rule == "all":
        g = on
    elif rule == "arrival":
        g = none.copy()
        g[first] = True
    else:
        g = on & np.array([any(t in goal_labels for t in c) for c in commands], bool)
    return (m, g) if g.any() else (None, none)


def with_goal(spec, machine, goal, pos_id):
    """The spec with target zone `machine` (None: no target), goal flags `goal` and P1 eligibility. Every other
    field, including the pre-drawn uniforms, is the spec that was passed in."""
    goal = np.asarray(goal, bool)
    if goal.shape != (len(spec.commands),):
        raise ValueError(f"{spec.run_id}: one goal flag per command")
    if machine is None:
        return dataclasses.replace(spec, target=-1, goal_cmd=np.zeros(len(goal), bool), p1=False)
    return dataclasses.replace(spec, target=int(pos_id[machine]), goal_cmd=goal.copy(), p1=True)


def check_pair(spec, run):
    if spec.run_id != run["id"] or tuple(spec.commands) != tuple(tuple(c) for c in run["commands"]):
        raise ValueError(f"{run['id']}: spec and run differ")


def apply(spec, run, rule, pos_id, goal_labels=frozenset()):
    """The episode spec with this rule's target, goal commands and P1 eligibility. Rule 'none' returns the spec
    itself."""
    if rule == "none":
        return spec
    check_pair(spec, run)
    m, g = goal_flags(run["commands"], run["positions"], rule, goal_labels)
    return with_goal(spec, m, g, pos_id)
