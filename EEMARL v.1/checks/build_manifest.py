# -*- coding: utf-8 -*-
"""Write SOURCE_MANIFEST.json: every borrowed component with path, last Git commit, SHA-256 and retained
behaviour. Run from anywhere:  python "EEMARL v.1/checks/build_manifest.py"  (add --check to compare only).
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eemarl import paths as X  # noqa: E402

# (path relative to the repository, role, retained behaviour)
SOURCES = [
    ("camlds_real_full_arch/env_cmd.py", "environment D1.0 (imported, subclassed)",
     "Inherited replay, observation layout, goals; response step replaces deployment and capacity semantics"),
    ("camlds_real_full_arch/mappo_cmd.py", "PPO machinery (imported)",
     "Critic, ValueNorm, compute_gae, clipped_policy_loss, HistoryBank, Episodes, critic_dim, critic_input and HP "
     "used unchanged; actor replaced by gated fusion; concat diagnostic capacity matched; value output rescaled on normalizer update"),
    ("camlds_real_full_arch/run_d1.py", "D1.0 runner (imported)",
     "setting(None) = EnvConfig(reward='proposal'); specs(); load_encoder() checks a checkpoint against its "
     "recorded validation BCE; VAL_SEED 100000, TEST_SEED 200000"),
    ("camlds_real_full_arch/pipeline.py", "data access (imported)", "runs(fold, split), ordered_folds('frozen'), checkpoint()"),
    ("camlds_real_full_arch/spec_d1.py", "freeze check (imported)", "require() refuses changed pinned D1.0 files"),
    ("camlds_real_full_arch/SPEC_D1.json", "D1.0 pinned hashes (read)", "unchanged"),
    ("camlds_real_full_arch/d1_data.py", "recorded positions, goal flags, scenarios (imported via pipeline)", "unchanged"),
    ("camlds_real_full_arch/gate_d1.py", "reference planner (imported)", "historical reference only; response policies implemented in eemarl.envs.gate"),
    ("camlds_real_full_arch/evaluate_d1.py", "statistics (imported)",
     "bootstrap_ci (10,000, seed 20261103), wilcoxon_p, holm, contrast unchanged"),
    ("Temarl_Test_v1_L1/baselines_cmd.py", "reference policies (imported)",
     "NullPolicy, RandomPolicy, FixedJointPolicy, ReactivePolicy, ClairvoyantLocalPolicy, ClairvoyantCoordPolicy"),
    ("Temarl_Test_v1_L1/thesis_system/temarl_v2/policy.py", "gated fusion (imported by path)",
     "GatedFusionTrunk unchanged: z = g*a + (1-g)*b, a = state branch, b = history branch, gate bias 2.0"),
    ("Temarl_Test_v1_L1/thesis_system/temarl_v2/d3fend_payoff.py", "payoff table (imported via env_cmd)", "unchanged"),
    ("Temarl_Test_v1_L1/encoders_cmd.py", "H_DIM (imported via mappo_cmd)", "unchanged"),
    ("Temarl_Test_v1_L1/_frozen.py", "frozen path setup (imported via env_cmd)", "unchanged"),
    ("TRR_WORKS/thesis_version_2310_markov_useful/mappo.py", "last verified gated actor (reference, not imported)",
     "Actor wiring copied: GatedFusionTrunk(LOCAL_DIM, H_DIM, gate_bias=2.0, sighted_idx=O_SIGHTED) + head "
     "Linear(64,64)-ReLU-Linear(64,6), orthogonal gains sqrt(2), 0.01; confidence input off"),
    ("temarl_marl/mappo.py", "v7 gated actor (reference, not imported)", "same wiring as above"),
    ("camlds_encoder/variants.py", "encoders (imported)", "build_variant, train_variant (validation every 64 updates, patience), numpy_logits"),
    ("camlds_encoder/data.py", "fold data (imported)", "folds(), fold_data(), W = 16"),
    ("camlds_encoder/port.py", "labels, BCE (imported)", "NT = 81, LABELS, Mx.bce"),
    ("camlds_encoder/out/budget.json", "patience rule (read)", "shared_patience 16, chosen on validation pilots from {16, 32, 64}"),
    ("camlds_encoder/out_test/STAGE1_RESULTS.json", "opened encoder prediction test (read, never re-scored)", "Table 1 source"),
    ("deception_comparison/track_a_our_env/common.py", "adapted-baseline interface (reference)", "load_world, evaluate, summary"),
    ("deception_comparison/d1_2/run_d12.py", "adapted-baseline interface (reference)", "config, specs, world_folds"),
    # transitive dependencies found by tracing every repository file imported or opened during the test suite
    # (2026-12-05; the clean-checkout check failed without camlds_real and idea01_kuwano)
    ("Temarl_Test_v1_L1/command_data.py", "command corpus loader (imported via env_cmd / pipeline)", "unchanged"),
    ("Temarl_Test_v1_L1/metrics_cmd.py", "D1.0 metric helpers (imported via run_d1)", "unchanged"),
    ("Temarl_Test_v1_L1/study_spec.py", "study constants (imported)", "unchanged"),
    ("Temarl_Test_v1_L1/train_cmd.py", "encoder training constants (imported via variants)", "BATCH_SIZE, VAL_EVERY, MIN_DELTA unchanged"),
    ("Temarl_Test_v1_L1/thesis_system/temarl_v2/env_v2.py", "zones (imported via env_cmd)", "ZONES, DEFENDED_ZONES unchanged"),
    ("Temarl_Test_v1_L1/thesis_system/temarl_v2/vocab_v2.py", "technique vocabulary (imported via env_cmd)", "unchanged"),
    ("Temarl_Test_v1_L1/thesis_system/temarl_v2/payoff_frozen.json", "frozen payoff table (read)", "unchanged"),
    ("Temarl_Test_v1_L1/thesis_system/data/camlds_commands.json", "CAM-LDS command data (read)", "recorded fact, unchanged"),
    ("Temarl_Test_v1_L1/thesis_system/data/camlds_grounding.json", "CAM-LDS grounding (read)", "unchanged"),
    ("Temarl_Test_v1_L1/thesis_system/data/camlds_grounding_verified.json", "CAM-LDS grounding, verified (read)", "unchanged"),
    ("camlds_real/split_spec.py", "fold split specification (imported)", "protocol 1.0 splits unchanged"),
    ("camlds_real/build_sidecar.py", "window sidecar (imported via data)", "unchanged"),
    ("camlds_real/reconcile_attackmate.py", "AttackMate reconciliation (imported)", "unchanged"),
    ("camlds_real/out/steps.jsonl", "CAM-LDS command steps (read)", "recorded fact, unchanged"),
    ("camlds_real/out/vocab.json", "81-label vocabulary (read)", "unchanged"),
    ("camlds_real/out/scan/ATTACKMATE_ALL.jsonl", "AttackMate execution records: recorded zones (read)", "recorded fact, unchanged"),
    ("camlds_real/out/sidecar/steps_link.jsonl", "step links (read)", "unchanged"),
    ("idea01_kuwano/spec.py", "frozen protocol 1.0 constants (imported via build_sidecar)", "WINDOW 16, excluded folds unchanged"),
]


def gmu_class_hash() -> str:
    src = X.POLICY_PY.read_text(encoding="utf-8")
    m = re.search(r"class GatedFusionTrunk.*?(?=\n# \S+ Agent network|\nclass AgentNet)", src, re.S)
    if not m:
        raise RuntimeError("GatedFusionTrunk not found in " + str(X.POLICY_PY))
    return hashlib.sha256(m.group(0).encode("utf-8")).hexdigest()


def encoder_records_digest() -> dict:
    out = {}
    for arch in ("allpos", "gru_allpos", "lstm_allpos"):
        files = sorted((X.ENCODER_OUT / "variants" / arch).glob("*/s*/result.json"))
        h = hashlib.sha256()
        for f in files:
            h.update(f.relative_to(X.REPO).as_posix().encode())
            h.update(X.sha_lf(f).encode())
        out[arch] = {"records": len(files), "digest_sha256": h.hexdigest()}
    return out


def build() -> dict:
    rows = []
    for rel, role, kept in SOURCES:
        p = X.REPO / rel
        if not p.exists():
            raise FileNotFoundError(rel)
        rows.append({"path": rel, "role": role, "commit": X.git_commit(p), "sha256_lf": X.sha_lf(p),
                     "retained_behaviour": kept})
    return {"generated_by": "EEMARL v.1/checks/build_manifest.py", "repository_head": X.git_commit("."),
            "hash_convention": "SHA-256 of the file bytes with CRLF replaced by LF",
            "gated_fusion_class_sha256": gmu_class_hash(),
            "encoder_records": encoder_records_digest(), "sources": rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="compare with the saved manifest; write nothing")
    a = ap.parse_args()
    new = build()
    path = X.ROOT / "SOURCE_MANIFEST.json"
    if a.check:
        old = X.read_json(path)
        old_by = {o["path"]: o["sha256_lf"] for o in old["sources"]}
        new_by = {r["path"]: r["sha256_lf"] for r in new["sources"]}
        bad = [k for k in sorted(set(old_by) | set(new_by)) if old_by.get(k) != new_by.get(k)]
        bad += ["GatedFusionTrunk"] if new["gated_fusion_class_sha256"] != old["gated_fusion_class_sha256"] else []
        bad += [k for k in new["encoder_records"] if new["encoder_records"][k] != old["encoder_records"].get(k)]
        print("manifest check:", "PASS" if not bad else "FAIL " + ", ".join(bad))
        raise SystemExit(1 if bad else 0)
    X.write_json(path, new)
    print(f"wrote {path} ({len(new['sources'])} sources)")


if __name__ == "__main__":
    main()
