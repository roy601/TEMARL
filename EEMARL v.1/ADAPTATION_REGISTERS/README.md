# Adaptation registers

The correction prompt (Section 9) asks for each paper baseline to be re-implemented in the **shared EEMARL
environment** with a register of every kept, borrowed, changed and assumed component.

## Status in EEMARL v.1: not yet ported (BLOCKERS.md B4)

Adapted versions exist for the **frozen D1.0 world** (CAM-LDS, and CasinoLimit CL-D1.0), each with its own
frozen protocol and register:

| Baseline | Placement relevance | D1.0-world adapter and register | D1.0-world result (TEMARL - X, E1) |
|---|---|---|---|
| Hawkeyes | placement | `deception_comparison/adapted/hawkeyes/ADAPTATION_REGISTER.md` | run pending on PC 2 |
| DRD-PPO | placement | `deception_comparison/adapted/drd_ppo/ADAPTATION_REGISTER.md` | +2.21 CAM-LDS, +4.26 CasinoLimit (`results_v1.0/COMPARISON_*.txt`) |
| ASD-TGXAI (v1.2) | placement | `deception_comparison/adapted/asd_tgxai/ADAPTATION_REGISTER.md` | +6.28 CAM-LDS, +6.21 CasinoLimit (`results_v1.2/COMPARISON_*.txt`) |
| Lin 2026 | interaction, not pure placement | `deception_comparison/adapted/lin2026/README.md` | see its README |
| D3O-IIoT | partly placement (zone fixed by the interface) | `deception_comparison/adapted/d3o_iiot/README.md` | see its README |
| Wang 2020 | placement | none (the reproduction is not calibrated-replicated) | none |

**These D1.0-world numbers must not be put in EEMARL tables**: EEMARL's environment adds typed lure receivers,
dead-end exposure, a chain bonus and decoy costs, so the environments differ. Porting means, for each adapter:
(1) evaluate and train on `EEMARLEnv` with `rules.PRIMARY` (same folds, seeds 0-9, 20 repeats, 2,000,000
environment steps); (2) give it the same declared observation set as the EEMARL arms, unless the original method
uses less (reported); (3) write traces through `eemarl.marl.evaluate.evaluate(policy=...)` so every EEMARL metric
is computed by the same code; (4) copy the D1.0 register and add a row for every change the new rules force
(for example, how the method treats the decoy cost: the environment charges it to the shared reward).

## Original-paper numbers

[ORIGINAL_PAPER_NUMBERS.md](ORIGINAL_PAPER_NUMBERS.md): Table 9, separate and never ranked.
