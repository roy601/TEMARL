# CAM-LDS fold manifest (frozen D1.0 order; used unchanged by EEMARL v.1)

32 folds: 29 variant-held-out, 3 scenario-held-out. 34 attack runs, 7 scenarios. Unit of split = the recorded attack run.

Leakage check (no run in two of train/val/test within a fold): **PASS**. Scenario-held-out folds: the test scenario never appears in training (**PASS**). Variant folds train **only** on the other variants of the test scenario (S1: 16 runs, S3: 4, S6: 3): a within-scenario test of a new variant. About half of their test windows repeat a training window exactly (see WINDOW_OVERLAP.md, `overlap.py`).

Tested scenarios: variant folds S1, S3, S6; scenario folds S2, S3, S6. Never a test run in these 32 folds: S4, S5, S7. (The three-attack world uses its own folds MF1-MF5: S7 is in its held-out runs; S4 and S5 appear only in its descriptive unseen check, tuning_study/results/unseen, 57752dd13.)

| fold | family | test run(s) | test scenario | val run(s) | n train |
|---|---|---|---|---|---|
| 1_autostart_localaccount | variant_held_out | 1_autostart_localaccount | S1 | 1_autostart_pam | 16 |
| 1_autostart_pam | variant_held_out | 1_autostart_pam | S1 | 1_autostart_localaccount | 16 |
| 1_autostart_sshkey | variant_held_out | 1_autostart_sshkey | S1 | 1_autostart_localaccount | 16 |
| 1_cron_localaccount | variant_held_out | 1_cron_localaccount | S1 | 1_autostart_localaccount | 16 |
| 1_cron_pam | variant_held_out | 1_cron_pam | S1 | 1_autostart_localaccount | 16 |
| 1_cron_sshkey | variant_held_out | 1_cron_sshkey | S1 | 1_autostart_localaccount | 16 |
| 1_pwnkit_localaccount | variant_held_out | 1_pwnkit_localaccount | S1 | 1_autostart_localaccount | 16 |
| 1_pwnkit_pam | variant_held_out | 1_pwnkit_pam | S1 | 1_autostart_localaccount | 16 |
| 1_pwnkit_sshkey | variant_held_out | 1_pwnkit_sshkey | S1 | 1_autostart_localaccount | 16 |
| 1_racecondition_localaccount | variant_held_out | 1_racecondition_localaccount | S1 | 1_autostart_localaccount | 16 |
| 1_racecondition_pam | variant_held_out | 1_racecondition_pam | S1 | 1_autostart_localaccount | 16 |
| 1_racecondition_sshkey | variant_held_out | 1_racecondition_sshkey | S1 | 1_autostart_localaccount | 16 |
| 1_sudo_localaccount | variant_held_out | 1_sudo_localaccount | S1 | 1_autostart_localaccount | 16 |
| 1_sudo_pam | variant_held_out | 1_sudo_pam | S1 | 1_autostart_localaccount | 16 |
| 1_sudo_sshkey | variant_held_out | 1_sudo_sshkey | S1 | 1_autostart_localaccount | 16 |
| 1_validaccount_localaccount | variant_held_out | 1_validaccount_localaccount | S1 | 1_autostart_localaccount | 16 |
| 1_validaccount_pam | variant_held_out | 1_validaccount_pam | S1 | 1_autostart_localaccount | 16 |
| 1_validaccount_sshkey | variant_held_out | 1_validaccount_sshkey | S1 | 1_autostart_localaccount | 16 |
| 3_ssh_apt | variant_held_out | 3_ssh_apt | S3 | 3_ssh_healthcheck | 4 |
| 3_ssh_healthcheck | variant_held_out | 3_ssh_healthcheck | S3 | 3_ssh_apt | 4 |
| 3_ssh_puppet | variant_held_out | 3_ssh_puppet | S3 | 3_ssh_apt | 4 |
| 3_vnc_apt | variant_held_out | 3_vnc_apt | S3 | 3_ssh_apt | 4 |
| 3_vnc_healthcheck | variant_held_out | 3_vnc_healthcheck | S3 | 3_ssh_apt | 4 |
| 3_vnc_puppet | variant_held_out | 3_vnc_puppet | S3 | 3_ssh_apt | 4 |
| 6_macro_binary | variant_held_out | 6_macro_binary | S6 | 6_macro_cron | 3 |
| 6_macro_cron | variant_held_out | 6_macro_cron | S6 | 6_macro_binary | 3 |
| 6_plugin | variant_held_out | 6_plugin | S6 | 6_macro_binary | 3 |
| 6_screensharing_binary | variant_held_out | 6_screensharing_binary | S6 | 6_macro_binary | 3 |
| 6_screensharing_cron | variant_held_out | 6_screensharing_cron | S6 | 6_macro_binary | 3 |
| S2 | scenario_held_out | 2_cron;2_rootkit | S2 | 1_autostart_localaccount;3_ssh_apt;6_macro_binary | 29 |
| S3 | scenario_held_out | 3_ssh_apt;3_ssh_healthcheck;3_ssh_puppet;3_vnc_apt;3_vnc_healthcheck;3_vnc_puppet | S3 | 1_autostart_localaccount;2_cron;6_macro_binary | 25 |
| S6 | scenario_held_out | 6_macro_binary;6_macro_cron;6_plugin;6_screensharing_binary;6_screensharing_cron | S6 | 1_autostart_localaccount;2_cron;3_ssh_apt | 26 |

Full train-run lists: `fold_manifest.csv`.
