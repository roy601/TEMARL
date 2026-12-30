# Paper wording: the confirmation's decision rule (CRITERIA_v3, revision 1)

Source of every fact: `CRITERIA_v3.md` sections 4, 5, 7 and 10. Development numbers are labelled as such; the
confirmation's numbers go where the brackets are (from `CONFIRMATION.md`). The quotations of Bouthillier et al. were
checked against the paper's text (arXiv 2103.03098). Check every reference against its publisher page before
submission. `ippo_cf` appears in no table; the sentence on the credit rule (section 4 below) stays in the text.

## 1. Methods: the decision rule (paste-ready)

**Decision rule.** The study had a development phase (seeds 10–19 on development folds) and a confirmation phase (new
seeds 20–29, scored on evaluation runs that no development step scored). The arms, the comparator, the endpoints, the
decision rule and the multiplicity correction were fixed and recorded before any confirmation training [Nosek et al.
2018; Wagenmakers et al. 2012]. On each dataset, EEMARL v3 was compared with the strongest deployable rule
(comparator (a)) on four endpoints: E1 (engaged commands per attacker), P1 (share of goal commands protected), depth
(distinct engaged techniques per attacker) and cost per engaged command. The two arms of each run (fold × seed) met the
same evaluation bundles. An endpoint passes only if all four conditions hold:
1. EEMARL v3 is better than (a) in at least 75% of the 30 paired runs: the probability of improvement P(better) ≥ 0.75,
   ties counting ½ [Bouthillier et al. 2021; Agarwal et al. 2021];
2. the mean paired difference is significant after Holm's correction over the four endpoints [Holm 1979]: a
   Welch–Satterthwaite test over the fold variances, α = 0.05;
3. the mean is better on each of the three decisive folds;
4. a guard on a competing endpoint holds. E1 may cost at most 0.02 of P1; P1 and cost may cost at most 5% of E1.

**Why a probability-of-improvement threshold.** A smallest effect size of interest can be set from an anchor, from a
cost–benefit analysis, or from a community standard [Lakens et al. 2018]. To our knowledge, honeypot deception has no
accepted anchor and no conversion of engaged commands, protected goals or cost into defender value. We therefore use
the community standard for comparing learning algorithms over repeated runs.

Bouthillier et al. [2021] call an improvement statistically meaningful when P(A > B) exceeds a threshold γ, and
recommend γ = 0.75. In their five case studies, this threshold separated benchmark fluctuations from published
improvements. Agarwal et al. [2021] apply the same threshold to deep RL, and Gorsane et al. [2022] use the probability
of improvement in their evaluation protocol for cooperative MARL.

The threshold has three further advantages here:
- It is unit-free, so one rule serves four endpoints with different units on two datasets.
- It needs no prior estimate of the benchmark's variance, which a threshold on the mean difference would need
  [Bouthillier et al. 2021]. That estimate did not exist for CasinoLimit.
- Our design meets its sample size. Bouthillier et al. require 29 runs to detect P(A > B) > 0.75 at 5% false negatives;
  we have 30 paired runs per dataset.

Our rule is stricter than the published one in two ways. We require the point estimate, not the upper confidence
bound, to reach 0.75. And we keep a Holm-corrected significance test, so the four endpoints do not inflate the false
positive rate.

**Disclosure (paste-ready).** The confirmation criteria were first frozen with a minimum mean difference for each
endpoint: E1 +0.5, P1 +0.03, depth +0.5 (+0.45 on CasinoLimit), cost −5% of the comparator. These minima were carried
over from earlier studies. After the development phase, and before any confirmation training, we replaced them by the
probability-of-improvement rule above. Its threshold is taken from the literature, not from our data. Neither training
nor checkpoint selection uses the rule. For every endpoint we also report the result at the original minima (Table
[X]).

## 2. Reporting the result (fill in from CONFIRMATION.md)

- Per dataset and endpoint, give the mean difference [95% CI], its share of (a)'s level, P(better) [95% CI]
  (wins/pairs), the Holm p, the folds better and PASS/FAIL.
- Then the table at the first freeze's minima: reached, and whether that rule would have passed.
- Example: "On CAM-LDS, EEMARL v3 increased E1 by +[x] [lo, hi] engaged commands per attacker ([y]% of comparator
  (a)). It was better in [k]/30 paired runs (P(better) = [p] [lo, hi]), which passes. The gain does [not] reach the
  first freeze's minimum of +0.5."
- A failure is reported as a failure, with the condition that failed.
- Describe sizes as they are. A pass with a gain of about 2% of (a)'s E1 is a small but consistent gain.

## 3. Questions a reviewer is likely to ask

**"You changed the rule after seeing development results. Is this p-hacking?"**
- The change was made before any confirmation data existed: no confirmation policy was trained and no evaluation run
  was scored.
- An analysis plan revised and documented before unblinding is accepted practice in clinical trials [ICH E9 1998].
  Here the evaluation runs had not even been generated.
- The threshold comes from the literature, not from our development numbers.
- Training does not depend on the rule, and the result under the original minima is reported in full.

**"P(better) ignores magnitude: a tiny but consistent gain passes."**
- Yes. It measures how reliably EEMARL v3 is better, and Bouthillier et al. separate that from significance on
  purpose.
- We report magnitudes, their share of the comparator and the original minima next to the decision.
- With no accepted model of defender value, a magnitude threshold would be arbitrary. That was the problem with the
  original minima.

**"Why 0.75 and not 0.6 or 0.9?"**
- 0.75 is the published recommendation, chosen by Bouthillier et al. against published improvements.
- Thresholds near 0.55 would need more than 700 runs to detect (their Appendix C.3).
- 0.9 would be stricter than any convention we know of.

**"Are 30 runs enough?"**
- Yes: Bouthillier et al. give 29 runs as the minimum for γ = 0.75 with 5% false negatives.

**"Why is the comparator a rule and not a published method?"**
- (a) is the strongest deployable rule on development data, so beating it is the hardest test available in this world.
- The adapted published methods are compared separately.

## 4. Sentence on what carries the gain (paste-ready; no table)

"In development, with the team inputs used here, a local-critic variant with the same counterfactual credit rule
matched EEMARL v3. The gain over
strict IPPO therefore comes from the credit rule, not from the centralised critic."

Before submission, take its numbers from the development records (PLAN.md sections 5.5–5.10).

## 5. Limitation sentence (paste-ready)

"The decision rule judges how consistently EEMARL v3 beats the strongest deployable rule, not whether the size of the
gain matters to a defender. No accepted model of defender value exists for honeypot engagement, so we report sizes and
the originally frozen minima alongside the decision."

## 6. References

- Agarwal, R., Schwarzer, M., Castro, P. S., Courville, A., & Bellemare, M. G. (2021). Deep reinforcement learning at
  the edge of the statistical precipice. *Advances in Neural Information Processing Systems 34* (NeurIPS 2021).
  arXiv:2108.13264.
- Bouthillier, X., Delaunay, P., Bronzi, M., et al. (2021). Accounting for variance in machine learning benchmarks.
  *Proceedings of Machine Learning and Systems 3* (MLSys 2021). arXiv:2103.03098.
- Gorsane, R., Mahjoub, O., de Kock, R., et al. (2022). Towards a standardised performance evaluation protocol for
  cooperative MARL. *Advances in Neural Information Processing Systems 35* (NeurIPS 2022). arXiv:2209.10485.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2),
  65–70.
- ICH E9 (1998). *Statistical Principles for Clinical Trials*. International Council for Harmonisation of Technical
  Requirements for Pharmaceuticals for Human Use.
- Lakens, D., Scheel, A. M., & Isager, P. M. (2018). Equivalence testing for psychological research: A tutorial.
  *Advances in Methods and Practices in Psychological Science*, 1(2), 259–269. doi:10.1177/2515245918770963
- Nosek, B. A., Ebersole, C. R., DeHaven, A. C., & Mellor, D. T. (2018). The preregistration revolution. *PNAS*,
  115(11), 2600–2606. doi:10.1073/pnas.1708274114
- Wagenmakers, E.-J., Wetzels, R., Borsboom, D., van der Maas, H. L. J., & Kievit, R. A. (2012). An agenda for purely
  confirmatory research. *Perspectives on Psychological Science*, 7(6), 632–638.
- Welch, B. L. (1947). The generalization of "Student's" problem when several different population variances are
  involved. *Biometrika*, 34(1–2), 28–35. Satterthwaite, F. E. (1946). An approximate distribution of estimates of
  variance components. *Biometrics Bulletin*, 2(6), 110–114.
