# kypo_third_dataset — EEMARL v3 Step 3 (KYPO verification dataset)

A third, independent Linux-CTF corpus to **verify** the CasinoLimit result: the KYPO shell-command dataset
(Švábenský, Vykopal, Seda, Čeleda, *Data in Brief* 38:107398, 2021; Zenodo record **8136017**, CC BY 4.0).

**Step 3a (this folder) is built, self-tested, and the labelling protocol is FROZEN (2027‑01‑02).** See
[`LABELING_PROTOCOL.md`](LABELING_PROTOCOL.md) for the full specification, the pinned file hashes, and the measured
coverage. Step 3b (step builder, split, world) may now be built against it.

## Get the data (not committed; 402 KB)

    https://zenodo.org/records/8136017/files/data.zip?download=1
    MD5 a11b58d28a4c7d16482e84ed9540e238   SHA-256 f1922981d9e96f8b02ac4e1a4608468189d8fe59a28228c3e0e6be27f4d6f176

Keep it in its own folder (untrusted downloaded data) and run everything with `python -I`, passing the zip path as an
argument.

## Commands

    # coverage audit + the 400-command human sample sheet
    python -I kypo_audit.py PATH/TO/data.zip --out OUTDIR

    # after Apurba and Tushit each fill their column of OUTDIR/sample.tsv, independently:
    python -I kypo_audit.py PATH/TO/data.zip --out OUTDIR --kappa OUTDIR/sample.filled.tsv

    # self-test (fast part needs no zip)
    python -I test_kypo.py PATH/TO/data.zip
    python -I test_kypo.py --fast

## What is here

| File | What it does |
|---|---|
| `kypo_source.py` | reads the zip: integrity check, topology check, UTC time order, zone by IP. Reads only. |
| `kypo_label.py` | the rule labeller (command → set of CasinoLimit's 66 ATT&CK techniques). FROZEN 1.1. |
| `kypo_crosscheck.py` | independent AI cross-check of the rule (exploratory, NOT frozen, NOT human κ). |
| `kypo_audit.py` | label-coverage audit, the stratified 400-command sample, and Cohen's κ. |
| `test_kypo.py` | 25-check self-test (determinism, zone rule, vocabulary, κ maths, sample size). |
| `LABELING_PROTOCOL.md` | the frozen protocol (status, pinned hashes, revision log). |

### Step 3b-i — corpus in CasinoLimit format (built, self-tested 24/24)

| File | What it does |
|---|---|
| `kt_build.py` | builds `out/steps.jsonl` + `out/vocab.json` in CasinoLimit's schema; maps KYPO hosts to the four world zones (attacker→start, server→bastion, client→meet, unused→intranet). |
| `kt_split.py` | the trainee split (K=5), round-robin stratified by training so every fold spans all 7 trainings. |
| `kt_corpus.py` | loads the corpus and yields `cl_world.runs()`-shaped runs (`{id, scenario, group, commands, positions, goal}`). |
| `test_kt.py` | 24-check self-test (schema, vocab = CasinoLimit order, fold partition, determinism, world-run shape). |
| `out/` | the built corpus: `steps.jsonl` (267 runs / 21,108 steps), `vocab.json`, `BUILD.json`. |

Build: `python -I kt_build.py PATH/TO/data.zip out` — then `python -I test_kt.py PATH/TO/data.zip`.

### Step 3b-ii — deployable-headroom gate (built, smoke-tested)

`kt_headroom.py` runs the frozen CL-D1.0 headroom ladder (`Temarl_Test_v1_L1/baselines_cmd.ladder / .headroom`)
UNCHANGED on the KYPO runs — no training, no frozen file edited. Per fold it fits the deployable `best_fixed` joint on
the select runs and evaluates every rung (null, static_best, random, best_fixed, reactive, clairvoyant_local,
clairvoyant_coord) on the test runs; `headroom = clairvoyant_coord (privileged, sees the command + coordinates) −
best_fixed (deployable floor)`, and `coordination_value = clairvoyant_coord − clairvoyant_local`. The privileged
ceiling is an upper bound, not a deployable policy, so positive headroom marks a ceiling gap, not a guaranteed
learner gain. The world has no attacker goal (like CasinoLimit's frozen world), so there is no P1 here — the P1 gate
needs a trace-grounded goal and is a separate step.

    python -I kt_headroom.py --smoke                 # 1 fold, 8+8 runs, ~7 s (local check)
    python -I kt_headroom.py --fold K1 --out results_headroom   # one fold -> jobs/K1.json (heavy: 6^4 joint search)
    python -I kt_headroom.py --aggregate --out results_headroom # the 5 jobs -> KT_HEADROOM.json / .md

The full per-fold run is heavy (best_fixed searches 6^4 = 1296 joints on each fold's select runs); run the five folds
across PC 1 / PC 2, then aggregate.

### Step 3b-ii (option b) — deployable learner capture (built, smoke-tested)

`kt_train.py` trains the frozen CL-D1.0 MAPPO / IPPO learner (`mappo_cmd`, via `cl_world`) on KYPO, arm `NoHistory`
(no encoder — KYPO has no pretrained CL-1.0 encoder), and measures how much of the privileged ceiling a DEPLOYABLE
policy reaches: `capture = (learner_dwell − best_fixed) / (clairvoyant_coord − best_fixed)`, on the **validation**
split only (the test split is NOT opened; the references come from the committed `results_headroom/jobs/K*.json`).
MAPPO has a central critic (coordination); IPPO does not. Heavy (RL) — run on PC 1 / PC 2 GPU.

    python -I kt_train.py --smoke                                          # tiny CPU check, ~8 s
    python -I kt_train.py --fold K1 --learner MAPPO --seed 0 --env-steps 500000 --device cuda --out results_learner
    python -I kt_train.py --capture --out results_learner                  # cells -> CAPTURE.md / .json

`cl_ladder.py` runs the same headroom ladder on CasinoLimit's own runs (the apples-to-apples comparator for
`kt_headroom`); see `results_cl_ladder/KT_HEADROOM.md`.

## Not built yet

The P1 gate (a trace-grounded goal applied to KYPO, as `v3_goal` does for CasinoLimit), and — only on instruction — a
frozen confirmation opened once, like CasinoLimit.
