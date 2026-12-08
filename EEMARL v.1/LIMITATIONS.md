# Limits of the response revision
All defender outcomes are simulated. Recorded commands do not tell us how humans react to any response. The five special response classes are D1.0 decoy payoff columns under declared costs and lure roles (ENVIRONMENT_SPEC.md); banners, filesystems, pacing or leaks are illustrations, not simulated effects. The inherited payoff columns are assumed compatibility, not measured causal response rates. Global exposure disables engagement for the remainder of an episode; one-step lure redirection assumes a recorded command is meaningful in another zone. Small scripted CAM-LDS scenarios provide limited cross-zone pressure. A budget and lure mechanism permit coordination but do not establish its usefulness. MAPPO/IPPO results and gate diagnostics must decide that without tuning the environment to favour a model.

Few unique validation runs recur across folds. Clustered summaries do not create more independent evidence. Test runs share scenarios and training folds overlap. All previous CAM-LDS evidence has been seen. Confidence intervals here do not establish generalisation to real deployments or equivalence between models.

The gate's coordination value compares two privileged heuristics (joint vs local); it shows whether coordinated handoffs pay under these rules, not what a learner can achieve. Floating-point results differ across machines and library versions (observed for the smoke run between two PCs), so one study uses one software stack. One thread does not make two machines agree: bitwise repeatability is checked and claimed on the production machine only (`repeat-check`); across machines only statistical reproducibility is claimed. The actor now uses a validation-bin estimate of next-technique set F1 to cap history influence; this estimate is not a guarantee of correctness on unseen or corrupted histories. Encoder history is frozen, and correct supplied technique labels are an idealisation. Concat has approximately matched, not identical, capacity. Budget-off and lure-off are evaluation interventions: they show what a trained policy does when the rule changes, not what a policy trained without the rule would learn (that needs retrained arms, not planned). The published-method comparators are specified (COMPARATORS.md) but not implemented; see BLOCKERS.


## History reliability fallback (recent-error-aware) — 2026-12-08

The mechanism is defined in PROTOCOL.md. Its limits:

- It is a recent-error-aware fallback, not fully reliable history fusion. It reacts to errors already made (lag of up to 3 commands) and cannot foresee the next one.
- The confidence factor cannot see the target, so it cannot detect a confident but wrong history. Only the recent-error factor responds to a wrong history, and only after that history's predictions have failed.
- At the second decision of an episode the recent-error factor is the pooled validation prior, not evidence about this run.
- Bin scores are in-sample on validation, which also selected the checkpoint. Folds have 20-80 validation windows and 29 of 32 folds have one validation run. Shrinkage (K = 10) reduces small-bin noise but is not evidence; an unsupported (empty) bin gives 0, i.e. state only. bin_se_raw is the raw-bin spread, not the uncertainty of the shrunk score.
- Cross-fitting is out of sample for the bin scores only (same attack run, same checkpoint selection).
- Shifted campaigns and small bins remain limitations. New actor checkpoints are required; old E1/P1 results do not evaluate this mechanism. Full-study and GPU performance remain unmeasured.
