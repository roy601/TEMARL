# GAN–DQN smart-grid reproduction — corrected implementation, revision 2

## 1. Executive verdict

Paper: Rajeshwari Ramaraj and Umarani Govindasamy, *Self-adaptive cyber deception and resilient network defense via adversarial environment simulation*, Scientific Reports 16, 30280 (2026), DOI 10.1038/s41598-026-59245-9. Scope: Tables 2, 3, 5, 7; TEMARL Objective A only.

This revision repairs several implementation defects and supplies an actually executed equivalent experiment, **not a faithful reproduction of the paper**. The original archive cannot establish consequential experimental definitions. The full equivalent profile is runnable by design but not executed or validated in this environment. We do not compare smoke numbers to the paper, tune to targets or assert a match. The earlier author-code diagnostics are quarantined in `legacy_results/`.

| Table | Actual repairs | Remaining scientific blocker | Equivalent smoke | Full run | Original MATCH/CLOSE/NO MATCH/NOT ATTEMPTED |
|---|---|---|---|---|---|
| 2 | Four independently trained variants; train/test separation; one alert per flow; event-based time metrics | Original RRL recovery mechanism and ablation training/evaluation semantics unavailable. No critical service restorations observed in smoke. | Executed; RRL undefined | Not run | 0/0/0/12 |
| 3 | Distinct learned DRL, fitted PCA, random baseline; inferred clock; immutable attack ledger | Original Snort rules absent; reconstructed campaign start and cycle-step mapping not confirmed | Executed; one seed only, SD undefined | Not run | 0/0/0/10 |
| 5 | Observe per-decoy interaction at actual checkpoints, not final-score multipliers | Original attacker belief/duration normalization unavailable; confidence proxy and duration fraction are new definitions | Executed at 40/100/200 cycles (not paper's hours) | Not run | 0/0/0/3 |
| 7 | Exposure measured from simulator state relative to matched static baseline; zero denominator guard | Original attack-surface definition absent; weighted node-state exposure is newly defined | Executed | Not run | 0/0/0/3 |

All four tables: **Level 1 equivalent (partial cell coverage), faithful BLOCKED**. All 28 paper targets remain NOT ATTEMPTED in faithful mode. No Level 2 or Level 3 classification. No full scientific comparison is justified. In particular the RRL column cannot be guaranteed to produce a finite measurement for no-DIM ablations because no independent restoration mechanism is in the supplied code; full training does not solve that absence.

## 2. Evidence, provenance and immutable targets

The original input paper and author archive were supplied in this conversation. The complete original audit (including exact file/line references, PDF references, release verification, SHA-256 values, and 28-cell table registry) is retained in `docs/REPORT_v1.md`, `docs/AUDIT.md`, `docs/PROVENANCE.md`, `reference/author_inventory.csv`. Original author ZIP SHA-256: `e5520fa141e944e2241393319c70b26dccfc18af54b5b9a5ff02439977feee58`. Release metadata v1.0.0; archive comment commit efaf78ce617df9f666e0d70bdeee6e73b2661f21. Public release was located in the previous audit; Zenodo artifact was not recovered. No new public artifact recovered for this revision. No license file identified, so original source files are not redistributed. The user supplies exact ZIP at runtime; the runner verifies archive hash, extracts it in output, imports unchanged `SRC/data_pipeline.py`, `SRC/train.py`, `SRC/models.py`, and subclasses `SRC/smartgrid_env.py`. No TEMARL code modified.

Paper pp.11 and 14 contain the four tables. `reference/TARGETS.csv` and `reference/published_tables/` are unchanged. Original tolerances frozen in the earlier audit: MTTC/RRL mean ±1s, MTTC SD ±0.5s, FPR ±0.5 percentage points, ASR ±1 pp, DUS ±0.02; CLOSE > tolerance through twice tolerance. They are not applied to the equivalent smoke results. The first corrected configuration and final revision code were frozen before their respective smoke runs; subsequent code-only change hardened resume/input provenance, not numerical fitting. The `expected_reference_outputs` author config section is stripped from simulation configs. Training, simulation, and metric code never read the target registry. `analyze.py` reads it only to output faithful NOT ATTEMPTED status with blank generated values. There is no published comparison of smoke values.

## 3. Implemented changes and decisions

### Table 2: independent training and correct alert measurement

`run.py` explicitly builds four DQN configurations from the supplied ablation flags:

| Internal method | GAN | Deception | DIM | Allowed action count |
|---|---|---|---|---:|
| drl | No | No | No | 3 |
| gan_drl | Yes | No | No | 3 |
| drl_deception | No | Yes | No | 6 |
| full | Yes | Yes | Yes | 6 |

Each variant gets its own replay buffer, optimizer, network, training and checkpoint with seed, method and action identity. The no-deception action space excludes decoy/honeypot actions rather than silently mapping them to maintain. Each learned policy is reloaded from its own newly saved checkpoint; missing/mismatched data fails. Table 3 non-adaptive DRL uses the same no-GAN/no-deception/no-DIM trained variant; the original paper does not specify if separate training is required. DQN implementation comes from author `SRC/models.py` (Double DQN action selection/Huber loss, not exact paper squared Bellman loss), a documented preserved source choice. Author DQN reward includes costs, penalties and bonuses beyond paper Eq.11; not refit.

Source synthetic topology and flow generation are used (32 nodes, 76 links, 4 zones, 64 features per config). GAN training uses only training data; scaler fitted on malicious training rows. DQN uses training flows only. Normalization uses training statistics, not the whole dataset or test set. PCA fits benign training flows. Test traffic draws are paired across methods from an identical held-out sample tape, with replacement; same scenario seed per training seed but defender-dependent RNG consumption means not fully identical attack randomness. GAN trained once per independent seed and shared between its two variants. GAN output is used in GAN-enabled observations and actual train-only replacement of malicious flow feature vectors with the generated inverse-scaled features. Injection probability follows the paper Eq.9 form with normalized node-state entropy as a **proxy** for unknown attacker belief entropy, bounded by author alpha/beta. Evaluations use unmodified held-out flow samples across methods. Frozen GAN generator used as source; no online adversarial feedback updates during evaluation, another deviation from paper narrative. Test data remains unseen during training. Full independent seeds are author config's 11,23,37,42,59,71,83,97,109,131. No repeated seed evaluations used as independent seeds.

Original threat score used hidden label and GAN-enabled bonuses; reconstruction removes these from detector features and avoids `is_attack` oracle for action actuation. Ground truth remains in environment transition and reward calculations, which is normal for RL simulation. Some generated features and environment aggregates are truth-correlated; the original observability model is unverified. FPR calculated once per negative flow from logged classification, Eq.18, threshold .5 for DQN and random, actual alert indicator for static and PCA. This avoids counting benign quarantine twice in final FPR (author internal counters still exist and are not used for measured FPR). No benign samples means undefined rather than zero.

RRL Eq.20 requires actual service disruption and restoration. New ledger records compromise of a node with source criticality >.70 (the source's critical disruption threshold), then restoration only if the node returns BENIGN. Quarantine is containment, not restoration. Overwriting a compromised node as a decoy is prevented in deploy/rotation paths. Same-cycle healing counts zero elapsed cycles. Unrestored events remain recorded; no restoration means undefined. This is still a **node-state proxy**, not verified service recovery. The source has no common repair/restart protocol for non-DIM baselines; no arbitrary repair duration has been invented. This is why Table 2 remains particularly blocked even though all four variants train successfully.

### Table 3: clock and events

Paper p.11: 20,000 cycles approximately 5 h. Author `config.yaml` smartgrid fields `simulation_cycles: 20000`, `simulated_hours: 5.0`, `telemetry_interval_ms: 100`. Therefore nominal 0.9 seconds per cycle. One step = one cycle is a frozen reconstruction assumption, not established by original source. Telemetry interval is not the cycle duration. Full evaluation uses 20,000 steps and training stays at author 120 steps/episode. Paper Eq.17 averages elapsed time from attack start to successful compromise (number of successful attacks denominator, defined on pp.11–12).

Original simulator resolves attacks immediately per flow and stores only latest node compromise indices; start times for multi-stage attacks are unavailable. `reconstructed_env.py` introduces a pending campaign keyed by (source node, destination node, attack type), beginning at first observed attack, persisting across unsuccessful attempts, closing on compromise, capture or quarantine block. Attack outcome occurs at end of step; each successful event duration is (end − start) × 0.9 seconds. This is a **new consequential campaign definition**; no claim it is the original. Repeated successful attacks count per successful event, including already compromised targets (flag recorded); open campaigns remain censored and excluded from successful-only mean, no successes yields undefined. The immutable ledger is not erased by recovery. Corrected MTTC is calculated from raw event records, not episode end or remaining compromised nodes.

Table 3 static method is a threshold on observable feature score using author config 0.65, **not Snort**: exact Snort rules not available. PCA uses source-like standardized reconstruction error fitted on benign train data, variance retained 0.95, threshold 95th percentile; 1.55× threshold quarantine, 1× reroute, otherwise maintain. Randomized deception deploys decoy with probability 0.15 from author config and uses separate policy RNG. Non-adaptive DQN is newly trained as above. These are not all provably the paper methods. No missing checkpoint fallback. Paper Table 3 uncertainty column explicitly Std Dev; aggregate sample SD and t-based 95% CI across independent seed aggregates where >=2 valid seeds; a single smoke seed has no SD. No numerical verdict from smoke.

### Table 5: longitudinal DUS

Paper Eq.19 p.12: mean over active decoys of misattribution confidence × time under attack. Supplied evaluator used final-score multipliers 0.58 and 0.79 for earlier times, which are removed. New event instrumentation observes the target of actual capture/direct interaction; confidence proxy is model's direct capture probability plus conditional redirected capture probability to that decoy. This is not attacker posterior belief. Duration normalization is fraction of active-lifetime cycles with observed interactions; one interaction cycle is counted when active after cycle. The score is average confidence sum / active-lifetime duration over active decoys. A decoy becoming active resets lifetime counts; same-cycle removal/redeployment not distinguished; no active decoys yields 0 by convention. This creates a bounded new score, not verified original Eq.19 units. Full snapshot times 4,000/10,000/20,000 cycles = 1/2.5/5 hours under clock assumption. Smoke snapshots at 40/100/200 cycles = 36/90/180 seconds; deliberately NOT labeled as paper hours. Every snapshot is measured directly; no target or multiplier used. Original confidence calibration, attack duration units and original active-decoy lifecycle semantics remain missing.

### Table 7: measured exposure reduction

Original `SRC/smartgrid_env.py:911–916` used weighted state proxy .65×decoy fraction + .45×quarantine fraction − .35×compromised fraction + .25×deception level. Paper provides values but not operational ASR equation, original baseline exposure or denominator. New exposure = sum of source graph node vulnerability weights over real (BENIGN or COMPROMISED) nodes, excluding quarantine and deception. This is a node-state exposure proxy, not actual reachable services or attack paths. At end of matched scenario, ASR = 100 × (static exposure − method exposure)/static exposure, zero denominator returns undefined; negative values allowed. Static ASR is zero by construction, not evidence of a successful reproduction. Node exposure reference and weighting are new explicit decisions. No matching inference possible for original Table 7 until definition recovered.

## 4. Actual execution, checks and limits

Linux CPU, Python 3.13.5; packages pinned in `requirements.txt` (Torch 2.10.0+cpu tested). One thread / one worker. Windows/CUDA untested. Actual two-epoch GAN and 3-episode DQN training per variant, 120 training steps/episode and 200 evaluation cycles/method. One independent training seed (11), seven evaluated method configurations, 1,400 evaluation cycles; four independently trained DQN checkpoints, 233 updates each (932 total). Dataset 600 flows, disjoint 420/90/90 split, held-out sampled evaluation tape. The first corrected smoke completed in ~6 seconds inside runner; final revised smoke also exited 0. Resume rerun exited 0, verified and skipped all seven jobs; `run_status.json` elapsed seconds reflects resume rather than initial training. `results/first_corrected_status.json` preserves first corrected execution time, `results/smoke.log` contains final run log. Full-scale training has not run.

17 automated tests passed: 9 original audit checks, 5 metric unit tests, 3 new integration/integrity checks including raw event recomputation, same traffic IDs across all methods, SHA and checkpoint identity, disjoint train/validation/test, actual snapshot recomputation, and finite/undefined metric behavior. Tests run using `python -m pytest -q`; logs included. This is not exhaustive simulator validation. The DQN agents have not converged in smoke; no valid paper comparison.

Actual smoke outputs are stored as `results/equivalent_smoke/seed_metrics.csv`, `seed_11/<method>/events.json.gz`, snapshots, checkpoint and training logs, generated data, GAN models, per-seed input and method hashes. All four RRL cells are undefined (no recorded critical-service restoration), and Table 3 standard deviations are undefined (one training seed); this is not a zero result. The actual equivalent aggregates and table-shaped CSV/MD outputs are in `results/equivalent_smoke/analysis/`. For example the full configuration logs direct DUS snapshots at 40/100/200 cycles. Inspect the raw outputs for code diagnostics only, not numerical closeness. `faithful_comparison_status.csv` records all 28 targets as NOT ATTEMPTED with no generated value. The preceding smoke outputs are not compared with the published results.

Full profile: 12,000 traffic samples per seed, 80 GAN epochs, 6,000 generated attacks, 3,000 DQN episodes per learned variant, 120 training steps each, 20,000 evaluation cycles, 10 seeds. That is 14.4 million training transitions across 40 learned policy jobs and 1.4 million evaluation cycles across 70 method/seed jobs. The original author config has these sizes, but the reconstructed outcome dynamics are not verified. The one-worker full runner is implemented; resource demands can be substantial, and local CPU/GPU performance depends on hardware. Full and CUDA are untested; dependencies are top-level pinned, not a fully locked transitive environment. `--resume` skips verified finished method jobs only, regenerates incomplete jobs; frozen config, source, implementation, and inputs must match. No intra-episode resume, automatic parallelization or numerical alignment pass is supplied. A new output directory is required if selected tables or mode changes. Exact Windows/Linux commands are in README.md. Run `analyze.py` after successful run for separate equivalent summaries and t-based seed CIs. No claim that a full equivalent run can match published metrics even if numerically similar.

## 5. What still needs the authors' evidence

The original archive is missing (i) the actual Snort rule and integration configuration, (ii) original trained ablation/baseline artifacts and complete published evaluation setup, (iii) validated attack-start and compromise timing/campaign association, (iv) a common critical-service outage/restoration process, (v) DUS confidence and duration normalization and actual decoy histories, (vi) ASR original exposure/denominator. Request original published run scripts, raw seed results and configurations, and the accessible Zenodo artifact, including the original fixed data provenance if used. These are not incidental implementation details. It would be wrong to tune invented semantics to the reported performance values. The equivalent reconstruction makes concrete progress on functionality, not proof of faithful reproducibility.

## 6. Acceptance answers

- Independently regenerate measured equivalent outputs without writing core code? **YES**, using the exact supplied author ZIP and the reconstructed runner; some measurements can be undefined. All four original tables with all cells faithfully regenerated? **NO**.
- Four original experiments faithfully reconstructable from available evidence? **NO, not established.**
- All four tables actually validated within predeclared tolerances? **NO**, zero of four. No full run; all 28 original targets NOT ATTEMPTED.
- Fair future TEMARL comparison? **Conceptual B2 feasible on this newly defined shared simulator**, conditional on agreed observation/action/resource/attack/reward/metric definitions and reliable experiments. Original comparator eligibility is **NO**, not established, because Level 1 is insufficient. No TEMARL experiment or superiority claim made. MTTC/ASR are not automatically P1, DUS not automatically E1.

## 7. File guide and commands

See `README.md` for installation and runnable Windows/Linux commands, `configs/reconstruction.json` for frozen schedule, `corrected_metrics.py`, `reconstructed_env.py` and `run.py` for implementation, `analyze.py` for aggregate reporting, and `tests/` for verification. Source audit is preserved in `docs/REPORT_v1.md` and associated docs; previous author smoke logs are in `legacy_results/` and are invalid as scientific performance comparisons. This revision is intentionally explicit about the distinction between a functional repair and original result matching. Scientific integrity takes priority over target matching.

## Appendix: executed smoke run log

```text
completed 11 drl steps 200 updates 233
completed 11 drl_deception steps 200 updates 233
completed 11 full steps 200 updates 233
completed 11 gan_drl steps 200 updates 233
completed 11 pca steps 200 updates N/A
completed 11 random steps 200 updates N/A
completed 11 static steps 200 updates N/A
Finished equivalent run; no published numerical match claim.
```

Test log:

```text
.................                                                        [100%]
17 passed in 2.08s
```
