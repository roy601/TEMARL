# GAN–DQN Smart-Grid Cyber Deception: Objective A Reproducibility Report

**Scope:** Tables 2, 3, 5, 7 only | **Decision:** All four BLOCKED for faithful numerical reproduction | **Package:** CODE-INCOMPLETE for faithful experiments, executable audit and author-original diagnostic.

## 1. Executive summary

I audited the supplied 18-page paper, exact supplied source archive and reproduction prompt. The published values were verified visually from PDF pages 11 and 14 and frozen before the diagnostic. All 28 numerical outcome targets are accounted for; none is MATCH, CLOSE or NO MATCH because none could be faithfully attempted. The primary blockers are experimental-definition and outcome-generation mismatches rather than simply limited training time. The archive can regenerate synthetic data and train one full GAN/DQN policy, but does not faithfully implement the baseline/ablation policies, attack clock, MTTC, critical-service recovery, longitudinal DUS and ASR exposure measure described or required by the paper.

A reduced author-original diagnostic actually ran on CPU and generated 600 flows, GAN and DQN checkpoints, 18 evaluation episodes and four diagnostic tables. It is **not** a successful reproduction, independent replication, Level 1 equivalent experiment or Level 2 faithful attempt. It is an author-software execution diagnostic only. No full experiment ran: more training cannot repair the underlying definitions. The tests validate package integrity and specific diagnostic properties, not missing scientific functionality. No values were tuned to published targets. No TEMARL experiment performed.

| Table | Inputs available? | Faithful implementation complete? | Faithful smoke/full? | Author smoke? | MATCH/CLOSE/NO MATCH/NOT ATTEMPTED | Final status |
|---|---|---|---|---|---|---|
| 2 | Partial | No | No/No | Yes, invalid proxies and heuristic ablations | 0/0/0/12 | BLOCKED |
| 3 | Partial | No | No/No | Yes, invalid clock and baseline policies | 0/0/0/10 | BLOCKED |
| 5 | Partial | No | No/No | Yes, derived multipliers, not time experiments | 0/0/0/3 | BLOCKED |
| 7 | Partial | No | No/No | Yes, final-state proxy | 0/0/0/3 | BLOCKED |

Acceptance answers: (1) Can extract ZIP and independently regenerate faithfully measured results for all four tables without writing core code? **NO**. Can rerun the audit and author diagnostic using supplied original archive? **YES**. (2) Are all four original experiments faithfully reconstructable from recovered evidence? **NO**. (3) All four actually validated within frozen tolerances? **NO**. (4) Fair TEMARL comparison direction feasible now? **NO, not established**; B2 conditionally feasible once original environment/protocol is recovered. No comparator eligibility or superiority claim.

## 2. Actual diagnostic execution and results

Executed command (Linux, CPU): `python run.py --mode author_original --profile smoke --author-zip /mnt/data/GAN-DRL-Cyber-Deception-for-Resilient-Smart-Grid-Network-Defense-main.zip --output /tmp/author_diagnostic`. Three subprocesses executed source data_pipeline.py, train.py and evaluate.py with generated frozen diagnostic config. Exit codes 0/0/0; durations 1.407s, 5.193s, 5.695s (12.295s subprocess total). Linux Python 3.13.5, torch 2.10.0+cpu, CUDA unavailable. Full environment metadata in `results/environment.json`.

- Seed 42; 32 nodes, 76 links, 600 flows, split 420/90/90. Source train/eval nevertheless use combined 600-row dataset. GAN 2 epochs, 128 generated vectors, final KL estimate 7.212618 (configured threshold .08 not attained); final G loss .826523, D loss 1.273927. No claim of GAN convergence. DQN trained 3 ×120 steps with batch 16, finite positive mean losses .330969, .164490, .123257, best episode reward 84.074049, final epsilon .985075. One full checkpoint selected by best training episode reward; evaluation loaded it. No independent seed aggregation.
- 9 labelled models/variants × 2 evaluation seeds (11 and 23), each 120 steps; full variant and proposed baseline use same trained policy. The original evaluator outputs falsely labelled s/h for author proxy results; below I relabel MTTC/RRL to steps and DUS hours to labels. Table 5 first two rows are derived, not measured. Table 7 is proxy %, not exposure reduction. All comparisons below are informational side-by-side, not validity tests. Each faithful target in comparison CSV is NOT ATTEMPTED with generated-value field blank, not zero. No relative/absolute differences or CIs calculated for invalid cross-estimand comparisons. Diagnostic summary includes source sample SD/CI across only two evaluations, not independent training-seed uncertainty.

### Table 2 — published vs author-original diagnostic (NOT ATTEMPTED faithfully)

| Variant | Published MTTC s / FPR % / RRL s | Diagnostic MTTC step / FPR proxy % / RRL step |
|---|---|---|
| DRL-only | 33.2 / 10.8 / 31.5 | 52.0 / 0.0 / 54.6667 |
| GAN + DRL | 52.6 / 7.2 / 22.4 | 120.0 / 0.0 / 120.0 |
| DRL + Deception | 61.3 / 5.6 / 18.9 | 17.625 / 0.0 / 120.0 |
| Full model | 78.6 / 3.4 / 12.7 | 81.8333 / 18.0797 / 63.5 |

No legitimate ranking inference: three ablations use heuristics; full uses reduced learned checkpoint; GAN is not driving actual attacks. Author FPR counter can double-count benign actions. The apparent numerical proximity of 81.8333 steps to 78.6 s is not a match.

### Table 3 — MTTC

| Model | Published mean ± SD (s) | Diagnostic mean ± SD (steps) |
|---|---:|---:|
| Static IDS | 17.4 ± 2.1 | 120.0 ± 0.0 |
| Anomaly Detector | 28.9 ± 3.3 | 120.0 ± 0.0 |
| Non-adaptive DRL | 33.2 ± 2.8 | 52.0 ± 25.4558 |
| Randomized Deception | 37.5 ± 4.0 | 31.0 ± 7.0711 |
| Proposed GAN-DRL | 78.6 ± 3.2 | 81.8333 ± 53.9758 |

Static IDS reached horizon because no successful attacks in both episodes; not a measured attack duration. Diagnostic rank (higher step proxy for static/PCA than proposed) differs from paper's ranking and is not a valid comparator. SDs over two evaluations not independent training seeds.

### Table 5 — DUS

| Published time | Published DUS | Diagnostic proxy | How produced |
|---|---:|---:|---|
| 1 h | 0.45 | 0.3665 | 0.58 × final proxy |
| 2.5 h | 0.62 | 0.4991 | 0.79 × final proxy |
| 5 h | 0.78 | 0.6318 | Final 120-step mean proxy |

No longitudinal simulation, no per-decoy duration or confidence. Values are actual author-code outputs, not independent time observations.

### Table 7 — ASR

| Model | Published reduction % | Diagnostic proxy % |
|---|---:|---:|
| Static IDS | 0 | 31.6406 |
| DRL-only | 27.80 | 27.1876 |
| GAN-DRL | 61.40 | 85.1562 |

Source proxy produces nonzero static baseline. The observed DRL-only numerical proximity is not a match because the denominator and algorithm differ.

### Actual integrity tests

`python -m pytest -q`: **9 passed in 0.84s**. Tests verify frozen hash integrity, all 28 unique targets and count per table, empty scientific generated fields, blocked full CLI exit 2, diagnostic execution and file hashes, topology and disjoint CSV splits, training loss/checkpoint existence, 18 raw runs and DUS multipliers, observed double-count/horizon/static proxy defects. These are not comprehensive tests of missing original scientific algorithms or metric fixtures. The source's actual generated flows, per-episode aggregates, training logs, checkpoint hashes, and first proposed trace are included; there is no complete immutable per-attack timestamp ledger, so none is fabricated. Raw `proposed_trace.csv` is not an attack start/end ledger. Full scientific results directory deliberately absent.

## 3. Provenance, full audit, frozen decisions and implementation status


# Provenance

Ramaraj, R. & Govindasamy, U. (2026). Self-adaptive cyber deception and resilient network defense via adversarial environment simulation. Scientific Reports 16, 30280. DOI: 10.1038/s41598-026-59245-9. Received 16 Dec 2025; accepted 18 Jun 2026 (p.17). 18 pages, printed page numbers equal PDF pages.

- `s41598-026-59245-9.pdf` SHA-256 `35b11bde294f278df9ba59ed2682abcebc9a5b31b3d4b72723c4093cafde3be5`
- `TEMARL_GAN_DQN_Tables_2_3_5_7_Reproduction_Prompt(1).md` SHA-256 `f8bdc57a2049a5fc4ef53ded0554a6153e69b91361dbf9e57702444fda1b69bd`
- `GAN-DRL-Cyber-Deception-for-Resilient-Smart-Grid-Network-Defense-main.zip` SHA-256 `e5520fa141e944e2241393319c70b26dccfc18af54b5b9a5ff02439977feee58`

ZIP comment `efaf78ce617df9f666e0d70bdeee6e73b2661f21`; config/zenodo metadata v1.0.0. Public release https://github.com/rajeshwariramaraj8-cloud/GAN-DRL-Cyber-Deception-for-Resilient-Smart-Grid-Network-Defense/releases/tag/v1.0.0 shows signed commit prefix efaf78c, consistent with ZIP comment; full byte-level public release equivalence not verified. Repository main listing has same named files; no license file in archive. No source redistribution in this package; supply exact original ZIP. Paper p.16 links https://doi.org/10.5281/zenodo.20697834; DOI and Zenodo record inaccessible during check. Nature individual table URLs and PDF endpoint inaccessible; uploaded rendered PDF pages 11 and 14 verified. No additional checkpoints, fixed datasets or logs recovered.

Inventory: `reference/author_inventory.csv` (all 11 files, sizes, SHA-256). Original archive unchanged.


# Reproducibility audit (pre-run evidence, with diagnostic observations separated)

**GO / BLOCKED / NO-GO:** no faithful table is GO. All four are BLOCKED pending essential evidence; no claim that original experiments are impossible in principle. A reduced author-original diagnostic is GO only as a software test. This audit cites original source line numbers (not modified copies) and printed PDF pages, which coincide with PDF pages. The complete source inventory and hashes are in `reference/author_inventory.csv`.

## Paper vs source

- Paper pp.3–4 Eqs.1–4: graph transitions, deception ratio, GAN and Bellman objective; pp.5–6 Eqs.5–9: GAN feature vectors, 64-dimensional Gaussian latent input, distribution divergence, entropy-dependent adversarial injection; pp.7–8 Eqs.10–14: state, actions, multi-objective reward, Q learning and exponential exploration. pp.9–10 Eqs.15–16: resilience and adaptation momentum. Paper pp.10–11: 32 nodes, 76 links, four zones, SCADA master, 100 ms telemetry, 20,000 cycles (~5h); paper p.12 discusses 3000 training episodes. Figures 1–4 describe architecture, not precise runnable transition rules. Figures 5–9 are supporting qualitative plots, not independent raw logs.
- `config.yaml` specifies 32 nodes/76 links/4 zones, 64 features, 12,000 flows (68/32 nominal benign/adversarial), train/validation/test 70/15/15, seed 42, 10 evaluation seeds. Topology generator `SRC/data_pipeline.py:80–154`: connected ring plus random links, shuffled roles, assigned criticality and sampled vulnerability/latency/bandwidth. `:224–451`: feature generation is simulated, not external benchmark traces; `:452–490` generates and shuffles rows into splits. `:493–506` excludes label and metadata from features. `:523–575` statistical report describes local synthetic features; no supplied CICIDS2017/UNSW-NB15 data or alignment artifacts. The generator can regenerate a distribution under its own config; not established as the exact original experimental distribution. Paper p.16 data available on request, source release separately linked.
- `SRC/train.py:85–103,129–270` uses malicious training rows and scaler, generates GAN vectors (config: latent 64; G/D hidden 128/256/128, LeakyReLU, dropout .2, Adam .0002, 80 epochs, batch 128, 6000 samples). `:271–382` trains one full agent only. DQN config: state 96, 6 actions, hidden 256/128/64, gamma .97, Adam .0005, 3000×120 steps, replay 50k, batch 128, target interval 100, epsilon .995 multiplicative, min .05. `SRC/models.py:361–389` uses online argmax and target evaluation (Double-DQN-style target, differing from paper Eq.13), Huber loss and gradient clipping; warmup setting not consumed. Reward config includes utility 1, compromise 1.4, deception .9, false alarm .45, recovery .7, disruption .85. Source `_compute_reward` at `SRC/smartgrid_env.py:769–808` implements additional penalties/bonuses. Paper gives conceptual weights but not a full transition schedule. Exact original checkpoint selection and validation policy not documented.
- `SRC/smartgrid_env.py:117–158` defaults to the **full** dataset, fits means/stds from that file. `SRC/train.py:280–288` and `SRC/evaluate.py:218–226` do not specify train/test paths: DQN training and evaluation overlap, no held-out evaluation. GAN training and PCA fit use train.csv, so do not assert GAN fit itself used test rows. `:245–286` randomly chooses a contiguous cursor and cycles over dataset rows. GAN vectors contribute only five summary features to observation (`:323–350`); `_current_flow` does not inject them, `_estimate_threat_score` adds a GAN-mode constant (`:457–463`). This is not Eq.9 entropy-dependent attack generation. `:583–633` probabilistic target compromise and decoy capture; no attack-start ledger, no persistent attack paths, no equivalent graph-edge propagation clock. `:484–581` mitigation and decoy/quarantine actions; decoys can overwrite existing nodes and no explicit matched resource budgets. DIM (`:677–768`) changes resilience and recovers nodes; does not establish critical-service recovery or exact paper topology schedule.
- Source `SRC/evaluate.py:208–226` evaluates only `max_steps_per_episode` (120), not paper 20,000. No validated mapping from a flow step to seconds. 20,000 cycles over 5h suggests ~0.9s/cycle if exactly five hours, while 100 ms telemetry is a different interval; neither establishes event-clock semantics. Do not assume seconds = steps. `:243–264` runs one evaluation episode per seed; `:594–685` loads one checkpoint shared across ten evaluations and full ablation; this is not ten independently trained seeds. `:288–339` computes sample SD and t CI across evaluation rows, not training-seed aggregates. Seed-dependent RNG consumption differs across methods, so same seed does not guarantee paired attack realizations beyond flow selection.

## Table 2 — BLOCKED (12 cells)

Paper p.11 Table 2 and Eqs.17–20 pp.11–12; four ablations. Source `SRC/evaluate.py:658–685`: only full variant gets learned policy; other three set `policy=None` and `:178–191` dispatch heuristics. GAN+DRL no deception uses the same threshold policy as DRL-only with GAN flag modifying threat score. Source `SRC/train.py:280–288` trains only full model. No separately trained checkpoints or original ablation learning protocol. Disabling deception remaps action inside `_apply_action` (`:497–503`) but original action still passed to detection/reward, not a clean ablation. Full adds DIM as well; component effects not individually isolated.

**MTTC:** paper Eq.17 averages successful-attack compromise time minus attack initiation. Source `SRC/smartgrid_env.py:883–895` averages stored node compromise step since episode start; repeated successful compromises count without new timestamps (`:626–631`), recovered or quarantined nodes clear timestamps (`:575–581,730–742`), fallback is episode horizon for no or no retained events. No successful-attack event IDs, start times, seconds or immutable ledger. Cannot recover paper estimand by simply multiplying by a constant.

**FPR:** paper Eq.18 FP/(FP+TN). Source `:382–390,854` matches ratio, but `_apply_action` also increments FP for benign quarantine (`:523–532`); the same benign sample is still classified once in `step`, so total predictions can exceed steps. Threat score directly uses `label` (`:457–459`), and action condition uses `is_attack` (`:527`), invalidating realistic detector comparisons. Detection threshold 0.5 common to source irrespective of classifier; PCA action is based on reconstruction error, not counted PCA decisions. Zero denominator silently floored to one. One ground-truth classification event and a separate action cost are required; original alert conventions absent.

**RRL:** paper Eq.20 averages time from critical service disruption to recovery. Source `:575–581` treats quarantine as recovery, `:730–742` records node-state resets; `:857` assigns horizon if no recovery. No service identity, restoration verification, criticality restriction or censor policy. Fixing this requires essential event semantics. No faithful numeric cells attempted.

## Table 3 — BLOCKED (10 cells)

Paper p.11 baseline definitions and p.14 Table 3. Table 3 explicitly says Std Dev. Static IDS is specified as Snort signature engine; source `SRC/smartgrid_env.py:929–930` uses threshold 0.65 on label-influenced score, not Snort or documented rules. PCA is genuine train-on-benign PCA (`SRC/evaluate.py:124–175`), but common detection/environment and MTTC problems persist. Non-adaptive DRL specified Q-learning; `:615–621` passes None; `SRC/smartgrid_env.py:937–942` uses thresholds 0.72/0.55. Random deception (`:932–935`) uses fixed .15 probability but original resource comparability is unspecified. `SRC/evaluate.py:84–107` missing GAN sample or DQN checkpoint emits warning and continues; proposed heuristic at `SRC/smartgrid_env.py:944–953`. A faithful run must fail on missing/mismatched checkpoint, not substitute this policy. The observed diagnostic did load a newly trained full DQN; other variants remain heuristics. Exact baseline code and attack clock missing; all 10 primary cells blocked.

## Table 5 — BLOCKED (3 cells)

Paper Eq.19 p.12 averages delta_j(t) × beta_j(t) over Z active decoys; delta is attacker confidence misattribution, beta time under attack. Neither exact normalized duration, per-decoy belief distribution, zero-decoy treatment, aggregation across runs, nor whether snapshots versus separate time windows is specified. Table 5 p.14 lists 1/2.5/5h, no separate baseline rows; proposed model inferred. `SRC/smartgrid_env.py:897–909` computes 0.65 capture fraction + 0.35 state-count entropy (clipped); not Eq.19. `SRC/evaluate.py:492–501` uses final mean ×0.58, ×0.79, ×1.0. These are formulaically derived values, not longitudinal measurements. They must never be used as reproduced DUS or TEMARL E1. Need genuine longitudinal ledger and original utility normalization.

## Table 7 — BLOCKED (3 cells)

Paper p.14 Table 7 gives reduction by method, not by scenario. No operational reference exposure, measurement unit, denominator or ASR equation in paper. Source `SRC/smartgrid_env.py:911–916`: clip(.65×decoy fraction + .45×quarantine fraction − .35×compromised fraction + .25×deception level,0,1). This is a proxy, not measured change in reachable services/vulnerable assets/paths, and does not guarantee static IDS = 0. Source `SRC/evaluate.py:517–531` averages proxy percentages. A baseline-referenced reduction requires matched exposure at start/after defense and zero-denominator policy; do not invent either. Missing genuine DRL baseline also blocks. Not equivalent to TEMARL P1.

## Integrity and public recovery

Archive has no datasets, trained checkpoints, training/eval logs, tests, standard, Snort configuration or license. Config contains target values under expected_reference_outputs; source reads them in `SRC/evaluate.py:405` comparison routine, not found in training or simulation. Runner strips that section even for diagnostic. No evidence of target overwrite in inspected table builder, but its DUS multipliers invalidate intermediate points. Bash launcher uses lowercase `src/` while archive contains uppercase `SRC/`; fails on case-sensitive filesystems. Runner invokes correct paths without modifying files. Public GitHub release and main listing verified; Zenodo record/DOI unavailable, direct Nature table pages unavailable. Relevant literature referenced in paper (e.g. Nguyen & Reddi 2023 survey; Dutta et al. adversarial uncertainties; NASimEmu and PenGym) is not an identified exact implementation of the missing baselines; no arbitrary imported agent can establish equivalence. External baseline literature was not exhaustively retrieved; original code/definitions remain required.

## Required recovery before faithful GO

Exact original evaluation scripts/commit, fixed generated inputs or complete generator provenance, original Snort rules, individually trained baseline/ablation configs and weights, original training/evaluation partitions and seeds, 20,000-cycle timestamped attack and service event model, DUS per-decoy confidence/duration normalization, and ASR exposure definition/denominator. Once available freeze the completed protocol, implement verified event metrics, independent policy training, paired scenario tapes, checkpoint identity and 10 training seeds, and test with hand-computed fixtures. All four tables remain blocked now; no target-matching fixes made.


# Frozen decisions — before diagnostic runs

Primary interpretation: faithful only when paper estimands and documented experimental inputs can be reconstructed; no substitution of author proxies. All four tables BLOCKED before training. Target registry has 28 outcome cells (time values are coordinates, not outcomes). Table 3 explicitly reports SD, not SE/CI. Table 5 does not label a method; proposed is inferred from p.14 discussion and evaluator. Table 7 contains methods, no scenario column. Table 2 RRL is resilience recovery latency.

Prospective tolerance (not applied to invalid diagnostics): MTTC/RRL means ±1 s, MTTC SD ±0.5 s; FPR ±0.5 percentage points; ASR ±1 pp; DUS ±0.02 score units. These are modest absolute deviations above reporting precision, not fitted to outcomes; SD tolerance is separate from mean. CLOSE = >1 to <=2 times tolerance, NO MATCH >2 times. Exact displayed rounding is a secondary check (use source precision, e.g. Table 7 0%, 27.80%, 61.40%). Zero reference has undefined relative difference. No tolerance can establish agreement when definitions differ. No post-run adjustment.

If original semantics become available: use paper Eq.17 per successful attack with start and compromise timestamps, document no-success policy; Eq.18 one classification per observation, Eq.19 per-decoy misattribution × duration with normalization documented, Eq.20 critical service disruption-to-restoration. ASR requires original comparable exposure denominator. No arbitrary clock or weights. Ten separate training seeds from author config [11,23,37,42,59,71,83,97,109,131] reserved for future faithful runs; paired disjoint scenario seeds must be established when protocol recovered. Report t-based CI and sample SD over independent training-seed aggregates, not correlated steps. No faithful configuration is asserted because essential parameters unavailable.

Diagnostic profile only: source code unmodified, seed 42, 600 traffic rows, 2 GAN epochs, 128 generated vectors, 3 DQN episodes × 120 steps, batch 16/warmup 16, two evaluation seeds 11 and 23. Same graph size. CPU, single thread. This intentionally exercises the released implementation; no claim of numerical validation, and no model selection using published values. Full profile refuses blocked targets. No equivalent redesign undertaken.


# Changes

- Original archive bytes preserved by user; no author source included or edited. Archive SHA checked before extraction; source is extracted into a new output directory.
- Added audit, frozen reference registry, explicit fail-closed faithful runner, and diagnostic-only runner. Corrected path case by invoking `SRC` directly; smoke overrides documented before run; stripped target reference config section. No algorithm/metric modifications.
- Author-original smoke results retained, including generated dataset, models, raw per-episode aggregates, first proposed trace, logs, diagnostic tables and hashes. Tables 4/6 removed as separate targets after author evaluator produced them internally. Original code output filenames may say seconds/hours; those labels are not validated.
- No faithful/equivalent algorithm implementation, no uv lock, no CUDA or Windows validation, no full/resume support for blocked scientific tasks. Missing essentials are described in AUDIT.md.

## 4. Recovery and future comparison feasibility

Request from authors: exact published run archive; original DQN checkpoint and independently trained ablations/non-adaptive policy, Snort rules, preprocessed dataset/topology/scenario seeds and split, complete cycle-based evaluation runner, timestamps for attack start/compromise and critical service restoration, decoy confidence/duration formula and ASR before/after exposure and baseline denominator. Request per-seed raw logs for Tables 2/3/5/7, training/checkpoint metadata, license and accessible Zenodo artifact. Compare against current archive hashes before adopting. Do not assume published values can reconstruct these details. Missing definitions are consequential; choosing new definitions would be Level 1 at most. No replacement model has been silently invented. The independent implementation requested in the prompt is not complete because original essential semantics remain blocked; a new equivalent task was optional and not undertaken.

Preferred B2 direction: TEMARL history-encoder + MAPPO on the recovered original smart-grid simulation. Must match graph and asset criticality, scenario tapes and attacker distributions, observability and history windows, allowed actions/resources/costs, reward and horizon, independent seeds and disjoint training/validation/test, attack and recovery events, DUS/ASR measurement. Compare at least one meaningful validated table on same environment; do not equate MTTC/ASR with P1 or DUS with E1 without explicit operational mapping. B1 optional. Conceptual B2 design is plausible but not validated or currently eligible; original comparator is not ready. No TEMARL repo modifications.

## 5. Installation, runner and package guide

# GAN–DQN smart-grid Tables 2, 3, 5, 7: audit + author diagnostic

**CODE-INCOMPLETE for faithful reproduction; all four scientific tables BLOCKED.** This is an executable audit and reduced author-source diagnostic, not a faithful four-table reproduction. No missing measurements are synthesized. Read `REPRODUCTION_REPORT.md` and `docs/AUDIT.md` first.

## Windows 11 PowerShell (no admin)

Extract this package, open PowerShell in its root. Keep the original supplied author archive unchanged in an accessible directory. Python 3.13 is the tested minor version (Linux 3.13.5, CPU). Windows not actually tested; use Python 3.13 64-bit. No Docker or MATLAB required. Use pip without activating the environment:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py --audit
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe run.py --mode author_original --profile smoke --author-zip "C:\path\to\GAN-DRL-Cyber-Deception-for-Resilient-Smart-Grid-Network-Defense-main.zip" --output .\local-diagnostic
.\.venv\Scripts\python.exe run.py --compare --tables 2,3,5,7
.\.venv\Scripts\python.exe run.py --profile full --tables 2,3,5,7
```

The final command intentionally exits 2; it is **not** an experiment. The diagnostic requires all four tables, CPU, one worker, fresh output. On Windows use `py -3.13` or the exact Python executable path. If torch CPU installation is needed, install `torch==2.10.0` from `https://download.pytorch.org/whl/cpu` first, then install requirements. Tested torch build is 2.10.0+cpu. Package versions are pinned for direct dependencies only; transitive dependencies and platform wheel availability have not been locked or verified. No uv lock claimed.

## Linux

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py --audit
.venv/bin/python -m pytest -q
.venv/bin/python run.py --mode author_original --profile smoke --author-zip /path/to/GAN-DRL-Cyber-Deception-for-Resilient-Smart-Grid-Network-Defense-main.zip --output ./local-diagnostic
.venv/bin/python run.py --compare --tables 2,3,5,7
.venv/bin/python run.py --profile full --tables 3
```

Use a fresh `--output` for every diagnostic; no silent overwrite or resume. If original archive hash differs, obtain the exact supplied archive rather than bypassing the guard. No CUDA, full or multiprocessing runs supported by the diagnostic. Audit and comparison display require only Python standard library. Test runner needs pytest, not original author archive. Original source files are extracted into local diagnostic output; no redistribution in this bundle because archive has no explicit license. Do not load untrusted external checkpoints. The runner executes supplied source; inspect the original archive if needed before execution. The included checkpoints were created during the local diagnostic; hashes provided.

## File guide

| Path | Purpose |
|---|---|
| `reference/TARGETS.csv`, `published_tables/` | 28 verified numerical reference cells, no generated outcomes |
| `reference/FROZEN_SHA256.txt` | Frozen registry, decisions and config hash checks |
| `reference/author_inventory.csv` | Every supplied source-file hash |
| `docs/` | Audit, provenance, decisions, changelog |
| `configs/` | Frozen diagnostic overrides and blocked faithful status |
| `run.py` | Fail-closed faithful status + local author-original diagnostic |
| `results/comparisons/` | Per-target NOT ATTEMPTED CSV/Markdown, combined CSV |
| `results/author_original_smoke/` | Actual generated data, training, checkpoints, raw evaluation, trace, diagnostic outputs and logs (not scientific comparisons) |
| `results/status.json` | Machine-readable faithful status |
| `results/test_log.txt`, `tests/` | Executed package and diagnostic integrity checks |

The original paper's full configuration specifies 3000 ×120 DQN steps for one training seed (360,000). Ten seeds × four variants alone imply 14.4 million training steps if all use that schedule, plus evaluation and GAN training; this is a workload estimate, not a validated compute/runtime prediction. Smoke ran CPU only. Exact original full protocol is unresolved. No requirement to write missing core code is imposed on the user; instead this package reports missing author evidence and does not pretend to provide a scientifically valid replacement. No TEMARL changes or experiments performed.

## 6. Complete frozen numerical target registry

| Target | Table | Row | Metric | Published | Tolerance | Verdict |
|---|---:|---|---|---:|---:|---|
| T2-01 | 2 | DRL-only | MTTC | 33.2 s | 1.0 | NOT ATTEMPTED |
| T2-02 | 2 | DRL-only | FPR | 10.8 % | 0.5 | NOT ATTEMPTED |
| T2-03 | 2 | DRL-only | RRL | 31.5 s | 1.0 | NOT ATTEMPTED |
| T2-04 | 2 | GAN + DRL | MTTC | 52.6 s | 1.0 | NOT ATTEMPTED |
| T2-05 | 2 | GAN + DRL | FPR | 7.2 % | 0.5 | NOT ATTEMPTED |
| T2-06 | 2 | GAN + DRL | RRL | 22.4 s | 1.0 | NOT ATTEMPTED |
| T2-07 | 2 | DRL + Deception | MTTC | 61.3 s | 1.0 | NOT ATTEMPTED |
| T2-08 | 2 | DRL + Deception | FPR | 5.6 % | 0.5 | NOT ATTEMPTED |
| T2-09 | 2 | DRL + Deception | RRL | 18.9 s | 1.0 | NOT ATTEMPTED |
| T2-10 | 2 | Full Model (Proposed) | MTTC | 78.6 s | 1.0 | NOT ATTEMPTED |
| T2-11 | 2 | Full Model (Proposed) | FPR | 3.4 % | 0.5 | NOT ATTEMPTED |
| T2-12 | 2 | Full Model (Proposed) | RRL | 12.7 s | 1.0 | NOT ATTEMPTED |
| T3-01 | 3 | Static IDS | MTTC | 17.4 s | 1.0 | NOT ATTEMPTED |
| T3-02 | 3 | Static IDS | MTTC SD | 2.1 s | 0.5 | NOT ATTEMPTED |
| T3-03 | 3 | Anomaly Detector | MTTC | 28.9 s | 1.0 | NOT ATTEMPTED |
| T3-04 | 3 | Anomaly Detector | MTTC SD | 3.3 s | 0.5 | NOT ATTEMPTED |
| T3-05 | 3 | Non-adaptive DRL | MTTC | 33.2 s | 1.0 | NOT ATTEMPTED |
| T3-06 | 3 | Non-adaptive DRL | MTTC SD | 2.8 s | 0.5 | NOT ATTEMPTED |
| T3-07 | 3 | Randomized Deception | MTTC | 37.5 s | 1.0 | NOT ATTEMPTED |
| T3-08 | 3 | Randomized Deception | MTTC SD | 4 s | 0.5 | NOT ATTEMPTED |
| T3-09 | 3 | Proposed GAN-DRL | MTTC | 78.6 s | 1.0 | NOT ATTEMPTED |
| T3-10 | 3 | Proposed GAN-DRL | MTTC SD | 3.2 s | 0.5 | NOT ATTEMPTED |
| T5-01 | 5 | 1 h | DUS | 0.45 reported score | 0.02 | NOT ATTEMPTED |
| T5-02 | 5 | 2.5 h | DUS | 0.62 reported score | 0.02 | NOT ATTEMPTED |
| T5-03 | 5 | 5 h | DUS | 0.78 reported score | 0.02 | NOT ATTEMPTED |
| T7-01 | 7 | Static IDS | ASR | 0 % | 1.0 | NOT ATTEMPTED |
| T7-02 | 7 | DRL-only | ASR | 27.8 % | 1.0 | NOT ATTEMPTED |
| T7-03 | 7 | GAN-DRL (ours) | ASR | 61.4 % | 1.0 | NOT ATTEMPTED |

All tolerances frozen before the diagnostic. No numerical validation or exact rounding result asserted. Standalone report and ZIP are intentionally identical in scientific verdict.
