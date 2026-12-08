# -*- coding: utf-8 -*-
"""One RL cell (arm, fold, seed) and its counterfactual evaluation. Test outputs are SEALED: only their
SHA-256 goes into result.json and nothing here prints or summarises a test number."""
from __future__ import annotations

import gzip
import json
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import torch

from . import VERSION, arms, paths
from .counterfactuals import interventions as CF
from .encoders import registry
from .envs.env import E
from .envs.rules import PRIMARY
from .fusion import gmu
from .marl import evaluate as EV
from .marl import trainer
from .metrics import trace as TR

R = paths.load_camlds()
P, data = R.P, R.data
ENV_STEPS, REPEATS, MAX_STEPS = 2_000_000, 20, 64
VAL_SEED, TEST_SEED = R.VAL_SEED, R.TEST_SEED


def config():
    """(EnvConfig, Rules): D1.0's primary EnvConfig (reward 'proposal', recorded movement, K = 2) and the
    EEMARL primary rules. Identical for every arm."""
    return R.setting(None)[0], PRIMARY


def folds():
    return P.ordered_folds("frozen")


def fold_by_id(fid):
    return next(f for f in folds() if f["fold"] == fid)


def cell_dir(arm_name, fold_id, seed, out=None) -> Path:
    return (out or paths.RESULTS) / "cells" / arm_name / fold_id / f"s{seed}"


def eval_specs(fold, split, seed, repeats, cfg):
    runs = P.runs(fold, split)
    specs = R.specs(runs, {"val": VAL_SEED, "test": TEST_SEED}[split] + seed, repeats, cfg)
    labels = [{"run": r["id"], "repeat": k} for r in runs for k in range(repeats)]
    return specs, labels


def _header(arm, fold, seed, split, condition, cfg, rules, enc_rec, device):
    return {"dataset": "CAM-LDS", "fold": fold["fold"], "family": fold["family"], "arm": arm.name,
            "learner": arm.learner, "fusion": arm.fusion, "seed": seed, "split": split, "condition": condition,
            "encoder_checkpoint_sha256": enc_rec["checkpoint_sha256"] if enc_rec else None,
            "k_capacity": cfg.k_capacity, "env_config": cfg.to_dict(), "rules": rules.to_dict(),
            "device": str(device), "eemarl_version": VERSION}


def _write_gz(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        json.dump(paths._clean(obj), fh)
    tmp.replace(path)
    return paths.sha_file(path)


def encoder_modules(model):
    """The sequence modules actually inside the encoder (proves LSTM, GRU and Transformer are not aliases).
    Protocol 1.2's recurrent encoders use their own cells (ForgetGateLSTMCell, ChoGRUCell), not torch.nn.LSTM/GRU,
    so recurrent cells are recognised by class name."""
    if model is None:
        return []
    kinds = (torch.nn.LSTM, torch.nn.GRU, torch.nn.TransformerEncoderLayer, torch.nn.MultiheadAttention)
    return sorted({type(m).__name__ for m in model.modules()
                   if isinstance(m, kinds) or type(m).__name__.endswith("Cell")})


def architecture(arm, model, enc_rec, actor, critic_dim, fold, seed, env_steps, achieved, hp):
    return {"arm": arm.to_dict(), "fold": fold["fold"], "seed": seed,
            "encoder_class": type(model).__name__ if model is not None else None,
            "encoder_description": registry.ENCODER_CLASS.get(arm.encoder) if arm.encoder else "none (h = 0)",
            "encoder_parameters": int(sum(p.numel() for p in model.parameters())) if model is not None else 0,
            "encoder_sequence_modules": encoder_modules(model),
            "encoder_checkpoint_sha256": enc_rec["checkpoint_sha256"] if enc_rec else None,
            "learner_class": "MAPPO (centralised critic: global state + h + agent id)" if arm.centralised
            else "parameter-sharing IPPO (local critic: own observation + h)",
            "critic_input_dim": critic_dim, "critic_parameters": int(sum(
                p.numel() for p in R.marl.Critic(critic_dim).parameters())),
            "actor_class": type(actor).__name__, "fusion_mode": actor.fusion,
            "actor_parameters": gmu.n_params(actor), "actor_input": "local observation (97) + h (64)",
            "training_budget_env_steps": env_steps, "env_steps_achieved": achieved, "hp": hp}


def expected_identity(arm_name, fold_id, seed, env_steps=ENV_STEPS, repeats=REPEATS, enc_root=None):
    """The run identity a full-budget cell of (arm, fold, seed) must carry NOW: declared hyperparameters, current
    environment and rules, the fold's data, and the currently adopted encoder checkpoint. None if that encoder
    has not been adopted."""
    arm = arms.get(arm_name)
    cfg, rules = config()
    fold = fold_by_id(fold_id)
    enc_sha = None
    if arm.encoder is not None:
        rp = registry.record_path(arm.encoder, fold_id, seed, enc_root)
        if not rp.exists():
            return None
        enc_sha = paths.read_json(rp)["checkpoint_sha256"]
    va, _ = eval_specs(fold, "val", seed, repeats, cfg)
    return trainer.run_identity(arm, seed, env_steps, dict(trainer.HP), cfg, rules, P.runs(fold, "train"), va,
                                data.W, MAX_STEPS, enc_sha)


def gate_fixed_joint(fold_id, out=None):
    """The fold's best fixed joint (by E1, training runs) recorded by the response gate, or None."""
    fp = (out or paths.RESULTS) / "gate" / "fixed_joints.json"
    if not fp.exists():
        return None
    j = paths.read_json(fp).get(fold_id)
    return list(j["E1"]) if j else None


def run_cell(arm_name, fold, seed, device="cpu", out=None, env_steps=ENV_STEPS, repeats=REPEATS, hp=None,
             enc_root=None, test=True, verbose=False, stop_after_update=None):
    arm = arms.get(arm_name)
    cfg, rules = config()
    dest = cell_dir(arm_name, fold["fold"], seed, out)
    model, enc_rec = registry.load(arm.encoder, fold, seed, device, out_root=enc_root) if arm.encoder \
        else (None, None)
    va, va_lab = eval_specs(fold, "val", seed, repeats, cfg)
    t0 = time.time()
    res = trainer.train(arm, model, cfg, P.runs(fold, "train"), va, seed, env_steps, data.W, MAX_STEPS, rules,
                        device, hp, resume_path=dest / "resume" / "state.pkl", verbose=verbose,
                        stop_after_update=stop_after_update,
                        encoder_sha256=enc_rec["checkpoint_sha256"] if enc_rec else None)
    actor, bank = res["actor"], res["bank"]
    rows_v, tr_v = EV.evaluate(actor, va, bank.tables(va), cfg, MAX_STEPS, rules, device, labels=va_lab,
                               header=_header(arm, fold, seed, "val", "dynamic", cfg, rules, enc_rec, device),
                               trace=True)
    s_v = EV.summarise(rows_v)
    if (s_v["E1"], s_v["P1"]) != (res["best_validation"]["E1"], res["best_validation"]["P1"]):
        raise RuntimeError(f"{dest}: traced validation does not reproduce the selected checkpoint")
    hashes = {"trace_val_dynamic": TR.save(tr_v, dest / "traces" / "val_dynamic.npz")}
    sealed_sha = None
    if test:
        te, te_lab = eval_specs(fold, "test", seed, repeats, cfg)
        rows_t, tr_t = EV.evaluate(actor, te, bank.tables(te), cfg, MAX_STEPS, rules, device, labels=te_lab,
                                   header=_header(arm, fold, seed, "test", "dynamic", cfg, rules, enc_rec, device),
                                   trace=True)
        blob = json.dumps(paths._clean({"summary": EV.summarise(rows_t), "rows": rows_t}),
                          sort_keys=True).encode("utf-8")
        dest.mkdir(parents=True, exist_ok=True)
        paths.write_bytes(dest / "sealed_test.json", blob)
        sealed_sha = paths.sha_bytes(blob)
        hashes["trace_test_dynamic"] = TR.save(tr_t, dest / "traces" / "test_dynamic.npz")
    actor_cpu = {k: v.detach().cpu() for k, v in actor.state_dict().items()}
    torch.save(actor_cpu, dest / "actor.pt.tmp")
    (dest / "actor.pt.tmp").replace(dest / "actor.pt")
    hashes["actor_pt"] = paths.sha_file(dest / "actor.pt")
    hashes["diagnostics"] = _write_gz(dest / "diagnostics.json.gz", res["diagnostics"])
    arch = architecture(arm, model, enc_rec, actor, R.marl.critic_dim(arm.centralised), fold, seed, env_steps,
                        res["env_steps_achieved"], res["hp"])
    paths.write_json(dest / "architecture.json", arch)
    act = tr_v["act"].astype(np.int64)
    joint = {tuple(a) for a in act}
    rec = {"eemarl_version": VERSION, "arm": arm_name, "learner": arm.learner, "fusion": arm.fusion,
           "fold": fold["fold"], "family": fold["family"], "seed": seed, "test_runs": fold["test_runs"],
           "env_steps": env_steps, "env_steps_achieved": res["env_steps_achieved"], "n_updates": res["n_updates"],
           "run_identity_sha256": res["identity_sha256"],   # arm, seed, budget, hp, env, rules, data split, encoder weights
           "eval_repeats": repeats, "val_seed": VAL_SEED + seed, "test_seed": TEST_SEED + seed,
           "env_config": cfg.to_dict(), "rules": rules.to_dict(), "hp": res["hp"], "device": str(device),
           "encoder_record": {k: enc_rec[k] for k in ("checkpoint", "checkpoint_sha256", "source", "best_update",
                                                       "validation")} if enc_rec else None,
           "curve": res["curve"], "best_update": res["best_update"], "best_validation": res["best_validation"],
           "parameter_change": res["parameter_change"],
           "history_augmentation": res["history_augmentation"],
           "validation_actions": {"distinct_joint_actions": len(joint),
                                  "action_freq": (np.bincount(act.reshape(-1), minlength=E.N_ACTIONS)
                                                  / act.size).tolist(),
                                  "constant_policy": len(joint) == 1},
           "diagnostics_last": res["diagnostics"][-1], "architecture": arch, "hashes": hashes,
           "sealed_test_sha256": sealed_sha, "train_seconds": res["seconds"], "wall_seconds": time.time() - t0,
           "software": paths.software()}
    paths.write_json(dest / "result.json", rec)
    rp = dest / "resume" / "state.pkl"
    if rp.exists():
        rp.unlink()
    return rec


def cell_complete(arm_name, fold_id, seed, out=None, env_steps=ENV_STEPS, repeats=REPEATS, enc_root=None) -> bool:
    """A cell counts only if it is a full-budget, sealed, hashed cell of this arm (never a smoke cell) AND its
    saved run identity equals the identity expected now (declared hp, current environment, rules and data, the
    currently adopted encoder): a self-consistent cell from another configuration is not counted."""
    dest = cell_dir(arm_name, fold_id, seed, out)
    p = dest / "result.json"
    if not p.exists():
        return False
    r = paths.read_json(p)
    ok = (r.get("eemarl_version") == VERSION and r["arm"] == arm_name and r["fold"] == fold_id
          and r["rules"] == config()[1].to_dict() and r["env_config"] == config()[0].to_dict()
          and r["seed"] == seed and r["env_steps"] == env_steps and r["eval_repeats"] == repeats
          and r["env_steps_achieved"] == trainer.budget(env_steps, r["hp"])[1] and r["sealed_test_sha256"] is not None
          and (dest / "sealed_test.json").exists()
          and paths.sha_file(dest / "sealed_test.json") == r["sealed_test_sha256"])
    artifacts = {"actor_pt": dest/"actor.pt", "trace_val_dynamic": dest/"traces/val_dynamic.npz",
                 "trace_test_dynamic": dest/"traces/test_dynamic.npz", "diagnostics": dest/"diagnostics.json.gz"}
    if not (ok and all(v.exists() and paths.sha_file(v)==r['hashes'].get(k) for k,v in artifacts.items())):
        return False
    return r.get("run_identity_sha256") == expected_identity(arm_name, fold_id, seed, env_steps, repeats, enc_root)



# ── counterfactual evaluation ────────────────────────────────────────────────────────────────────────────

def run_counterfactuals(arm_name, fold, seed, split, fixed_joint, device="cpu", out=None, enc_root=None,
                        repeats=None):
    """Evaluate the saved policy under every declared condition on `split`. On test, the dynamic condition
    must reproduce the sealed E1 and P1 exactly before anything is accepted; results stay sealed."""
    arm = arms.get(arm_name)
    cfg, rules = config()
    dest = cell_dir(arm_name, fold["fold"], seed, out)
    rec = paths.read_json(dest / "result.json")
    repeats = repeats or rec["eval_repeats"]
    model, enc_rec = registry.load(arm.encoder, fold, seed, device, out_root=enc_root) if arm.encoder \
        else (None, None)
    if paths.sha_file(dest / "actor.pt") != rec["hashes"]["actor_pt"]:
        raise RuntimeError("actor checkpoint integrity failure")
    actor = gmu.build_actor(arm.fusion).to(device)
    actor.load_state_dict(torch.load(dest / "actor.pt", map_location=device))
    bank = R.marl.HistoryBank(model, data.W, device, h_zero=(model is None))
    specs, labels = eval_specs(fold, split, seed, repeats, cfg)
    tables = bank.tables(specs)
    donors_src = P.runs(fold, "train")
    donor_specs = R.specs(donors_src, 0, 1, cfg)
    donor_tables = [bank.table(donor_specs[k % len(donor_specs)]) for k in range(len(specs))]

    conds = {"dynamic": {}, "best_fixed": {"policy": None},
             "random_response": {"intervention": CF.RandomResponse()},
             "knockout_lure": {"rules": replace(rules, lure_redirect=False)},
             "budget_off": {"rules": replace(rules, capacity="unlimited")}}
    if arm.encoder is not None:
        conds["history_zero"] = {"h_mode": "zero"}
        conds["history_shuffled"] = {"h_mode": "shuffled"}
    summaries, hashes = {}, {}
    probe = {} if (split == "val" and getattr(actor, "needs_recent", False)) else None
    from .envs.gate import B
    for name, kw in conds.items():
        r_ = kw.get("rules", rules)
        hdr = _header(arm, fold, seed, split, name, cfg, r_, enc_rec, device)
        if name == "best_fixed":
            rows, tr = EV.evaluate(None, specs, None, cfg, MAX_STEPS, r_, device, policy=B.FixedJointPolicy(
                fixed_joint), labels=labels, header=hdr, trace=True)
        else:
            rows, tr = EV.evaluate(actor, specs, tables, cfg, MAX_STEPS, r_, device,
                                   h_mode=kw.get("h_mode", "normal"), donor_tables=donor_tables,
                                   intervention=kw.get("intervention"), labels=labels, header=hdr, trace=True,
                                   probe=probe if name == "dynamic" else None)
        summaries[name] = EV.summarise(rows)
        if name == "dynamic":
            # must reproduce the cell's own trace byte for byte (npz entries carry a fixed 1980 date); the
            # original trace is never overwritten
            chk = dest / "traces" / f"{split}_dynamic.recheck.npz"
            hashes[name] = TR.save(tr, chk)
            chk.unlink()
            if hashes[name] != rec["hashes"].get(f"trace_{split}_dynamic"):
                raise RuntimeError(f"{dest}: the dynamic condition does not reproduce the cell's {split} trace")
            continue
        hashes[name] = TR.save(tr, dest / "traces" / f"{split}_{name}.npz")
    check = None
    if split == "test":
        sealed = json.loads((dest / "sealed_test.json").read_text(encoding="utf-8"))["summary"]
        check = (summaries["dynamic"]["E1"] == sealed["E1"]) and (summaries["dynamic"]["P1"] == sealed["P1"])
        if not check:
            raise RuntimeError(f"{dest}: the dynamic condition does not reproduce the sealed test E1/P1; "
                               "counterfactual results rejected")
        blob = json.dumps(paths._clean(summaries), sort_keys=True).encode("utf-8")
        paths.write_bytes(dest / "sealed_counterfactual_test.json", blob)
        paths.write_json(dest / "counterfactual_test_record.json",
                         {"conditions": list(conds), "trace_sha256": hashes, "reproduces_sealed": True,
                          "sealed_sha256": paths.sha_bytes(blob), "estimands": CF.ESTIMANDS,
                          "fixed_joint": list(fixed_joint), "repeats": repeats,
                          "cell_run_identity_sha256": rec.get("run_identity_sha256")})
    else:
        if (summaries["dynamic"]["E1"], summaries["dynamic"]["P1"]) != (rec["best_validation"]["E1"],
                                                                      rec["best_validation"]["P1"]):
            raise RuntimeError(f"{dest}: the dynamic condition does not reproduce the validation E1/P1")
        hp_ = None
        if probe and probe.get("decisions"):
            n = probe["decisions"]
            hp_ = {"decisions": int(n), "mean_history_weight_own": probe["own_weight"] / n,
                   "mean_history_weight_borrowed": probe["borrowed_weight"] / n,
                   "mean_history_weight_zero": probe["zero_weight"] / n,
                   "decision_changed_share_borrowed": probe["changed_borrowed"] / n,
                   "decision_changed_share_zero": probe["changed_zero"] / n,
                   "meaning": "same saved state, only the history input (and its recent-error factor) changed; "
                              "open-loop probe along the normal-history validation episodes"}
        paths.write_json(dest / f"counterfactual_{split}.json",
                         {"summaries": summaries, "trace_sha256": hashes, "estimands": CF.ESTIMANDS,
                          "fixed_joint": fixed_joint, "history_probe": hp_})
    return {"conditions": list(conds), "reproduces_sealed": check}


# ── reference policies on the same evaluation episodes ───────────────────────────────────────────────────

REFERENCES = ("none", "random", "best_fixed", "greedy", "planner", "clairvoyant", "clairvoyant_local")
NONDEPLOYABLE = ("clairvoyant", "clairvoyant_local")      # read the next zone and command: privileged heuristics, not optimal bounds
REF_SEED = 700_000


def ref_dir(fold_id, seed, out=None) -> Path:
    return (out or paths.RESULTS) / "references" / fold_id / f"s{seed}"


def reference_identity(fold, seed, split, repeats, fixed_joint):
    """Everything a reference evaluation depends on: environment, rules, the evaluation episodes (with their
    random numbers), the planner's training runs, the fitted fixed joint and the random reference's seed."""
    cfg, rules = config()
    specs, _ = eval_specs(fold, split, seed, repeats, cfg)
    return paths.fingerprint({"fold": fold["fold"], "seed": int(seed), "split": split, "repeats": int(repeats),
                              "env_config": cfg.to_dict(), "rules": rules.to_dict(), "references": list(REFERENCES),
                              "fixed_joint": [int(x) for x in fixed_joint], "random_seed": REF_SEED + int(seed),
                              "specs": list(specs), "planner_train_runs": list(P.runs(fold, "train")),
                              "eemarl_version": VERSION, "execution_code_sha256": paths.execution_code_identity()})


def run_references(fold, seed, split, fixed_joint, out=None, repeats=REPEATS):
    """Reference policies on exactly the arms' evaluation episodes of (fold, seed, split). best_fixed is the
    joint fitted on the fold's training runs (gate, by E1); planner is fitted on the training runs; only the two
    clairvoyant references may read the future (allow_future=True). Test outputs are sealed as for cells."""
    cfg, rules = config()
    from .envs import gate as G
    B = G.B
    specs, labels = eval_specs(fold, split, seed, repeats, cfg)
    pols = {"none": B.NullPolicy(), "random": B.RandomPolicy(REF_SEED + seed),
            "best_fixed": B.FixedJointPolicy(fixed_joint), "greedy": B.ReactivePolicy(cfg),
            "planner": G.TransitionPlanner(P.runs(fold, "train"), cfg),
            "clairvoyant": B.ClairvoyantCoordPolicy(cfg), "clairvoyant_local": B.ClairvoyantLocalPolicy(cfg)}
    dest = ref_dir(fold["fold"], seed, out)
    summaries, hashes = {}, {}
    for name in REFERENCES:
        hdr = {"dataset": "CAM-LDS", "fold": fold["fold"], "family": fold["family"], "arm": f"reference:{name}",
               "seed": seed, "split": split, "condition": name, "deployable": name not in NONDEPLOYABLE,
               "k_capacity": cfg.k_capacity, "env_config": cfg.to_dict(), "rules": rules.to_dict(),
               "fixed_joint": list(fixed_joint) if name == "best_fixed" else None, "eemarl_version": VERSION}
        rows, tr = EV.evaluate(None, specs, None, cfg, MAX_STEPS, rules, policy=pols[name], labels=labels,
                               header=hdr, trace=True, allow_future=name in NONDEPLOYABLE)
        summaries[name] = EV.summarise(rows)
        hashes[name] = TR.save(tr, dest / "traces" / f"{split}_{name}.npz")
    rec = {"eemarl_version": VERSION, "fold": fold["fold"], "seed": seed, "split": split, "repeats": repeats,
           "references": list(REFERENCES), "nondeployable": list(NONDEPLOYABLE), "fixed_joint": list(fixed_joint),
           "random_seed": REF_SEED + seed, "trace_sha256": hashes,
           "identity_sha256": reference_identity(fold, seed, split, repeats, fixed_joint)}
    if split == "test":
        blob = json.dumps(paths._clean(summaries), sort_keys=True).encode("utf-8")
        dest.mkdir(parents=True, exist_ok=True)
        paths.write_bytes(dest / "sealed_test.json", blob)
        rec["sealed_sha256"] = paths.sha_bytes(blob)
    else:
        rec["summaries"] = summaries
    paths.write_json(dest / f"references_{split}.json", rec)
    return rec


def references_complete(fold_id, seed, out=None, repeats=REPEATS) -> bool:
    """Counted only if hashed, sealed, and its identity matches the current configuration and the fixed joint the
    response gate recorded for this fold."""
    dest = ref_dir(fold_id, seed, out)
    p = dest / "references_test.json"
    joint = gate_fixed_joint(fold_id, out)
    if not p.exists() or joint is None:
        return False
    r = paths.read_json(p)
    if r.get("identity_sha256") != reference_identity(fold_by_id(fold_id), seed, "test", repeats, joint):
        return False
    return bool(r.get("eemarl_version") == VERSION and r["repeats"] == repeats
                and list(r["references"]) == list(REFERENCES) and (dest / "sealed_test.json").exists()
                and paths.sha_file(dest / "sealed_test.json") == r["sealed_sha256"]
                and all((dest / "traces" / f"test_{n}.npz").exists() and
                    paths.sha_file(dest / "traces" / f"test_{n}.npz") == r["trace_sha256"][n] for n in REFERENCES))


def counterfactual_complete(arm_name, fold_id, seed, out=None):
    dest=cell_dir(arm_name,fold_id,seed,out)
    rp=dest/'counterfactual_test_record.json'
    if not rp.exists(): return False
    r=paths.read_json(rp)
    if not cell_complete(arm_name,fold_id,seed,out): return False
    cell_identity=paths.read_json(dest/'result.json').get('run_identity_sha256')
    if r.get('cell_run_identity_sha256')!=cell_identity or r.get('fixed_joint')!=gate_fixed_joint(fold_id,out):
        return False
    expected=set(CF.CONDITIONS)
    if arms.get(arm_name).encoder is None: expected -= {'history_zero','history_shuffled'}
    if set(r['conditions'])!=expected or not r['reproduces_sealed']: return False
    sealed=dest/'sealed_counterfactual_test.json'
    if not sealed.exists() or paths.sha_file(sealed)!=r['sealed_sha256']: return False
    return all((dest/'traces'/f'test_{c}.npz').exists() and paths.sha_file(dest/'traces'/f'test_{c}.npz')==h
               for c,h in r['trace_sha256'].items())
