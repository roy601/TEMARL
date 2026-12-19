# Pilot 5 summary

Cells: {'planned': 270, 'complete': 270}. Criteria 0.3-draft (locked at the first run; sha256 125804a7c469).

Validation only, 200 fresh draws per cell. Means over folds and seeds (unweighted). Block B arms are compared under the same curriculum; their curriculum gain is not measured.

| Condition / arm | Cells | E1 | P1 | Cost |
|---|---|---|---|---|
| both/NoHistory_IPPO | 30 | 11.35 | 0.321 | 10.59 |
| both/NoHistory_MAPPO | 30 | 11.14 | 0.301 | 9.92 |
| both/allpos_IPPO | 30 | 13.99 | 0.445 | 11.09 |
| both/allpos_MAPPO | 30 | 13.30 | 0.401 | 10.92 |
| both/gru_MAPPO | 30 | 14.03 | 0.434 | 11.54 |
| both/lstm_MAPPO | 30 | 13.84 | 0.416 | 10.28 |
| cost/allpos_MAPPO | 30 | 13.37 | 0.351 | 10.70 |
| exposure/allpos_MAPPO | 30 | 7.89 | 0.183 | 3.78 |
| neither/allpos_MAPPO | 30 | 6.86 | 0.134 | 3.44 |

## Paired contrasts (same fold and seed)

| Contrast | Pairs | Mean difference | Pairs better | Folds better | By fold |
|---|---|---|---|---|---|
| cost - neither (allpos_MAPPO) E1 | 30/30 | +6.516 | 30 | 6/6 | 1_autostart_localaccount: +3.537, 1_cron_pam: +3.386, 3_ssh_apt: +10.553, 3_vnc_puppet: +13.646, 6_macro_binary: +3.691, 6_plugin: +4.283 |
| cost - neither (allpos_MAPPO) P1 | 30/30 | +0.217 | 24 | 5/6 | 1_autostart_localaccount: +0.252, 1_cron_pam: +0.268, 3_ssh_apt: +0.181, 3_vnc_puppet: +0.327, 6_macro_binary: -0.027, 6_plugin: +0.301 |
| cost - neither (allpos_MAPPO) cost | 30/30 | +7.257 | 30 | 6/6 | 1_autostart_localaccount: +1.764, 1_cron_pam: +5.084, 3_ssh_apt: +12.023, 3_vnc_puppet: +16.723, 6_macro_binary: +3.023, 6_plugin: +4.925 |
| exposure - neither (allpos_MAPPO) E1 | 30/30 | +1.034 | 22 | 5/6 | 1_autostart_localaccount: +0.718, 1_cron_pam: +2.450, 3_ssh_apt: +1.377, 3_vnc_puppet: +1.776, 6_macro_binary: +0.992, 6_plugin: -1.106 |
| exposure - neither (allpos_MAPPO) P1 | 30/30 | +0.050 | 14 | 5/6 | 1_autostart_localaccount: +0.072, 1_cron_pam: +0.210, 3_ssh_apt: +0.008, 3_vnc_puppet: +0.008, 6_macro_binary: +0.006, 6_plugin: -0.007 |
| exposure - neither (allpos_MAPPO) cost | 30/30 | +0.337 | 20 | 5/6 | 1_autostart_localaccount: +0.208, 1_cron_pam: +0.895, 3_ssh_apt: +0.354, 3_vnc_puppet: +0.732, 6_macro_binary: +0.579, 6_plugin: -0.746 |
| both - neither (allpos_MAPPO) E1 | 30/30 | +6.437 | 30 | 6/6 | 1_autostart_localaccount: +3.637, 1_cron_pam: +3.078, 3_ssh_apt: +11.013, 3_vnc_puppet: +13.120, 6_macro_binary: +4.326, 6_plugin: +3.448 |
| both - neither (allpos_MAPPO) P1 | 30/30 | +0.268 | 26 | 5/6 | 1_autostart_localaccount: +0.257, 1_cron_pam: +0.204, 3_ssh_apt: +0.475, 3_vnc_puppet: +0.451, 6_macro_binary: -0.021, 6_plugin: +0.240 |
| both - neither (allpos_MAPPO) cost | 30/30 | +7.475 | 30 | 6/6 | 1_autostart_localaccount: +2.116, 1_cron_pam: +2.526, 3_ssh_apt: +14.577, 3_vnc_puppet: +17.795, 6_macro_binary: +3.778, 6_plugin: +4.062 |
| allpos_MAPPO - allpos_IPPO (both) E1 | 30/30 | -0.690 | 6 | 2/6 | 1_autostart_localaccount: +0.142, 1_cron_pam: -2.610, 3_ssh_apt: -0.222, 3_vnc_puppet: -0.914, 6_macro_binary: +0.034, 6_plugin: -0.572 |
| allpos_MAPPO - allpos_IPPO (both) P1 | 30/30 | -0.044 | 9 | 2/6 | 1_autostart_localaccount: +0.007, 1_cron_pam: -0.206, 3_ssh_apt: -0.001, 3_vnc_puppet: -0.008, 6_macro_binary: +0.000, 6_plugin: -0.054 |
| allpos_MAPPO - allpos_IPPO (both) cost | 30/30 | -0.175 | 15 | 3/6 | 1_autostart_localaccount: -0.641, 1_cron_pam: +0.009, 3_ssh_apt: +0.078, 3_vnc_puppet: -0.148, 6_macro_binary: +0.332, 6_plugin: -0.681 |
| allpos_MAPPO - gru_MAPPO (both) E1 | 30/30 | -0.731 | 7 | 1/6 | 1_autostart_localaccount: +1.460, 1_cron_pam: -2.014, 3_ssh_apt: -1.065, 3_vnc_puppet: -0.699, 6_macro_binary: -0.531, 6_plugin: -1.537 |
| allpos_MAPPO - gru_MAPPO (both) P1 | 30/30 | -0.033 | 8 | 2/6 | 1_autostart_localaccount: +0.118, 1_cron_pam: -0.178, 3_ssh_apt: -0.027, 3_vnc_puppet: +0.016, 6_macro_binary: -0.008, 6_plugin: -0.117 |
| allpos_MAPPO - gru_MAPPO (both) cost | 30/30 | -0.621 | 12 | 2/6 | 1_autostart_localaccount: +0.359, 1_cron_pam: -1.432, 3_ssh_apt: -0.023, 3_vnc_puppet: +0.624, 6_macro_binary: -0.785, 6_plugin: -2.470 |
| allpos_MAPPO - lstm_MAPPO (both) E1 | 30/30 | -0.549 | 8 | 1/6 | 1_autostart_localaccount: +0.610, 1_cron_pam: -0.657, 3_ssh_apt: -1.708, 3_vnc_puppet: -0.325, 6_macro_binary: -0.844, 6_plugin: -0.373 |
| allpos_MAPPO - lstm_MAPPO (both) P1 | 30/30 | -0.014 | 11 | 1/6 | 1_autostart_localaccount: +0.049, 1_cron_pam: -0.049, 3_ssh_apt: -0.020, 3_vnc_puppet: -0.022, 6_macro_binary: -0.002, 6_plugin: -0.043 |
| allpos_MAPPO - lstm_MAPPO (both) cost | 30/30 | +0.640 | 17 | 5/6 | 1_autostart_localaccount: +0.303, 1_cron_pam: +1.009, 3_ssh_apt: +0.855, 3_vnc_puppet: +2.389, 6_macro_binary: +0.079, 6_plugin: -0.794 |
| allpos_MAPPO - NoHistory_MAPPO (both) E1 | 30/30 | +2.154 | 22 | 5/6 | 1_autostart_localaccount: +1.501, 1_cron_pam: -0.470, 3_ssh_apt: +4.805, 3_vnc_puppet: +5.025, 6_macro_binary: +0.527, 6_plugin: +1.533 |
| allpos_MAPPO - NoHistory_MAPPO (both) P1 | 30/30 | +0.100 | 17 | 4/6 | 1_autostart_localaccount: -0.097, 1_cron_pam: -0.246, 3_ssh_apt: +0.474, 3_vnc_puppet: +0.448, 6_macro_binary: +0.002, 6_plugin: +0.019 |
| allpos_MAPPO - NoHistory_MAPPO (both) cost | 30/30 | +0.994 | 15 | 3/6 | 1_autostart_localaccount: -2.367, 1_cron_pam: -2.122, 3_ssh_apt: +6.349, 3_vnc_puppet: +4.666, 6_macro_binary: +0.018, 6_plugin: -0.580 |
| allpos_MAPPO - NoHistory_IPPO (both) E1 | 30/30 | +1.945 | 20 | 5/6 | 1_autostart_localaccount: +1.063, 1_cron_pam: -0.734, 3_ssh_apt: +5.421, 3_vnc_puppet: +5.306, 6_macro_binary: +0.142, 6_plugin: +0.470 |
| allpos_MAPPO - NoHistory_IPPO (both) P1 | 30/30 | +0.081 | 15 | 2/6 | 1_autostart_localaccount: -0.098, 1_cron_pam: -0.246, 3_ssh_apt: +0.475, 3_vnc_puppet: +0.377, 6_macro_binary: -0.005, 6_plugin: -0.020 |
| allpos_MAPPO - NoHistory_IPPO (both) cost | 30/30 | +0.329 | 14 | 4/6 | 1_autostart_localaccount: -3.963, 1_cron_pam: -6.013, 3_ssh_apt: +8.436, 3_vnc_puppet: +2.712, 6_macro_binary: +0.278, 6_plugin: +0.520 |

## Partner interventions, S3 folds (normal / partner removed / zone-stratified / episode-wide)

The decision uses the zone-stratified intervention, and only cells whose realised partner usage matches the normal run within the locked two-sided tolerances. It is not a pure timing test: the trajectory changes too. The episode-wide intervention is descriptive. S3 has 2 folds x 5 seeds: an exploratory signal, not 10 independent attacks.

| Condition / arm | E1 | P1 | Cost | Lure chains | Partner-high rate (executed) | Partner agent-ticks per step | Partner cost per step | P(partner high given lure) / otherwise | Usage matched / unmatched / n.a. | Passing at matched usage | Gap, usage not matched | Unmatched reasons |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| both/NoHistory_IPPO | 9.89 / 3.49 / 7.81 / 5.61 | 0.037 / 0.000 / 0.034 / 0.038 | 11.49 / 4.38 / 10.74 / 10.01 | 0.82 / 0.00 / 0.61 / 0.28 | 0.373 / 0.000 / 0.389 / 0.372 | 0.455 / 0.000 / 0.465 / 0.448 | 0.227 / 0.000 / 0.232 / 0.224 | 0.818 / 0.261 | 6 / 3 / 1 | 4/10 | 3 | agent_ticks_per_step_rel 2, partner_cost_per_step_rel 2, partner_high_rate_abs 3 |
| both/NoHistory_MAPPO | 10.34 / 3.36 / 8.60 / 5.82 | 0.002 / 0.001 / 0.002 / 0.001 | 11.56 / 5.34 / 11.15 / 10.51 | 1.04 / 0.00 / 0.85 / 0.43 | 0.406 / 0.000 / 0.416 / 0.406 | 0.410 / 0.000 / 0.420 / 0.408 | 0.205 / 0.000 / 0.210 / 0.204 | 0.848 / 0.269 | 8 / 2 / 0 | 4/10 | 2 | agent_ticks_per_step_rel 1, partner_cost_per_step_rel 1, partner_high_rate_abs 2 |
| both/allpos_IPPO | 15.82 / 3.91 / 9.56 / 7.47 | 0.467 / 0.004 / 0.053 / 0.058 | 17.10 / 6.47 / 13.95 / 13.75 | 1.03 / 0.00 / 0.74 / 0.47 | 0.512 / 0.000 / 0.477 / 0.506 | 0.683 / 0.000 / 0.593 / 0.624 | 0.342 / 0.000 / 0.297 / 0.312 | 0.981 / 0.245 | 2 / 8 / 0 | 2/10 | 7 | agent_mix_tv 4, agent_ticks_per_step_rel 8, class_mix_tv 4, partner_cost_per_step_rel 8, partner_high_rate_abs 6, set_mix_tv 5 |
| both/allpos_MAPPO | 15.26 / 3.92 / 9.55 / 7.53 | 0.463 / 0.002 / 0.064 / 0.055 | 17.07 / 6.25 / 13.76 / 13.80 | 1.11 / 0.00 / 0.75 / 0.50 | 0.531 / 0.000 / 0.497 / 0.529 | 0.715 / 0.000 / 0.602 / 0.657 | 0.357 / 0.000 / 0.301 / 0.328 | 0.985 / 0.278 | 0 / 10 / 0 | 0/10 | 9 | agent_mix_tv 4, agent_ticks_per_step_rel 10, class_mix_tv 4, partner_cost_per_step_rel 10, partner_high_rate_abs 8, set_mix_tv 8 |
| both/gru_MAPPO | 16.14 / 4.55 / 9.56 / 7.69 | 0.469 / 0.003 / 0.058 / 0.064 | 16.77 / 6.86 / 13.61 / 13.55 | 1.12 / 0.00 / 0.68 / 0.44 | 0.489 / 0.000 / 0.470 / 0.485 | 0.670 / 0.000 / 0.583 / 0.609 | 0.335 / 0.000 / 0.291 / 0.305 | 0.992 / 0.199 | 2 / 8 / 0 | 2/10 | 8 | agent_mix_tv 3, agent_ticks_per_step_rel 7, class_mix_tv 3, partner_cost_per_step_rel 7, partner_high_rate_abs 5, set_mix_tv 5 |
| both/lstm_MAPPO | 16.27 / 3.87 / 8.81 / 7.24 | 0.484 / 0.003 / 0.045 / 0.056 | 15.44 / 5.44 / 12.12 / 12.17 | 1.08 / 0.00 / 0.60 / 0.41 | 0.471 / 0.000 / 0.435 / 0.467 | 0.608 / 0.000 / 0.522 / 0.565 | 0.304 / 0.000 / 0.261 / 0.283 | 0.997 / 0.189 | 0 / 10 / 0 | 0/10 | 10 | agent_mix_tv 6, agent_ticks_per_step_rel 7, class_mix_tv 5, partner_cost_per_step_rel 7, partner_high_rate_abs 8, set_mix_tv 7 |
| cost/allpos_MAPPO | 15.29 / 4.21 / 10.32 / 7.17 | 0.254 / 0.002 / 0.024 / 0.021 | 15.25 / 6.77 / 13.30 / 12.60 | 1.14 / 0.00 / 0.83 / 0.44 | 0.446 / 0.000 / 0.449 / 0.443 | 0.526 / 0.000 / 0.495 / 0.497 | 0.263 / 0.000 / 0.248 / 0.249 | 0.990 / 0.206 | 5 / 5 / 0 | 4/10 | 5 | agent_mix_tv 1, agent_ticks_per_step_rel 1, class_mix_tv 4, partner_cost_per_step_rel 1, partner_high_rate_abs 1, set_mix_tv 2 |
| exposure/allpos_MAPPO | 4.77 / 4.65 / 4.67 / 4.66 | 0.008 / 0.008 / 0.008 / 0.008 | 1.42 / 1.25 / 1.36 / 1.34 | 0.05 / 0.00 / 0.01 / 0.00 | 0.008 / 0.000 / 0.009 / 0.008 | 0.008 / 0.000 / 0.009 / 0.008 | 0.004 / 0.000 / 0.004 / 0.004 | 0.200 / 0.000 | 2 / 0 / 8 | 0/10 | 0 | - |
| neither/allpos_MAPPO | 3.19 / 3.19 / 3.19 / 3.19 | 0.000 / 0.000 / 0.000 / 0.000 | 0.88 / 0.88 / 0.88 / 0.88 | 0.00 / 0.00 / 0.00 / 0.00 | 0.000 / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 / 0.000 | - / 0.000 | 0 / 0 / 10 | 0/10 | 0 | - |

## Decisions

- curriculum: PASS
- MAPPO vs IPPO E1 (descriptive): mean -0.690; MAPPO higher in 2/6 folds, lower in 4; no consistent sign (rule: same sign in at least 5 folds; descriptive only)
- MAPPO vs IPPO P1 (descriptive): mean -0.044; MAPPO higher in 2/6 folds, lower in 4; no consistent sign (rule: same sign in at least 5 folds; descriptive only)
- partner intervention both/NoHistory_IPPO: partner intervention lowered E1/P1, but usage was not matched in 3 of those cells: not attributed to decoupling
- partner intervention both/NoHistory_MAPPO: not shown
- partner intervention both/allpos_IPPO: partner intervention lowered E1/P1, but usage was not matched in 7 of those cells: not attributed to decoupling
- partner intervention both/allpos_MAPPO: partner intervention lowered E1/P1, but usage was not matched in 9 of those cells: not attributed to decoupling
- partner intervention both/gru_MAPPO: partner intervention lowered E1/P1, but usage was not matched in 8 of those cells: not attributed to decoupling
- partner intervention both/lstm_MAPPO: partner intervention lowered E1/P1, but usage was not matched in 10 of those cells: not attributed to decoupling
- partner intervention cost/allpos_MAPPO: partner intervention lowered E1/P1, but usage was not matched in 5 of those cells: not attributed to decoupling
- partner intervention exposure/allpos_MAPPO: not shown
- partner intervention neither/allpos_MAPPO: not shown
