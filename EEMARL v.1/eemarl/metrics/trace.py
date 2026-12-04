# -*- coding: utf-8 -*-
"""Step-level evaluation traces (correction prompt Section 6), stored as one compressed .npz per evaluation.

Every metric in METRIC_SPEC.md is computed from these arrays only (eemarl/metrics/compute.py). Observations
are stored by hash: they are a deterministic function of (episode spec, earlier joint actions), and
`replay_check` regenerates them from the recorded actions and verifies every hash (lossless by reference).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from .. import paths

CAT_NONE, CAT_REACTIVE, CAT_ANTICIPATORY, CAT_LURE = 0, 1, 2, 3
CATEGORY_NAMES = {CAT_NONE: "not covered", CAT_REACTIVE: "reactive", CAT_ANTICIPATORY: "anticipatory",
                  CAT_LURE: "lure-directed"}
N_AG = 4

STEP_SCALARS = {
    "ep": np.int32, "t": np.int16, "rec_zone": np.int8, "zone_prev": np.int8, "zone": np.int8,
    "followed": np.bool_, "n_active": np.int8, "phi": np.float32, "rho": np.float32, "engaged": np.bool_,
    "exposed": np.bool_, "lure": np.bool_, "wired": np.int8, "dead_end": np.bool_,
    "dead_end_exposed": np.bool_, "chain": np.bool_, "goal_cmd": np.bool_, "in_target": np.bool_,
    "progress": np.int16, "objective": np.bool_, "new_tech": np.bool_, "r_engage": np.float32,
    "r_depth": np.float32, "r_expose": np.float32, "r_chain": np.float32, "r_cost": np.float32,
    "term": np.int8, "obs_hash": np.uint64, "glob_hash": np.uint64, "h_hash": np.uint64,
}
STEP_VECTORS = {"act": np.int8, "dec_before": np.int8, "gate_mean": np.float32, "gate_std": np.float32,
                "gate_lo": np.int8, "gate_hi": np.int8}
EPISODE_FIELDS = {"ep_run": str, "ep_scenario": str, "ep_repeat": np.int16, "ep_p1": np.bool_,
                  "ep_target": np.int8, "ep_entry": np.int8, "ep_horizon": np.int16, "ep_length": np.int16,
                  "ep_objective": np.bool_, "ep_exposed": np.bool_, "ep_dwell": np.int16,
                  "ep_depth": np.int16, "ep_reward": np.float32, "ep_cost": np.float32}


def h64(arr) -> np.uint64:
    return np.frombuffer(hashlib.blake2b(np.ascontiguousarray(arr).tobytes(), digest_size=8).digest(),
                         np.uint64)[0]


class TraceBuilder:
    def __init__(self, header: dict, defended_zones):
        self.header = dict(header)
        self.defended = list(defended_zones)              # positions with an agent, in agent order
        self.steps = {k: [] for k in list(STEP_SCALARS) + list(STEP_VECTORS)}
        self.labels, self.ep = [], {}

    def add_episode(self, k, spec, label: dict):
        self.ep[k] = {"ep_run": spec.run_id, "ep_scenario": spec.scenario,
                      "ep_repeat": int(label.get("repeat", -1)), "ep_p1": bool(spec.p1),
                      "ep_target": int(spec.target), "ep_entry": int(spec.entry),
                      "ep_horizon": int(spec.horizon)}

    def add_step(self, k, info, acts, obs_hash, glob_hash, h_hash, gate):
        s = self.steps
        s["ep"].append(k)
        for key, src in (("t", "t"), ("rec_zone", "recorded_zone"), ("zone_prev", "zone_prev"),
                         ("zone", "zone"), ("followed", "followed"), ("n_active", "n_active"), ("phi", "phi"),
                         ("rho", "rho"), ("engaged", "engaged"), ("exposed", "exposed"), ("lure", "lure"),
                         ("wired", "wired"), ("dead_end", "dead_end"), ("dead_end_exposed", "dead_end_exposed"),
                         ("chain", "chain"), ("goal_cmd", "goal_cmd"), ("in_target", "in_target"),
                         ("progress", "progress"), ("objective", "objective"), ("new_tech", "new_technique"),
                         ("r_engage", "r_engage"), ("r_depth", "r_depth"), ("r_expose", "r_expose"),
                         ("r_chain", "r_chain"), ("r_cost", "r_cost"), ("term", "termination")):
            s[key].append(info[src])
        s["obs_hash"].append(obs_hash)
        s["glob_hash"].append(glob_hash)
        s["h_hash"].append(h_hash)
        s["act"].append(np.asarray(acts, np.int8))
        s["dec_before"].append(np.asarray(info["decoys_before"], np.int8))
        g = np.full((4, N_AG), np.nan, np.float32) if gate is None else np.asarray(gate, np.float32)
        s["gate_mean"].append(g[0])
        s["gate_std"].append(g[1])
        s["gate_lo"].append(np.nan_to_num(g[2], nan=-1).astype(np.int8))
        s["gate_hi"].append(np.nan_to_num(g[3], nan=-1).astype(np.int8))
        self.labels.append(tuple(int(x) for x in info["labels"]))

    def finish_episode(self, k, env):
        st = env.episode_stats()
        self.ep[k].update({"ep_length": int(st["length"]), "ep_objective": not bool(st["protected"]),
                           "ep_exposed": bool(st["exposed"]), "ep_dwell": int(st["dwell"]),
                           "ep_depth": int(st["depth"]), "ep_reward": float(st["episode_reward"]),
                           "ep_cost": float(st["cost"])})

    def arrays(self) -> dict:
        n = len(self.steps["ep"])
        order = np.lexsort((np.asarray(self.steps["t"]), np.asarray(self.steps["ep"]))) if n else np.zeros(0, int)
        out = {}
        for k, dt in STEP_SCALARS.items():
            out[k] = np.asarray(self.steps[k], dtype=dt)[order] if n else np.zeros(0, dt)
        for k, dt in STEP_VECTORS.items():
            out[k] = np.asarray(self.steps[k], dtype=dt).reshape(n, N_AG)[order] if n else np.zeros((0, N_AG), dt)
        labs = [self.labels[i] for i in order]
        out["lab_ptr"] = np.concatenate([[0], np.cumsum([len(x) for x in labs])]).astype(np.int32)
        out["lab"] = np.asarray([x for l in labs for x in l], np.int16)
        eps = sorted(self.ep)
        if eps != list(range(len(eps))):
            raise RuntimeError("episode indices must be 0..n-1")
        for k, dt in EPISODE_FIELDS.items():
            vals = [self.ep[e][k] for e in eps]
            out[k] = np.asarray(vals, dtype=object if dt is str else dt).astype(str) if dt is str \
                else np.asarray(vals, dtype=dt)
        out["defended"] = np.asarray(self.defended, np.int8)
        out.update(derive(out))
        out["header"] = dict(self.header)                  # a dict in memory; JSON text inside the .npz
        return out


def derive(a: dict) -> dict:
    """Placement events and coverage categories from the raw fields (METRIC_SPEC.md Section 3). Stored in the
    trace and recomputed by tests to prove they follow from the raw fields."""
    n = len(a["ep"])
    agent_of = {int(z): i for i, z in enumerate(a["defended"])}
    act, before = a["act"].astype(np.int64), a["dec_before"].astype(np.int64)
    on, was = act != 0, before != 0
    first = a["t"] == 0
    changed = (act != before).any(1) & ~first
    n_act = (on & ~was).sum(1)
    n_deact = (was & ~on).sum(1)
    n_realloc = np.minimum(n_act, n_deact)
    n_switch = (on & was & (act != before)).sum(1)
    eligible = np.array([int(z) in agent_of for z in a["zone"]], bool)
    covered = np.zeros(n, bool)
    for i in range(n):
        if eligible[i]:
            covered[i] = act[i, agent_of[int(a["zone"][i])]] != 0
    cat = np.full(n, CAT_NONE, np.int8)
    cat[covered & a["followed"]] = CAT_LURE
    cat[covered & ~a["followed"] & (a["zone"] == a["zone_prev"])] = CAT_REACTIVE
    cat[covered & ~a["followed"] & (a["zone"] != a["zone_prev"])] = CAT_ANTICIPATORY
    return {"changed": changed, "n_act": n_act.astype(np.int8), "n_deact": n_deact.astype(np.int8),
            "n_realloc": n_realloc.astype(np.int8), "n_switch": n_switch.astype(np.int8),
            "eligible": eligible, "covered": covered, "category": cat}


def save(arrays: dict, path) -> str:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.stem + ".tmp.npz")
    arrays = dict(arrays)
    if isinstance(arrays.get("header"), dict):
        arrays["header"] = np.asarray(json.dumps(paths._clean(arrays["header"]), sort_keys=True))
    np.savez_compressed(tmp, **arrays)
    tmp.replace(path)
    return paths.sha_file(path)


def load(path) -> dict:
    with np.load(path, allow_pickle=False) as z:
        a = {k: z[k] for k in z.files}
    a["header"] = json.loads(str(a["header"]))
    return a


def episode_slices(a: dict):
    """[(episode index, slice of its steps)] in episode order."""
    ep = a["ep"]
    if len(ep) == 0:
        return []
    cuts = np.flatnonzero(np.diff(ep)) + 1
    starts = np.concatenate([[0], cuts])
    ends = np.concatenate([cuts, [len(ep)]])
    return [(int(ep[s]), slice(int(s), int(e))) for s, e in zip(starts, ends)]


def replay_check(a: dict, specs, cfg, rules, max_steps=64) -> int:
    """Re-run every traced episode from its spec with the recorded joint actions; verify the observation and
    global-state hashes, the engagement events and the rewards. Returns the number of steps verified."""
    from ..envs.env import EEMARLEnv
    env, checked = EEMARLEnv(cfg, max_steps, rules), 0
    for k, sl in episode_slices(a):
        env.reset(specs[k])
        for i in range(sl.start, sl.stop):
            if h64(env.local_obs()) != a["obs_hash"][i] or h64(env.global_state()) != a["glob_hash"][i]:
                raise AssertionError(f"observation hash mismatch at episode {k}, step {a['t'][i]}")
            r, _, info = env.step(a["act"][i].astype(np.int64))
            if info["engaged"] != bool(a["engaged"][i]) or abs(
                    r - float(a["r_engage"][i] + a["r_depth"][i] + a["r_expose"][i] + a["r_chain"][i]
                              + a["r_cost"][i])) > 1e-5:
                raise AssertionError(f"event mismatch at episode {k}, step {a['t'][i]}")
            checked += 1
        if not env.done:
            raise AssertionError(f"episode {k} did not end where the trace ends")
    return checked
