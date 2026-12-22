# -*- coding: utf-8 -*-
"""Draws the 12 hyperparameter configurations of the tuning study (PROTOCOL.md, section 5) and writes
configs.json. Deterministic: running it again gives the same file.

Design: balanced. Every level of a 3-level factor appears in 4 of the 12 configurations and every level of
critic_hidden in 6. C00 is the default (EEMARL v.1 D1.0 values, the values every multifront arm used). For
C01-C11 the remaining levels of each factor (grid order) are shuffled independently with
numpy.random.default_rng(20261222), factors in grid order, repeated until the 12 configurations are distinct.
"""
import json
from pathlib import Path

import numpy as np

GRID = {"lr": [2.5e-4, 5e-4, 1e-3], "ppo_epochs": [5, 10, 15], "clip": [0.1, 0.2, 0.3],
        "entropy_coef": [0.005, 0.01, 0.02], "gae_lambda": [0.90, 0.95, 0.99], "critic_hidden": [128, 256]}
DEFAULT = {"lr": 5e-4, "ppo_epochs": 10, "clip": 0.2, "entropy_coef": 0.01, "gae_lambda": 0.95, "critic_hidden": 128}
N_CONFIGS = 12
SEED = 20261222


def columns():
    out = {}
    for k, levels in GRID.items():
        per = N_CONFIGS // len(levels)
        col = []
        for v in levels:
            col += [v] * (per - (v == DEFAULT[k]))          # C00 already holds one copy of the default level
        out[k] = col
    return out


def draw():
    rng = np.random.default_rng(SEED)
    tries = 0
    while True:
        tries += 1
        cols = columns()
        for k in GRID:
            rng.shuffle(cols[k])
        cfgs = [dict(DEFAULT)] + [{k: cols[k][j] for k in GRID} for j in range(N_CONFIGS - 1)]
        if len({json.dumps(c, sort_keys=True) for c in cfgs}) == N_CONFIGS:
            return cfgs, tries


def main():
    cfgs, tries = draw()
    for k, levels in GRID.items():
        counts = [sum(c[k] == v for c in cfgs) for v in levels]
        if len(set(counts)) != 1:
            raise AssertionError(f"{k}: unbalanced {counts}")
    out = {"grid": GRID, "default": DEFAULT, "n_configs": N_CONFIGS, "seed": SEED, "shuffles_needed": tries,
           "configs": {f"C{j:02d}": c for j, c in enumerate(cfgs)}}
    path = Path(__file__).with_name("configs.json")
    path.write_bytes((json.dumps(out, indent=1) + "\n").encode("utf-8"))          # LF on every OS
    for name, c in out["configs"].items():
        print(name, c)


if __name__ == "__main__":
    main()
