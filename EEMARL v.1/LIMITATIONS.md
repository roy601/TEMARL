# EEMARL v.1 limitations (threats that remain after the hostile self-review)

1. **Post hoc with respect to the dataset.** The CAM-LDS test runs were opened before (D1.0 on 2026-11-22, encoder
   Stage 1 on 2026-11-10). EEMARL was designed after those results; its own test outputs are sealed, but the
   design is not blind to the dataset.
2. **Little attacker movement.** The validation gate measured 1.21 defended zones visited per recorded run and a
   zone change rate of 0.04 per command. Coordination value exists (clairvoyant minus clairvoyant-local: +4.29 E1,
   95% CI [2.36, 6.54]; +0.16 P1, over 32 folds), but it comes mostly from the **defender rules** (typed lure
   receivers, chain bonus, shared K = 2 capacity), not from attackers moving between zones. A MARL advantage here is
   an advantage in coordinating decoys around few zones, not in tracking a moving attacker.
3. **Scenario imbalance.** The 29 primary test runs are S1 18, S3 6, S6 5 (S2 appears only in an unseen-scenario
   fold). Pooled results lean towards S1; scenario-balanced summaries and per-scenario breakdowns are reported,
   but three scenarios are few units.
4. **Selection noise.** Each variant-held-out fold has **one** validation run, so checkpoint selection (and the
   gate's validation scoring) uses 20 repeats of a single run. Selection can overfit that run; the same rule
   applies to every arm.
5. **Assumed defender rules.** The four EEMARL rules (typed receivers, dead-end exposure 0.4, chain bonus 1, costs
   0.5 / 0.1) and D1.0's engagement payoff table are modelling assumptions, not measured attacker behaviour. They
   were declared before any run and never tuned, but v1 runs no sensitivity analysis over their values (the
   hard-capacity switch exists and is not run).
6. **What "causal" means here.** Behaviour metrics (successful reallocation, placement precision, response time,
   kind shares) are correlational. Causal statements rest only on the counterfactual families F4 and F5, which
   are closed-loop: the policy keeps acting on the intervened state, so Delta E1(k) is "the policy with kind k
   removed", including its reaction, not an isolated component value. Zone and type knockouts redraw at random
   (their estimand is "versus a random choice", not "versus no choice").
7. **History shuffling** borrows h from training runs of other lengths (row min(t, last)): sensitivity only.
8. **IPPO shares parameters** across the 4 agents (as in D1.0, de Witt et al. 2020); "independent" refers to the
   critic's input (local observation + h, no global state), not to separate networks.
9. **Encoders are frozen next-command predictors**, trained for prediction, not for placement. Gated fusion can
   down-weight h, but h is not fine-tuned for the placement task.
10. **Power.** 29 primary runs; a "no difference shown" verdict is not evidence of equivalence (no margin was
    preregistered).
11. **Reference fitting.** The best fixed placement is fitted on training runs by E1 (5 repeats); it is not
    cost-aware, so cost comparisons against it are descriptive.
12. **No external comparison yet.** Adapted baselines (B4) and prediction baselines (B5) are not in v1, and
    original-paper numbers (Table 9) cannot be compared with EEMARL numbers.
13. **One opening.** `open-test` writes OPENED.json before computing; if it failed midway, the test would still
    count as opened (a re-analysis would need a documented v1.1).
