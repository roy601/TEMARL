# 29-node CAM-LDS protocol cloning pilot v0.3

Exploratory S2/S3 validation, three seeds 0-2. Fresh paired draws reuse validation
attacks. Synthetic host layout, recorded replay, full-image decoy and local technique
labels are simulator assumptions. This is separate from the v3 multifront study.
The parent simulator and its outputs stay under ../aarf_v1_pilot. This pilot only
writes here or in temporary smoke folders. See the adjacent aarf_v1_pilot_review note.

## Decisions fixed before the pilot

The previous agents reduced cost but failed to complete handoffs in greedy reporting.
Hypothesis: a competent start permits PPO to retain coordination and improve efficiency.
The MAPPO and IPPO policies may remain similar. The global critic might help on
trap/request timing. Degradation, no improvement and retaining update zero are
explicit outcomes. The primary efficiency comparison includes idle_fixed_1, which
was cheaper per engagement than the teacher. Absolute costs are also reported.

* Reuse the passed v0.2 coordination audit, check its code and compressed rows.
  Load the six original frozen allpos encoders under the parent registry checks.
  No retraining or substitution. Four arms use identical local actors and a shared
  actor per team. MAPPO critic gets joint training state; v1 IPPO shares parameters,
  endpoint requests, team reward and batch statistics and uses a local critic.
  IPPO_CF has simulator-based joint credit and is diagnostic until its high service
  usage is understood. See per-update cf_by_response immediate and bootstrap means,
  absolute means and counts grouped by proposed action in both CF arms.
* Independently for each fold/seed, record 256 teacher episodes from Source(train)
  with a separate stream of draws. Fit proposed pre-arbitration responses from the
  same local tensors as the actor. Reconstruct every label from the saved tensors
  before fitting. Delete the temporary sample cache after success. Fit weighted
  cross-entropy (inverse square root class frequency), Adam 0.002, batch 512,
  up to 120 epochs; stop on training minimum correct-logit margin >=2. Scale the
  output linear weight and bias by 1/8. Check argmax parity and report expected
  sampled disagreement. Trainable encoders and privileged features are excluded.
* Optional review diagnostic included before PPO: next-command-aware lure choice
  inside a trap on selection draws only. This limited lookahead comparison is
  nondeployable, never a teacher, bound, gate or checkpoint selector.
* All six greedy clone/teacher pairs must have relative absolute error <=2% on
  E1, P1, depth and cost/engaged on selection bundles (zero teacher requires zero).
  Also require positive handoff and collection counts. Gate is replayed from disk.
  Failure stops the entire PPO pipeline. No retries selected by validation score.
* One actor artifact per fold/seed shared across four arms. Same v0.2 HP and fixed
  learning rate 0.0005, entropy 0.01, 128 updates of 64 x 64 on-policy ticks per
  arm. First 10 updates freeze the actor and train critic only. Forward KL from
  the frozen scaled start has coefficient max(0,1-u/32), zero-based u. Actor
  updates begin at u=10. CF adds four simulator branches per tick. BC data and
  privileged diagnostics cost additional work outside on-policy ticks.
* Select highest E1 then P1 then earliest among clone and checked updates with
  P1 >= clone P1 minus 0.02 absolute and cost per engagement <= clone. Only
  selection draws enter this choice. Clone, final and selected evaluated on new
  paired report draws, plus muted requests and disabled handoffs for selected.
  Report seed-level gains and fold means. Credit PPO only if selected beats the
  matched protocol on BOTH fold means by E1 >=0.5, P1 >=0.03, depth >=0.5 and
  cost/engaged reduction >=5%, with a trained checkpoint in each fold.
  No superiority or unseen-attack generalisation claim.

## PC1

From main at repository root, activate the environment containing torch and run
Run-PC1.ps1 with -Device cuda -Workers 4. Use -Python to specify the interpreter.
-PushResults publishes only this pilot's results and actor weights on main.
The six labels/actors are fitted once, then greedy gate replay, a temporary
four-arm exact-resume smoke, 24 cells, replay verification and summary. Gate
failure yields GATE.md and the clones only. Rerun the same command on the same
stack to resume. No force push. A remote branch advance can require a manual merge.
Training curves, actual costs, muted and handoff controls, chosen updates and CF
diagnostics are in the cell results. Optimizer snapshots remain local.

## Checks and interpretation

Only static source inspection and syntax analysis were performed on the development
machine. PC1 runs the original 34 tests and additional local-label, guard, weight,
schedule and diagnostic tests. The smoke uses small temporary budgets and tests
all arms uninterrupted and resumed. Final verification checks the training curve,
actor provenance and saved greedy trajectories. Hardware/stack and code fingerprints
must match for resume. Summaries include per-seed differences, handoffs and
collection, cost per bundle, actions 2/5, counterfactual breakdown and cold references.
A passed cloning gate establishes greedy imitation on selection draws only. PPO
samples actions, so its first stochastic rollouts may already differ from the rule.
A positive retention result still needs independent evaluation.
