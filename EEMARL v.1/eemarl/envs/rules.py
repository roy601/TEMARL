# -*- coding: utf-8 -*-
"""EEMARL defender rules, declared before any run (ENVIRONMENT_SPEC.md). They never change an attack: the
recorded commands, labels, positions, folds and order are D1.0's. Everything here is an ASSUMED defender rule.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Optional, Tuple

# DRD-PPO (Li et al. 2025) Table 2 resource types, mapped exactly as in the adapted DRD-PPO baseline
HIGH_TYPES = ("decoy_network_resource", "decoy_environment")          # high interaction, cost 0.5
LOW_TYPES = ("decoy_credential", "decoy_file", "decoy_persona")        # low interaction, cost 0.1
CAPACITY_RULES = ("soft", "hard")


@dataclass(frozen=True)
class Rules:
    name: str = "eemarl_v1"
    # A credential/file lure leads only to another zone holding one of these types (None = D1.0: any decoy).
    lure_receivers: Optional[Tuple[str, ...]] = HIGH_TYPES
    # Exposure probability of a lure with no receiving partner (None = D1.0: beta).
    dead_end_exposure: Optional[float] = 0.4
    # Reward when a lured command is engaged in the partner zone (a completed chain).
    chain_bonus: float = 1.0
    # Team cost per active decoy per step, charged to the shared reward.
    cost_high: float = 0.5
    cost_low: float = 0.1
    # K = 2 rule. "soft" = D1.0 (never masked; above K every decoy's probability x K/n): the primary setting.
    # "hard" = above K every decoy fails that step: a declared switch, never primary.
    capacity: str = "soft"
    # False only in the lure-redirection knockout: an engaged lure neither redirects nor dead-ends.
    lure_redirect: bool = True

    def __post_init__(self):
        if self.capacity not in CAPACITY_RULES:
            raise ValueError(f"capacity must be one of {CAPACITY_RULES}")
        if self.dead_end_exposure is not None and not 0.0 <= self.dead_end_exposure <= 1.0:
            raise ValueError("dead_end_exposure must be in [0, 1]")
        if min(self.cost_high, self.cost_low, self.chain_bonus) < 0:
            raise ValueError("costs and bonus must be >= 0")
        if self.lure_receivers is not None:
            bad = set(self.lure_receivers) - set(HIGH_TYPES + LOW_TYPES)
            if bad or not self.lure_receivers:
                raise ValueError(f"unknown or empty lure receivers {bad}")

    def to_dict(self):
        d = asdict(self)
        d["lure_receivers"] = list(self.lure_receivers) if self.lure_receivers is not None else None
        return d


PRIMARY = Rules()
# Every new rule off: must reproduce frozen D1.0 exactly (tests/test_env.py).
D1_EQUIVALENT = Rules(name="d1_equivalent", lure_receivers=None, dead_end_exposure=None, chain_bonus=0.0,
                      cost_high=0.0, cost_low=0.0, capacity="soft", lure_redirect=True)
HARD_CAPACITY = replace(PRIMARY, name="eemarl_v1_hard_capacity", capacity="hard")
PRESETS = {r.name: r for r in (PRIMARY, D1_EQUIVALENT, HARD_CAPACITY)}
