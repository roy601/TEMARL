# Artifact recovery and evidence gate

Paper: Zhao, Wang, Shi & Wang, *Modelling* 7(3), 110 (2026), DOI https://doi.org/10.3390/modelling7030110. The authors state that study data can be requested from the corresponding author.

Request the following before claiming faithful reproduction:

1. Exact original repository and immutable commit/release, licence, full dependency lock and model checkpoint hashes.
2. Table 5: the 20 chronological per-method cycles (packet totals, real-service hit totals, service mapping changes, timestamp/cycle boundaries), initial service matrix, capacity measurements and exact baseline configs, tuning protocol and random seeds.
3. Table 7: the three independent 20-cycle trials for every variant, full training scripts, replay settings, action-to-service mapping, exact periodic and event trigger logic, and raw inference timing/resource observations.
4. Original lab configuration and offline recorded traffic or author-provided sanitized count matrices, service-state snapshots, resource measurements, deployment latency, and evaluation scripts. Obtain permission before using nonpublic assets. No active traffic generation is part of this project.
5. Resolve the 25-input vs three-bit encoding conflict; full/reduced action mapping; migration/availability constraints; reward switching-cost units; aggregation convention (sample/population SD); whether the same full-model trial is reused between tables.
6. Obtain the authors' earlier ADE implementation and the actual host-chromosome optimization code for all baselines.

## Recovery order

- Archive original files immutably; record source, license and SHA-256. Keep a pristine copy.
- Compare configuration and schema against `tads/env.py` and `tads/dqn.py`; implement a separate recorded-data backend rather than silently changing the synthetic backend.
- Replay authorized recorded count/state observations. For counterfactual policies, recorded counts alone may be inadequate: obtain a validated environment or the authors' controlled-lab results and instrumentation. An offline trace is not a causal model of a different service deployment.
- Replace optimizer analogues with verified original code, then verify unit tests, model hashes and trace parity. Recreate original test splits independently of training.
- Regenerate each method's 20-cycle observations and each variant's 3 × 20-cycle observations. Check packet count conservation and deployment constraints. Use the original resource instrumentation for overhead and original hardware/software for timing.
- Compare the original and generated statistics using an independently justified tolerance agreed before execution. Keep all seeds, failures, and deviations. For stochastic outcomes use uncertainty and rankings rather than exact rounded equality alone.
- Only after all relevant cells are validated, change the classification to FULLY REPRODUCED — CLAIMED SCOPE. This kit currently validates zero original tables.

## Suggested request to authors

Dear Dr. Shi and co-authors,

I am studying adaptive cyber deception and would like to independently reproduce Tables 5 and 7 of TADS-DQN (DOI 10.3390/modelling7030110). Would you be able to share the original implementation, versioned dependencies, baseline source and tuning settings, checkpoints, per-cycle packet counters and deployment-state traces, initial service configurations, resource and inference timing measurements, and evaluation scripts? Clarification of the state encoding, action-reduction mapping, trigger intervals, migration constraints and SD convention would also be very helpful. I will cite your work, preserve provenance and comply with any applicable data-use restrictions.

Thank you for your time.
