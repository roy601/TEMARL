# -*- coding: utf-8 -*-
"""Is the training reward aligned with E1 on CasinoLimit? (exploratory; select bundles only)

For each fixed class and for the switch family (a until tick t, then b): E1, depth, cost per engaged and the training
reward per bundle (the env's own reward, the one the learners maximise). Then, per bundle, the policy with the highest
REWARD vs the policy with the highest E1.
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

import headroom as H

M = ("E1", "depth", "cost_per_engaged", "reward_per_bundle")


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    cfg, _ = H.CF.cells.config()
    crules = H.CF.world(H.CF.PRIMARY)
    res = {}
    for fold in H.CS.ct_folds.FOLDS:
        t0 = time.time()
        bs = H.B.fixed_bundles("select", fold, H.DRAW_SEED, n, cfg)
        names = [f"fixed_{c}" for c in H.CLASSES] + [f"switch_{H.CLASSES[a]}->{H.CLASSES[b]}@{t}" for a in range(H.NA)
                                                       for b in range(H.NA) if a != b for t in H.SWITCH_T]
        pols = [lambda c=c: H.const([c] * H.A) for c in range(H.NA)] + \
               [lambda a=a, b=b, t=t: H.switch(a, b, t) for a in range(H.NA) for b in range(H.NA) if a != b
                for t in H.SWITCH_T]
        S = [[H.one(p(), b, cfg, crules) for p in pols] for b in bs]          # S[bundle][policy]
        V = np.array([[[H.val(s, m) for m in M] for s in row] for row in S])  # bundle x policy x metric
        fixed_tab = {names[c]: dict(zip(M, np.nanmean(V[:, c, :], 0).round(3).tolist())) for c in range(H.NA)}
        by_reward = V[np.arange(len(bs)), np.argmax(V[:, :, 3], 1), :]
        by_e1 = V[np.arange(len(bs)), np.argmax(V[:, :, 0], 1), :]
        mean_pol = np.nanmean(V, 0)                                          # policy x metric (one policy for all)
        best_mean_reward = int(np.argmax(mean_pol[:, 3]))
        best_mean_e1 = int(np.argmax(mean_pol[:, 0]))
        res[fold] = {"fixed": fixed_tab,
                     "hindsight_by_reward": dict(zip(M, np.nanmean(by_reward, 0).round(3).tolist())),
                     "hindsight_by_E1": dict(zip(M, np.nanmean(by_e1, 0).round(3).tolist())),
                     "one_policy_best_reward": {"policy": names[best_mean_reward],
                                                **dict(zip(M, mean_pol[best_mean_reward].round(3).tolist()))},
                     "one_policy_best_E1": {"policy": names[best_mean_e1],
                                            **dict(zip(M, mean_pol[best_mean_e1].round(3).tolist()))},
                     "corr_reward_E1_across_policies": float(np.corrcoef(mean_pol[:, 0], mean_pol[:, 3])[0, 1]),
                     "seconds": round(time.time() - t0, 1)}
        print(fold, json.dumps(res[fold]), flush=True)
    (H.HERE / "DIAG_REWARD.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
