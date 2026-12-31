# Decision rule: DRAFT (the study owner freezes it)

Status: **draft, not frozen.** To freeze, copy it to `CRITERIA.md` unchanged or edited, and commit it with its
sha256 in `rn_common.FROZEN_CRITERIA_SHA`. Freezing is needed only to open the test split. The summary
applies the rule below in code (`rn_stats.decide`), the same as EEMARL v3 revision 1.

## Units and draws

- 30 paired units: 3 folds (S2, S3, S6) × seeds 10–19.
- Every number comes from the REPORT draws of the fold's validation attacks. SELECT draws are used only
  for checkpoint choice and gates.
- Each arm uses its selected checkpoint. Every arm of a (fold, seed) starts from the same clone.

## Endpoints

| Endpoint | Better |
|---|---|
| E1: engaged commands per attack stream (an episode has two concurrent attacks) | higher |
| P1: share of protection-eligible attacks whose goal was not reached | higher |
| depth: distinct ATT&CK techniques captured in engaged commands, per attack stream | higher |
| cost per engaged command (response cost / engaged commands) | lower |

## Rule (per contrast, per endpoint)

An endpoint passes only if all four checks hold:

1. **P(better) ≥ 0.75.** The share of the 30 paired units in which the arm is better; ties count ½. The 95%
   interval comes from a bootstrap over seeds within each fold.
2. **Holm p < 0.05** with the gain in the better direction. The p comes from a Welch–Satterthwaite t over
   the mean of fold means; Holm adjusts over the four endpoints of the contrast.
3. **Every fold better** (fold mean of the paired differences).
4. **Guard:**
   - E1 may not cost more than 0.02 in P1;
   - P1 and cost may not cost more than 5% of the comparator's E1.

A contrast passes if all four endpoints pass.

## Contrasts

| | Arm | Comparator | Question |
|---|---|---|---|
| **C1 (primary)** | v1_MAPPO_CF | protocol (matched draws) | Does EEMARL beat the coordination protocol it starts from? |
| C2 | v1_MAPPO_CF | local_greedy | Does it beat the best simple rule (named in advance)? |
| C3 | v1_MAPPO_CF | v1_IPPO | Does it beat strict independent learners? |
| C4 | v1_MAPPO_CF | v1_IPPO_CF | Central critic, same credit |
| C5 | v1_IPPO_CF | v1_IPPO | Credit rule, local critic |
| C6 | v1_MAPPO_CF | v1_MAPPO | Credit rule, central critic |
| C7 | v1_MAPPO_CF | its clone (update 0) | Does PPO move it from its start? |

## Wording

- "MAPPO with counterfactual credit", never plain MAPPO. A pass of C5 or C6 alone is about the credit rule.
- If the coordination gate failed and the run went past it (`-IgnoreGate`), every result is
  **exploratory** and is reported as such.
- No generalisation claim: the evaluation attacks are the folds' validation attacks.
