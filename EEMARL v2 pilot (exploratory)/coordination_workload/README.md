# Coordination workload audit: steps 1-4

No RL training, encoders, GPU or learned communication are required. The existing concurrent simulator and recorded command/zone paths are unchanged.

## Fixed design

- S2/S3/S6 train and validation splits only, checked disjoint; test runs are removed by pilot_fold.
- Native structural training audit: 512 bundles from the real training bundle generator (same native pairing/gap/uniform generator; no borrowed history is needed for geometry).
- Native structural validation audit: every pair and original 17 schedules. Structural audit assumes full recorded horizons; it does not pretend attacks survive until the end under a policy.
- Stress selector examines only recorded positions, lengths and original offsets 0..8. It selects the best distinct-defended-zone tick fraction within each pair (count then earliest schedule index break ties), requiring at least four such ticks and >=20% share of active ticks. Goal flags, uniforms, response values and policy results are never selection inputs. Commands and zone assignments are not rewritten.
- All qualifying validation pairs are tested. Training references use up to 16 qualifying pairs per fold, selected by a fixed hash before any policy outcome. The base comparison uses the SAME pairs/draws and one original schedule per pair chosen by a fixed hash. It is a matched reference, not the entire native workload distribution.
- Five draw repeats per pair/profile, seven references and all four original K/dead-end settings: 550 cases / 15,400 episode evaluations for the current data. These are repeated chains, not independent attacks.

## Reference comparisons

`ordinary` is a response baseline, not absence of defense. `independent` emits each zone's own high/cheap want; the original simulator arbitrates high requests. `slot_priority` uses the SAME local wants and response classes but allocates the slot by public score margin. Its nonwinning high wants withdraw to ordinary. Raw high wants and demand conflicts are logged BEFORE coordination, separately from simulator denial: withdrawal must not masquerade as disappearance of resource demand.

`slot_cheap` additionally changes the denied zone's fallback, and `slot_cheap_partner` also provisions an idle high partner. They are ablations, not pure slot effects. Their outcomes must not be called evidence for allocation alone.

All four public rules use the same past-only view and known simulator payoff table. Independent proposals depend only on the zone's own view. The coordinated reference centrally combines public intentions; it is not a trained decentralized communication method. It is a simple one-command-lag heuristic and can be weak at prediction. The centralized reference combines current public wants instantaneously; message latency and communication costs are not simulated. It is not equivalent to the proposed one-tick-delayed learned messages.

`privileged_independent` and `privileged_coordinated` receive current command and goal information equally. They are diagnostic references, never deployment policies or proven upper bounds. Their success does not establish learnability from public information; their failure does not exclude other methods.

## Measurements and screening

Saved case records contain all method/setting episode stream outcomes, ticks, actual distinct-zone overlap, costs, exposure, goal threats, raw wants/conflicts and actual denials. Every active stream must advance one command per tick; K limits, completed episodes and horizon-based protection are checked at execution.

P1 tables pool eligible streams. Paired differences compare the same case/draw; screening weights cases equally within each fold and folds equally. Primary contrast is public `slot_priority - independent` in the primary stress setting: >=2 qualifying validation pairs in each fold, mean P1 gain >=.03, mean E1 loss no worse than .5, positive P1 in >=2 folds. This is a declared exploratory screening rule, not statistical proof. A negative result is about these heuristics and this dataset; no communication impossibility claim is permitted.

Native geometry, reached policy trajectories and actual resource demand are separate measurements. Budget denial alone does not establish useful coordination. Sensitivity evaluation does not retrain policies.

## Reliability

Code/protocol/configuration/data-input fingerprints plus software metadata lock the plan. Resuming skips only complete matching case files with valid hashes and recomputed core outcomes. Empty/missing cases or stale reports cannot silently pass. Verify checks all cases and summary equality, then deterministically replays an entire case (all 28 method/setting combinations). A single-writer lock prevents concurrent runs in one output folder. Progress is printed every ten cases.

The simulator's existing 15 tests are run by the PC2 launcher. New tests cover hand-computed overlap, geometry-only scheduling, public-information purity/locality, allocation versus fallback, immutable episode specs, deterministic replay, corruption and missing-result rejection. Local CPU reports, when present under local_cpu/, are separate from PC2 results/; they are not used to skip PC2 computation. Production results are ignored by default and should be explicitly pushed after completion.

## PC2

Run Run-PC2.ps1 from the updated checkout: simulator tests -> new selftests -> plan -> complete CPU evaluation -> full verification. No CUDA/encoder/model-weight preflight is needed. Re-run the same command to resume. Results are results/SUMMARY.md and results/summary.json; every episode reference is in results/cases/. No sealed tests are opened and no old training/results are changed.

## Completed local CPU result

All 550 cases / 15,400 episode evaluations completed; full verifier PASS. Seven new tests and all fifteen simulator tests passed. The public slot-only stress contrast changed validation P1 by -6.67pp (S2), -5pp (S3), -5pp (S6). The public references are poor predictors, so this is not evidence that learned communication is impossible. Privileged current-goal allocation improved P1 on S2/S3, not the S6 stress subset. S6 structural stress was not maintained in the public reached trajectories (independent different-defended-zone tick share 6.23%, below the geometry selector threshold 20%). Do not claim that the selected S6 workload is a validated strong coordination benchmark. The local_cpu snapshot includes every raw reference episode in a hash-checked compressed archive.
