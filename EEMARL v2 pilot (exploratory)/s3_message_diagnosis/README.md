# S3 frozen message-use and response/slot diagnosis

No RL, gradient update, reward change or checkpoint selection occurs. The selected S3 self/peer MAPPO/IPPO policies (five seeds each, 20 frozen actors) are replayed on their exact original primary final bundles with the original device/software/thread stack and batch size 128. Parent results, actor weights, encoder records/weights/training results and full-episode zero-message provenance are verified. Normal replay MUST match every saved parent episode row; a mismatch stops diagnosis, rather than mixing CPU/CUDA results.

## Measurements

For every reached agent decision, retain T, agent ID, normal action, same-state zero-payload action, base actor action, receiver residual-logit norm, payload-only logit contribution norm, message norm and both action margins. Normal and zero-payload actions use the canonical actor Module.__call__, exactly as the parent evaluator. Base/residual decomposition is diagnostic only and never drives the replay. A forward-hook regression checks that instrumentation cannot bypass the canonical call. Replay mismatches report the first differing field and values; no numeric tolerance or row mismatch is accepted. Zeroing the payload retains receiver biases; residual magnitude alone must not be mistaken for use of peer information.

PPO is never invoked. Hidden exposure, current technique, target and goal flags are used only AFTER decisions to annotate the saved trajectory. They never enter actor inputs. The instrumented diagnostic adapter uses the same delayed message cache and stale-message handling as the parent experiment.

Join message decisions to retrospective goal-threatening commands. Store proposed/executed response, high denial, exposure before the command, engagement, progress added, actual slot winners and the commands those winners could serve in that tick. Retain proposed/executed six-class histograms, existing independently checked loss-pathway/exposure/partner/slot-use classification, and per-command current payoff scores for the selected response, best non-high response (including ordinary), and best high response.

Per-command score comparisons are diagnostic only: they omit future exposure, partner value and the impact on a second same-zone stream. A higher cheap payoff does not establish a better full-episode action or P1 counterfactual. Denial/exposure/pathway counts are associations, not mutually exclusive causal explanations.

Message action-change rates count unique (bundle, T, agent) decisions, NOT commands: two attacks in one zone must not double-count the same actor decision. Goal-command response tables legitimately count both commands. Group rates pool reached decisions; normal and parent full-zero P1 comparisons average the five policy seeds. The full-episode zero-message outcome is taken from the verified parent experiment and reported separately from same-state action sensitivity. Do not infer episode P1 from same-state logits.

## Outputs

Each frozen policy writes result.json plus rows.json.gz, traces.json.gz, messages.json.gz and goal_decisions.json.gz. The compressed message schema is stored in result.json/decision_columns. Goal rows contain bundle keys, so slot-use cases can be reconstructed. SUMMARY.md provides the main comparison; summary.json retains every per-seed diagnosis and parent provenance.

Preflight checks the original stack and all 20 parent cells. Runs skip only complete verified outputs. Hashes, parent matching, trace validation, decision/action alignment, response/slot aggregation, goal-case reconstruction and summaries are recomputed by verification. Missing/corrupt or stale output cannot silently pass. A single-writer lock prevents two runs in one results root. There are no model weights to publish from this diagnosis; the original weights stay unchanged. Production outputs are ignored by default and should be explicitly committed after completion.

The PC2 launcher runs selftests -> CUDA/parent preflight -> all frozen-policy replays -> full verification. Development tests use temporary tiny trained fixture actors and explicitly marked smoke encoders. CPU fixture checks do not certify the saved CUDA policies: PC2 must pass exact normal-row replay. Progress is printed at each completed policy and during verification; parent validation and encoder loading can take time.

## Checked cases

Tests cover a complete two-control real replay/analysis/report lifecycle, byte-identical original weights before/after, corrupt compressed diagnostics, missing agent decisions, empty report rejection, zero receiver projection with nonzero bias, two same-zone goal commands counted as one actor decision, and wrong-stack rejection before replay. The PowerShell launcher is parsed separately. Old simulator, training, message implementation and model results are unchanged. No sealed test is opened. Findings remain exploratory on the reused S3 validation chains; they do not establish MAPPO superiority or a unique cause of protection loss.

## Recent-error replay regression

The diagnosis computed RecentError.from_actor but originally omitted recent_fn when constructing MessageDiagnostic. This replaced the parent recent-error reliability inputs with default ones and could change action choices, episode cost and trajectory. The direct-actor-call change alone did not fix this. The adapter now receives the exact same recent_fn as the parent evaluator. Two new regression tests were observed failing before this one-argument fix: one checks delivery of RecentError; the other enables reliability and compares ALL pre-action input fingerprints, episode rows and command/tick traces to the parent diagnostic evaluator. They do not rely on a particular weak smoke encoder making the difference visible in argmax actions. No tolerance, saved rows, trained weights or parent implementation was changed.

Validation of this fix: both regression tests failed on the old missing-argument path before the fix. Afterward the full 10-test suite passed on Windows Python 3.13 with Torch 2.10.0+cpu and in an isolated Torch 2.6.0+cpu environment. The latter ran the full replay lifecycle and exact actor-input/row/trace comparison. The production CUDA stack still runs its own preflight and exact parent replay on PC2.
