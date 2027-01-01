# All-scenario CAM-LDS environment diagnosis

Exploratory environment diagnosis, all recorded CAM-LDS scenarios. Not final thesis confirmation.

Focal E1/P1/depth/exposure measure the held-out scenario stream. Cost and joint protection describe the complete two-stream bundle.
All 34 recorded runs appear as focal evaluation attacks. The companion comes from disjoint validation runs. Both streams start at tick zero.
Seven scenario-holdout splits; three seeds; 168 cells. Shared team reward, K=2, matched primary ticks and local actor information.
IPPO has four independent actors/critics/optimizers/value norms. Both learners receive endpoint request/ACK metadata, not peer technique logs.
Initial/final/selected rows are separate. Selected = highest validation E1 among trained checkpoints, P1 tie-break, earliest exact tie.
Historical attacks have been used in development. No significance, final thesis or central-critic-only superiority claim.

| Scenario | Encoder | Learner | Checkpoint | E1 | P1 | Depth | Cost/bundle | Cost/engaged | Exposure | Joint protection |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | allpos | MAPPO_CF | initial | 1.9568 | 0.0278 | 5.6111 | 11.3864 | 2.3273 | 0.2315 | 0.0000 |
| 1 | allpos | MAPPO_CF | final | 2.3920 | 0.0494 | 6.3148 | 4.8738 | 0.5505 | 0.2716 | 0.0000 |
| 1 | allpos | MAPPO_CF | selected | 2.3457 | 0.0556 | 5.9846 | 5.0688 | 0.5673 | 0.2747 | 0.0000 |
| 1 | allpos | independent_IPPO | initial | 1.9568 | 0.0278 | 5.6111 | 11.3864 | 2.3273 | 0.2315 | 0.0000 |
| 1 | allpos | independent_IPPO | final | 2.0772 | 0.0340 | 5.7500 | 3.7759 | 0.5041 | 0.2593 | 0.0000 |
| 1 | allpos | independent_IPPO | selected | 2.2716 | 0.0370 | 7.0370 | 4.3299 | 0.5412 | 0.2870 | 0.0000 |
| 1 | gru_allpos | MAPPO_CF | initial | 1.9938 | 0.0278 | 6.1142 | 11.3586 | 2.1716 | 0.2407 | 0.0000 |
| 1 | gru_allpos | MAPPO_CF | final | 2.1636 | 0.0309 | 5.8086 | 4.5364 | 0.5717 | 0.2716 | 0.0000 |
| 1 | gru_allpos | MAPPO_CF | selected | 2.2191 | 0.0432 | 5.8827 | 5.4725 | 0.7251 | 0.2778 | 0.0000 |
| 1 | gru_allpos | independent_IPPO | initial | 1.9938 | 0.0278 | 6.1142 | 11.3586 | 2.1716 | 0.2407 | 0.0000 |
| 1 | gru_allpos | independent_IPPO | final | 2.1512 | 0.0247 | 6.4043 | 4.7244 | 0.6307 | 0.2654 | 0.0000 |
| 1 | gru_allpos | independent_IPPO | selected | 2.1883 | 0.0525 | 5.8519 | 6.1988 | 0.8355 | 0.2901 | 0.0000 |
| 1 | lstm_allpos | MAPPO_CF | initial | 1.9568 | 0.0278 | 5.8117 | 11.3719 | 2.3531 | 0.2315 | 0.0000 |
| 1 | lstm_allpos | MAPPO_CF | final | 2.2068 | 0.0494 | 5.9691 | 2.8040 | 0.3590 | 0.2716 | 0.0031 |
| 1 | lstm_allpos | MAPPO_CF | selected | 2.1235 | 0.0370 | 5.8025 | 4.5546 | 0.5977 | 0.2716 | 0.0031 |
| 1 | lstm_allpos | independent_IPPO | initial | 1.9568 | 0.0278 | 5.8117 | 11.3719 | 2.3531 | 0.2315 | 0.0000 |
| 1 | lstm_allpos | independent_IPPO | final | 2.0864 | 0.0247 | 5.7222 | 3.4648 | 0.4745 | 0.2778 | 0.0000 |
| 1 | lstm_allpos | independent_IPPO | selected | 2.0988 | 0.0340 | 5.7747 | 3.9377 | 0.5420 | 0.2716 | 0.0000 |
| 1 | no_history | MAPPO_CF | initial | 1.9969 | 0.0278 | 5.5494 | 10.8497 | 2.3352 | 0.2346 | 0.0000 |
| 1 | no_history | MAPPO_CF | final | 1.9907 | 0.0525 | 4.6790 | 5.2120 | 0.6953 | 0.2654 | 0.0031 |
| 1 | no_history | MAPPO_CF | selected | 1.9444 | 0.0370 | 4.6296 | 5.1617 | 0.7066 | 0.2531 | 0.0000 |
| 1 | no_history | independent_IPPO | initial | 1.9969 | 0.0278 | 5.5494 | 10.8497 | 2.3352 | 0.2346 | 0.0000 |
| 1 | no_history | independent_IPPO | final | 2.1420 | 0.0247 | 5.8426 | 3.9404 | 0.5653 | 0.2593 | 0.0000 |
| 1 | no_history | independent_IPPO | selected | 2.1667 | 0.0309 | 5.8611 | 3.9059 | 0.5346 | 0.2623 | 0.0000 |
| 2 | allpos | MAPPO_CF | initial | 4.2778 | 0.0833 | 4.8611 | 11.1000 | 1.8017 | 0.2500 | 0.0000 |
| 2 | allpos | MAPPO_CF | final | 4.6111 | 0.0000 | 5.0000 | 4.9444 | 0.5666 | 0.1389 | 0.0000 |
| 2 | allpos | MAPPO_CF | selected | 4.6389 | 0.0000 | 5.1667 | 6.8056 | 0.8175 | 0.1944 | 0.0000 |
| 2 | allpos | independent_IPPO | initial | 4.2778 | 0.0833 | 4.8611 | 11.1000 | 1.8017 | 0.2500 | 0.0000 |
| 2 | allpos | independent_IPPO | final | 4.5278 | 0.0000 | 5.1667 | 3.5472 | 0.4181 | 0.1389 | 0.0000 |
| 2 | allpos | independent_IPPO | selected | 5.3056 | 0.0000 | 6.1944 | 3.8639 | 0.4143 | 0.1111 | 0.0000 |
| 2 | gru_allpos | MAPPO_CF | initial | 4.2778 | 0.0833 | 4.8889 | 11.1944 | 1.7101 | 0.2500 | 0.0000 |
| 2 | gru_allpos | MAPPO_CF | final | 4.2778 | 0.0000 | 4.7222 | 4.0028 | 0.4538 | 0.0556 | 0.0000 |
| 2 | gru_allpos | MAPPO_CF | selected | 4.8889 | 0.1111 | 5.5278 | 6.8444 | 0.7562 | 0.1389 | 0.0278 |
| 2 | gru_allpos | independent_IPPO | initial | 4.2778 | 0.0833 | 4.8889 | 11.1944 | 1.7101 | 0.2500 | 0.0000 |
| 2 | gru_allpos | independent_IPPO | final | 4.2778 | 0.0000 | 4.5278 | 3.0333 | 0.4023 | 0.1111 | 0.0000 |
| 2 | gru_allpos | independent_IPPO | selected | 4.6667 | 0.0000 | 5.1667 | 3.5472 | 0.4463 | 0.0833 | 0.0000 |
| 2 | lstm_allpos | MAPPO_CF | initial | 4.0833 | 0.0833 | 4.6667 | 10.9417 | 1.8221 | 0.2500 | 0.0000 |
| 2 | lstm_allpos | MAPPO_CF | final | 6.0833 | 0.2778 | 6.9167 | 4.8083 | 0.4106 | 0.1667 | 0.0278 |
| 2 | lstm_allpos | MAPPO_CF | selected | 5.8333 | 0.2222 | 6.9167 | 5.7583 | 0.5313 | 0.1667 | 0.0000 |
| 2 | lstm_allpos | independent_IPPO | initial | 4.0833 | 0.0833 | 4.6667 | 10.9417 | 1.8221 | 0.2500 | 0.0000 |
| 2 | lstm_allpos | independent_IPPO | final | 4.9167 | 0.0833 | 5.2500 | 2.7250 | 0.3293 | 0.1389 | 0.0000 |
| 2 | lstm_allpos | independent_IPPO | selected | 4.7500 | 0.0833 | 4.9444 | 4.1250 | 0.4879 | 0.1667 | 0.0000 |
| 2 | no_history | MAPPO_CF | initial | 4.2222 | 0.0833 | 4.8056 | 10.4778 | 1.7263 | 0.2500 | 0.0000 |
| 2 | no_history | MAPPO_CF | final | 3.6111 | 0.2222 | 4.1389 | 4.2250 | 0.4851 | 0.2500 | 0.0000 |
| 2 | no_history | MAPPO_CF | selected | 5.0833 | 0.2778 | 5.6667 | 7.0667 | 0.7926 | 0.2222 | 0.0000 |
| 2 | no_history | independent_IPPO | initial | 4.2222 | 0.0833 | 4.8056 | 10.4778 | 1.7263 | 0.2500 | 0.0000 |
| 2 | no_history | independent_IPPO | final | 4.4444 | 0.0000 | 4.7500 | 2.8389 | 0.3394 | 0.1111 | 0.0000 |
| 2 | no_history | independent_IPPO | selected | 4.3889 | 0.0000 | 4.7500 | 3.9583 | 0.5053 | 0.1111 | 0.0000 |
| 3 | allpos | MAPPO_CF | initial | 4.7315 | 0.0833 | 4.9722 | 11.8583 | 1.6882 | 0.3241 | 0.0000 |
| 3 | allpos | MAPPO_CF | final | 3.8981 | 0.0000 | 4.1759 | 3.9769 | 0.4391 | 0.3241 | 0.0000 |
| 3 | allpos | MAPPO_CF | selected | 4.0741 | 0.0278 | 4.1667 | 6.2722 | 0.7829 | 0.3981 | 0.0000 |
| 3 | allpos | independent_IPPO | initial | 4.7315 | 0.0833 | 4.9722 | 11.8583 | 1.6882 | 0.3241 | 0.0000 |
| 3 | allpos | independent_IPPO | final | 2.7130 | 0.0000 | 3.1111 | 3.1731 | 0.3686 | 0.2778 | 0.0000 |
| 3 | allpos | independent_IPPO | selected | 3.0278 | 0.0000 | 3.3519 | 4.6648 | 0.6451 | 0.3333 | 0.0000 |
| 3 | gru_allpos | MAPPO_CF | initial | 4.8519 | 0.0833 | 5.1204 | 11.8806 | 1.6617 | 0.3333 | 0.0000 |
| 3 | gru_allpos | MAPPO_CF | final | 2.6852 | 0.0000 | 3.0463 | 2.2741 | 0.3379 | 0.3148 | 0.0000 |
| 3 | gru_allpos | MAPPO_CF | selected | 3.4815 | 0.0185 | 3.5833 | 3.8963 | 0.4510 | 0.3056 | 0.0185 |
| 3 | gru_allpos | independent_IPPO | initial | 4.8519 | 0.0833 | 5.1204 | 11.8806 | 1.6617 | 0.3333 | 0.0000 |
| 3 | gru_allpos | independent_IPPO | final | 3.3981 | 0.0000 | 3.2407 | 1.9519 | 0.2562 | 0.2685 | 0.0000 |
| 3 | gru_allpos | independent_IPPO | selected | 3.0833 | 0.0000 | 2.9167 | 1.9750 | 0.2664 | 0.2963 | 0.0000 |
| 3 | lstm_allpos | MAPPO_CF | initial | 4.6389 | 0.0833 | 4.8889 | 11.7315 | 1.6980 | 0.3241 | 0.0000 |
| 3 | lstm_allpos | MAPPO_CF | final | 2.8704 | 0.0000 | 3.2037 | 2.0944 | 0.2575 | 0.2593 | 0.0000 |
| 3 | lstm_allpos | MAPPO_CF | selected | 2.8611 | 0.0000 | 3.1574 | 2.0648 | 0.2592 | 0.2778 | 0.0000 |
| 3 | lstm_allpos | independent_IPPO | initial | 4.6389 | 0.0833 | 4.8889 | 11.7315 | 1.6980 | 0.3241 | 0.0000 |
| 3 | lstm_allpos | independent_IPPO | final | 3.5278 | 0.0000 | 3.2963 | 2.8806 | 0.3589 | 0.3148 | 0.0000 |
| 3 | lstm_allpos | independent_IPPO | selected | 3.4537 | 0.0000 | 3.2315 | 3.2306 | 0.4198 | 0.2963 | 0.0000 |
| 3 | no_history | MAPPO_CF | initial | 4.6574 | 0.0833 | 4.9074 | 11.1981 | 1.6672 | 0.3241 | 0.0000 |
| 3 | no_history | MAPPO_CF | final | 2.6389 | 0.0000 | 3.0648 | 1.8981 | 0.3401 | 0.2870 | 0.0000 |
| 3 | no_history | MAPPO_CF | selected | 4.6389 | 0.0833 | 4.8519 | 6.2806 | 0.7219 | 0.3611 | 0.0000 |
| 3 | no_history | independent_IPPO | initial | 4.6574 | 0.0833 | 4.9074 | 11.1981 | 1.6672 | 0.3241 | 0.0000 |
| 3 | no_history | independent_IPPO | final | 2.8704 | 0.0000 | 2.7315 | 2.9815 | 0.3920 | 0.3333 | 0.0000 |
| 3 | no_history | independent_IPPO | selected | 3.0741 | 0.0000 | 2.9074 | 3.3380 | 0.4786 | 0.3333 | 0.0000 |
| 4 | allpos | MAPPO_CF | initial | 0.4444 | NA | 0.4444 | 9.6778 | 2.9632 | 0.1667 | 0.0000 |
| 4 | allpos | MAPPO_CF | final | 0.5000 | NA | 0.5000 | 4.4556 | 0.6398 | 0.1111 | 0.1667 |
| 4 | allpos | MAPPO_CF | selected | 0.4444 | NA | 0.4444 | 5.7111 | 1.3322 | 0.1111 | 0.0556 |
| 4 | allpos | independent_IPPO | initial | 0.4444 | NA | 0.4444 | 9.6778 | 2.9632 | 0.1667 | 0.0000 |
| 4 | allpos | independent_IPPO | final | 0.6667 | NA | 0.6667 | 2.5833 | 0.5104 | 0.1667 | 0.1667 |
| 4 | allpos | independent_IPPO | selected | 0.6667 | NA | 0.6667 | 2.0056 | 0.3479 | 0.1667 | 0.1667 |
| 4 | gru_allpos | MAPPO_CF | initial | 0.5000 | NA | 0.5000 | 9.7278 | 2.7385 | 0.1667 | 0.0000 |
| 4 | gru_allpos | MAPPO_CF | final | 0.5556 | NA | 0.5556 | 4.0667 | 0.6069 | 0.1111 | 0.1667 |
| 4 | gru_allpos | MAPPO_CF | selected | 0.5556 | NA | 0.5556 | 4.0667 | 0.5814 | 0.1111 | 0.1667 |
| 4 | gru_allpos | independent_IPPO | initial | 0.5000 | NA | 0.5000 | 9.7278 | 2.7385 | 0.1667 | 0.0000 |
| 4 | gru_allpos | independent_IPPO | final | 0.5000 | NA | 0.5000 | 2.3833 | 0.4182 | 0.1111 | 0.1667 |
| 4 | gru_allpos | independent_IPPO | selected | 0.6111 | NA | 0.6111 | 3.5222 | 0.5548 | 0.1667 | 0.1667 |
| 4 | lstm_allpos | MAPPO_CF | initial | 0.4444 | NA | 0.4444 | 9.5889 | 3.1548 | 0.1667 | 0.0000 |
| 4 | lstm_allpos | MAPPO_CF | final | 0.5000 | NA | 0.5000 | 2.2167 | 0.3586 | 0.1111 | 0.2778 |
| 4 | lstm_allpos | MAPPO_CF | selected | 0.5000 | NA | 0.5000 | 2.2333 | 0.4082 | 0.1111 | 0.1667 |
| 4 | lstm_allpos | independent_IPPO | initial | 0.4444 | NA | 0.4444 | 9.5889 | 3.1548 | 0.1667 | 0.0000 |
| 4 | lstm_allpos | independent_IPPO | final | 0.6111 | NA | 0.6111 | 2.4000 | 0.4350 | 0.1667 | 0.1111 |
| 4 | lstm_allpos | independent_IPPO | selected | 0.6111 | NA | 0.6111 | 2.4000 | 0.4350 | 0.1667 | 0.1111 |
| 4 | no_history | MAPPO_CF | initial | 0.5000 | NA | 0.5000 | 9.0944 | 2.8926 | 0.1667 | 0.0000 |
| 4 | no_history | MAPPO_CF | final | 0.3889 | NA | 0.3889 | 3.2611 | 0.5633 | 0.1111 | 0.1111 |
| 4 | no_history | MAPPO_CF | selected | 0.6111 | NA | 0.6111 | 5.4611 | 1.1000 | 0.1111 | 0.0556 |
| 4 | no_history | independent_IPPO | initial | 0.5000 | NA | 0.5000 | 9.0944 | 2.8926 | 0.1667 | 0.0000 |
| 4 | no_history | independent_IPPO | final | 0.5556 | NA | 0.5556 | 3.2333 | 0.5816 | 0.1667 | 0.1667 |
| 4 | no_history | independent_IPPO | selected | 0.6111 | NA | 0.6111 | 2.3944 | 0.4439 | 0.1667 | 0.1111 |
| 5 | allpos | MAPPO_CF | initial | 0.1667 | 0.0000 | 0.3333 | 10.2889 | 3.4296 | 0.0000 | 0.0000 |
| 5 | allpos | MAPPO_CF | final | 0.1667 | 0.0000 | 0.3333 | 4.0778 | 0.6570 | 0.0000 | 0.0000 |
| 5 | allpos | MAPPO_CF | selected | 0.1667 | 0.0000 | 0.3333 | 5.1500 | 0.9540 | 0.0000 | 0.0000 |
| 5 | allpos | independent_IPPO | initial | 0.1667 | 0.0000 | 0.3333 | 10.2889 | 3.4296 | 0.0000 | 0.0000 |
| 5 | allpos | independent_IPPO | final | 0.1667 | 0.0000 | 0.3333 | 2.1333 | 0.5652 | 0.0000 | 0.0000 |
| 5 | allpos | independent_IPPO | selected | 0.1667 | 0.0000 | 0.3333 | 2.1167 | 0.5105 | 0.0000 | 0.0000 |
| 5 | gru_allpos | MAPPO_CF | initial | 0.1667 | 0.0000 | 0.3333 | 10.2611 | 3.3872 | 0.0000 | 0.0000 |
| 5 | gru_allpos | MAPPO_CF | final | 0.1667 | 0.0000 | 0.3333 | 2.5500 | 0.3831 | 0.0000 | 0.0000 |
| 5 | gru_allpos | MAPPO_CF | selected | 0.5000 | 0.1667 | 0.6667 | 4.2778 | 0.5526 | 0.0000 | 0.0000 |
| 5 | gru_allpos | independent_IPPO | initial | 0.1667 | 0.0000 | 0.3333 | 10.2611 | 3.3872 | 0.0000 | 0.0000 |
| 5 | gru_allpos | independent_IPPO | final | 0.1667 | 0.0000 | 0.3333 | 2.4500 | 0.4485 | 0.0000 | 0.0000 |
| 5 | gru_allpos | independent_IPPO | selected | 0.1667 | 0.0000 | 0.3333 | 2.8056 | 0.5952 | 0.0000 | 0.0000 |
| 5 | lstm_allpos | MAPPO_CF | initial | 0.1667 | 0.0000 | 0.3333 | 10.1833 | 3.7215 | 0.0000 | 0.0000 |
| 5 | lstm_allpos | MAPPO_CF | final | 0.1667 | 0.0000 | 0.3333 | 2.8556 | 0.4278 | 0.0000 | 0.0000 |
| 5 | lstm_allpos | MAPPO_CF | selected | 0.1667 | 0.0000 | 0.3333 | 3.1722 | 0.5367 | 0.0000 | 0.0000 |
| 5 | lstm_allpos | independent_IPPO | initial | 0.1667 | 0.0000 | 0.3333 | 10.1833 | 3.7215 | 0.0000 | 0.0000 |
| 5 | lstm_allpos | independent_IPPO | final | 0.1667 | 0.0000 | 0.3333 | 3.0167 | 0.5678 | 0.0000 | 0.0000 |
| 5 | lstm_allpos | independent_IPPO | selected | 0.1667 | 0.0000 | 0.3333 | 3.1389 | 0.5827 | 0.0000 | 0.0000 |
| 5 | no_history | MAPPO_CF | initial | 0.1667 | 0.0000 | 0.3333 | 9.6722 | 3.4785 | 0.0000 | 0.0000 |
| 5 | no_history | MAPPO_CF | final | 0.1667 | 0.0000 | 0.3333 | 3.0556 | 0.5382 | 0.0000 | 0.0000 |
| 5 | no_history | MAPPO_CF | selected | 0.1667 | 0.0000 | 0.3333 | 4.9056 | 0.9919 | 0.0000 | 0.0000 |
| 5 | no_history | independent_IPPO | initial | 0.1667 | 0.0000 | 0.3333 | 9.6722 | 3.4785 | 0.0000 | 0.0000 |
| 5 | no_history | independent_IPPO | final | 0.1667 | 0.0000 | 0.3333 | 3.4056 | 0.6494 | 0.0000 | 0.0000 |
| 5 | no_history | independent_IPPO | selected | 0.1667 | 0.0000 | 0.3333 | 3.4056 | 0.6494 | 0.0000 | 0.0000 |
| 6 | allpos | MAPPO_CF | initial | 2.7444 | 0.0000 | 2.9444 | 14.5278 | 2.6184 | 0.1333 | 0.0000 |
| 6 | allpos | MAPPO_CF | final | 2.3667 | 0.0333 | 2.0000 | 4.6978 | 0.5001 | 0.0667 | 0.0111 |
| 6 | allpos | MAPPO_CF | selected | 2.6000 | 0.0333 | 2.2000 | 7.5811 | 0.9536 | 0.1000 | 0.0111 |
| 6 | allpos | independent_IPPO | initial | 2.7444 | 0.0000 | 2.9444 | 14.5278 | 2.6184 | 0.1333 | 0.0000 |
| 6 | allpos | independent_IPPO | final | 0.9333 | 0.0000 | 1.2000 | 3.7056 | 0.6076 | 0.0667 | 0.0000 |
| 6 | allpos | independent_IPPO | selected | 0.8333 | 0.0000 | 0.9667 | 4.3200 | 0.7834 | 0.0667 | 0.0000 |
| 6 | gru_allpos | MAPPO_CF | initial | 2.7111 | 0.0000 | 2.9556 | 14.5811 | 2.5612 | 0.1333 | 0.0000 |
| 6 | gru_allpos | MAPPO_CF | final | 2.9333 | 0.0000 | 3.2000 | 8.3444 | 0.8381 | 0.1333 | 0.0000 |
| 6 | gru_allpos | MAPPO_CF | selected | 3.0000 | 0.0000 | 3.1333 | 8.0956 | 0.8371 | 0.1333 | 0.0000 |
| 6 | gru_allpos | independent_IPPO | initial | 2.7111 | 0.0000 | 2.9556 | 14.5811 | 2.5612 | 0.1333 | 0.0000 |
| 6 | gru_allpos | independent_IPPO | final | 0.8333 | 0.0000 | 0.9667 | 3.3167 | 0.5448 | 0.0667 | 0.0000 |
| 6 | gru_allpos | independent_IPPO | selected | 0.8333 | 0.0000 | 0.9667 | 4.0422 | 0.6777 | 0.0667 | 0.0000 |
| 6 | lstm_allpos | MAPPO_CF | initial | 2.8000 | 0.0000 | 3.0000 | 14.3789 | 2.5999 | 0.1444 | 0.0000 |
| 6 | lstm_allpos | MAPPO_CF | final | 2.6333 | 0.0000 | 2.8000 | 2.8189 | 0.3540 | 0.1333 | 0.0000 |
| 6 | lstm_allpos | MAPPO_CF | selected | 2.1667 | 0.0000 | 2.3333 | 2.2156 | 0.2914 | 0.1000 | 0.0000 |
| 6 | lstm_allpos | independent_IPPO | initial | 2.8000 | 0.0000 | 3.0000 | 14.3789 | 2.5999 | 0.1444 | 0.0000 |
| 6 | lstm_allpos | independent_IPPO | final | 0.8333 | 0.0000 | 0.9667 | 2.8211 | 0.4938 | 0.0667 | 0.0000 |
| 6 | lstm_allpos | independent_IPPO | selected | 0.8333 | 0.0000 | 0.9667 | 3.1189 | 0.6368 | 0.0667 | 0.0000 |
| 6 | no_history | MAPPO_CF | initial | 2.5000 | 0.0000 | 2.9000 | 13.9100 | 2.8189 | 0.1667 | 0.0000 |
| 6 | no_history | MAPPO_CF | final | 3.0333 | 0.0333 | 2.6667 | 6.2544 | 0.7445 | 0.1000 | 0.0000 |
| 6 | no_history | MAPPO_CF | selected | 2.4000 | 0.0000 | 2.6000 | 6.7544 | 0.8815 | 0.1000 | 0.0000 |
| 6 | no_history | independent_IPPO | initial | 2.5000 | 0.0000 | 2.9000 | 13.9100 | 2.8189 | 0.1667 | 0.0000 |
| 6 | no_history | independent_IPPO | final | 1.5667 | 0.0000 | 1.6000 | 3.7711 | 0.5107 | 0.1000 | 0.0000 |
| 6 | no_history | independent_IPPO | selected | 2.4000 | 0.0000 | 2.6333 | 5.0778 | 0.7064 | 0.1333 | 0.0000 |
| 7 | allpos | MAPPO_CF | initial | 2.2778 | 0.6667 | 2.9444 | 9.9833 | 2.1646 | 0.2222 | 0.0000 |
| 7 | allpos | MAPPO_CF | final | 1.9444 | 0.3889 | 2.3333 | 5.9500 | 0.6535 | 0.2222 | 0.1667 |
| 7 | allpos | MAPPO_CF | selected | 2.4444 | 0.3889 | 2.8333 | 5.6056 | 0.7083 | 0.2778 | 0.1111 |
| 7 | allpos | independent_IPPO | initial | 2.2778 | 0.6667 | 2.9444 | 9.9833 | 2.1646 | 0.2222 | 0.0000 |
| 7 | allpos | independent_IPPO | final | 2.0000 | 0.2222 | 2.2222 | 1.9778 | 0.2826 | 0.3333 | 0.0556 |
| 7 | allpos | independent_IPPO | selected | 2.1667 | 0.3889 | 2.5556 | 2.1722 | 0.3227 | 0.2222 | 0.0556 |
| 7 | gru_allpos | MAPPO_CF | initial | 2.2778 | 0.6111 | 2.8889 | 9.9722 | 2.1200 | 0.2778 | 0.0000 |
| 7 | gru_allpos | MAPPO_CF | final | 1.8333 | 0.3333 | 2.1667 | 1.7611 | 0.2478 | 0.2222 | 0.1111 |
| 7 | gru_allpos | MAPPO_CF | selected | 1.8333 | 0.2222 | 2.0556 | 3.9056 | 0.5226 | 0.2222 | 0.0556 |
| 7 | gru_allpos | independent_IPPO | initial | 2.2778 | 0.6111 | 2.8889 | 9.9722 | 2.1200 | 0.2778 | 0.0000 |
| 7 | gru_allpos | independent_IPPO | final | 2.3333 | 0.4444 | 2.7778 | 2.5000 | 0.3533 | 0.2222 | 0.0556 |
| 7 | gru_allpos | independent_IPPO | selected | 2.3333 | 0.4444 | 2.7778 | 2.6056 | 0.3416 | 0.2222 | 0.1111 |
| 7 | lstm_allpos | MAPPO_CF | initial | 2.1667 | 0.5556 | 2.7222 | 9.8722 | 2.4328 | 0.2778 | 0.0000 |
| 7 | lstm_allpos | MAPPO_CF | final | 1.9444 | 0.3889 | 2.3333 | 2.0500 | 0.2527 | 0.2778 | 0.1667 |
| 7 | lstm_allpos | MAPPO_CF | selected | 1.7778 | 0.3889 | 2.1667 | 2.1556 | 0.2744 | 0.1667 | 0.1667 |
| 7 | lstm_allpos | independent_IPPO | initial | 2.1667 | 0.5556 | 2.7222 | 9.8722 | 2.4328 | 0.2778 | 0.0000 |
| 7 | lstm_allpos | independent_IPPO | final | 2.2778 | 0.6111 | 2.8889 | 2.4000 | 0.3394 | 0.2778 | 0.0556 |
| 7 | lstm_allpos | independent_IPPO | selected | 2.1667 | 0.5000 | 2.6667 | 2.4000 | 0.3489 | 0.2778 | 0.0556 |
| 7 | no_history | MAPPO_CF | initial | 2.2778 | 0.6667 | 2.9444 | 9.3944 | 2.0384 | 0.2222 | 0.0000 |
| 7 | no_history | MAPPO_CF | final | 1.9444 | 0.4444 | 2.3889 | 4.0444 | 0.5301 | 0.1667 | 0.1111 |
| 7 | no_history | MAPPO_CF | selected | 1.5000 | 0.1667 | 1.6667 | 4.4556 | 0.6007 | 0.1667 | 0.0556 |
| 7 | no_history | independent_IPPO | initial | 2.2778 | 0.6667 | 2.9444 | 9.3944 | 2.0384 | 0.2222 | 0.0000 |
| 7 | no_history | independent_IPPO | final | 2.3333 | 0.5556 | 2.8889 | 2.0556 | 0.2705 | 0.2222 | 0.1111 |
| 7 | no_history | independent_IPPO | selected | 2.1111 | 0.5556 | 2.6667 | 2.3389 | 0.3304 | 0.2222 | 0.1111 |
| overall_macro | allpos | MAPPO_CF | initial | 2.3713 | 0.1435 | 3.1587 | 11.2604 | 2.4276 | 0.1897 | 0.0000 |
| overall_macro | allpos | MAPPO_CF | final | 2.2684 | 0.0786 | 2.9511 | 4.7109 | 0.5724 | 0.1621 | 0.0492 |
| overall_macro | allpos | MAPPO_CF | selected | 2.3877 | 0.0843 | 3.0184 | 6.0278 | 0.8737 | 0.1937 | 0.0254 |
| overall_macro | allpos | independent_IPPO | initial | 2.3713 | 0.1435 | 3.1587 | 11.2604 | 2.4276 | 0.1897 | 0.0000 |
| overall_macro | allpos | independent_IPPO | final | 1.8692 | 0.0427 | 2.6357 | 2.9852 | 0.4652 | 0.1775 | 0.0317 |
| overall_macro | allpos | independent_IPPO | selected | 2.0626 | 0.0710 | 3.0151 | 3.3533 | 0.5093 | 0.1696 | 0.0317 |
| overall_macro | gru_allpos | MAPPO_CF | initial | 2.3970 | 0.1343 | 3.2573 | 11.2823 | 2.3358 | 0.2003 | 0.0000 |
| overall_macro | gru_allpos | MAPPO_CF | final | 2.0879 | 0.0607 | 2.8332 | 3.9336 | 0.4913 | 0.1584 | 0.0397 |
| overall_macro | gru_allpos | MAPPO_CF | selected | 2.3541 | 0.0936 | 3.0578 | 5.2227 | 0.6323 | 0.1698 | 0.0384 |
| overall_macro | gru_allpos | independent_IPPO | initial | 2.3970 | 0.1343 | 3.2573 | 11.2823 | 2.3358 | 0.2003 | 0.0000 |
| overall_macro | gru_allpos | independent_IPPO | final | 1.9515 | 0.0782 | 2.6787 | 2.9085 | 0.4363 | 0.1493 | 0.0317 |
| overall_macro | gru_allpos | independent_IPPO | selected | 1.9832 | 0.0828 | 2.6606 | 3.5281 | 0.5311 | 0.1608 | 0.0397 |
| overall_macro | lstm_allpos | MAPPO_CF | initial | 2.3224 | 0.1250 | 3.1239 | 11.1526 | 2.5403 | 0.1992 | 0.0000 |
| overall_macro | lstm_allpos | MAPPO_CF | final | 2.3436 | 0.1193 | 3.1509 | 2.8068 | 0.3458 | 0.1743 | 0.0679 |
| overall_macro | lstm_allpos | MAPPO_CF | selected | 2.2041 | 0.1080 | 3.0300 | 3.1649 | 0.4141 | 0.1563 | 0.0481 |
| overall_macro | lstm_allpos | independent_IPPO | initial | 2.3224 | 0.1250 | 3.1239 | 11.1526 | 2.5403 | 0.1992 | 0.0000 |
| overall_macro | lstm_allpos | independent_IPPO | final | 2.0600 | 0.1199 | 2.7241 | 2.8154 | 0.4284 | 0.1775 | 0.0238 |
| overall_macro | lstm_allpos | independent_IPPO | selected | 2.0115 | 0.1029 | 2.6469 | 3.1930 | 0.4933 | 0.1780 | 0.0238 |
| overall_macro | no_history | MAPPO_CF | initial | 2.3316 | 0.1435 | 3.1343 | 10.6567 | 2.4224 | 0.1949 | 0.0000 |
| overall_macro | no_history | MAPPO_CF | final | 1.9677 | 0.1254 | 2.5229 | 3.9930 | 0.5567 | 0.1686 | 0.0322 |
| overall_macro | no_history | MAPPO_CF | selected | 2.3349 | 0.0941 | 2.9085 | 5.7265 | 0.8279 | 0.1735 | 0.0159 |
| overall_macro | no_history | independent_IPPO | initial | 2.3316 | 0.1435 | 3.1343 | 10.6567 | 2.4224 | 0.1949 | 0.0000 |
| overall_macro | no_history | independent_IPPO | final | 2.0113 | 0.0967 | 2.6717 | 3.1752 | 0.4727 | 0.1704 | 0.0397 |
| overall_macro | no_history | independent_IPPO | selected | 2.1312 | 0.0977 | 2.8233 | 3.4884 | 0.5212 | 0.1756 | 0.0317 |

## Rule controls (same report episodes)

| Scenario | Rule | E1 | P1 | Depth | Cost/bundle |
|---|---|---:|---:|---:|---:|
| 1 | fixed_1 | 2.8148 | 0.0000 | 10.9167 | 7.9136 |
| 1 | fixed_4 | 2.3241 | 0.0741 | 5.9722 | 8.5914 |
| 1 | local_greedy | 3.4506 | 0.0000 | 2.3025 | 14.8901 |
| 1 | protocol | 4.0463 | 0.1451 | 3.9537 | 14.4614 |
| 1 | no_handoffs | 2.4815 | 0.1049 | 4.2099 | 12.0636 |
| 2 | fixed_1 | 4.5000 | 0.0000 | 4.5000 | 7.5556 |
| 2 | fixed_4 | 5.5833 | 0.5000 | 6.7500 | 9.3444 |
| 2 | local_greedy | 4.5000 | 0.0000 | 4.8889 | 13.4000 |
| 2 | protocol | 1.8889 | 0.0278 | 2.1667 | 13.4611 |
| 2 | no_handoffs | 2.5556 | 0.0556 | 2.9444 | 11.7667 |
| 3 | fixed_1 | 3.1111 | 0.0000 | 2.7778 | 7.9444 |
| 3 | fixed_4 | 5.8611 | 0.1944 | 6.8333 | 9.3926 |
| 3 | local_greedy | 6.7315 | 0.0000 | 5.0833 | 15.4444 |
| 3 | protocol | 4.1481 | 0.0648 | 3.5093 | 15.3130 |
| 3 | no_handoffs | 4.4907 | 0.0000 | 4.3704 | 13.6694 |
| 4 | fixed_1 | 0.6667 | NA | 0.6667 | 6.8444 |
| 4 | fixed_4 | 0.1667 | NA | 0.1667 | 8.2000 |
| 4 | local_greedy | 0.6667 | NA | 0.6667 | 10.9333 |
| 4 | protocol | 2.7778 | NA | 1.7222 | 10.9722 |
| 4 | no_handoffs | 1.1111 | NA | 0.9444 | 8.3500 |
| 5 | fixed_1 | 0.1667 | 0.0000 | 0.3333 | 6.8444 |
| 5 | fixed_4 | 0.1667 | 0.0000 | 0.3333 | 8.2000 |
| 5 | local_greedy | 0.5000 | 0.1667 | 0.6667 | 10.6667 |
| 5 | protocol | 0.1667 | 0.0000 | 0.3333 | 8.9444 |
| 5 | no_handoffs | 0.1667 | 0.0000 | 0.3333 | 7.9944 |
| 6 | fixed_1 | 3.3333 | 0.0000 | 3.4000 | 10.1289 |
| 6 | fixed_4 | 3.3667 | 0.0333 | 3.0000 | 10.9956 |
| 6 | local_greedy | 6.7333 | 0.0333 | 3.1667 | 19.9511 |
| 6 | protocol | 5.5444 | 0.1111 | 3.0556 | 17.3211 |
| 6 | no_handoffs | 2.8000 | 0.0667 | 2.4000 | 16.3633 |
| 7 | fixed_1 | 2.6667 | 0.0000 | 2.6667 | 7.1111 |
| 7 | fixed_4 | 2.1667 | 0.8333 | 3.0000 | 8.3333 |
| 7 | local_greedy | 2.2778 | 0.0000 | 2.2778 | 11.6889 |
| 7 | protocol | 1.2222 | 0.3889 | 1.8889 | 9.3111 |
| 7 | no_handoffs | 1.5000 | 0.4444 | 2.0556 | 8.2111 |

NA means no eligible target; it is never converted to zero. Overall is an equally weighted scenario/seed macro mean over defined values.
S4 inherits the original unavailable-target-zone mapping; S4/S5/S7 each have one recorded run.
See DIAGNOSIS.md and summary.json for learning curves, per-seed results, cost partitions, exposure, collector misses and paired sensitivity deltas.
