# S3 exploration pilot

Exploratory validation results. One fold, five seeds, synthetic concurrency. All five paired differences are reported; no significance or automatic PASS claim.

| Condition | Arm | E1 | P1 | Depth | Exposure | Cost/bundle |
|---|---|---|---|---|---|---|
| baseline | allpos_MAPPO | 8.3171 | 0.2325 | 8.3580 | 0.2161 | 9.2277 |
| baseline | allpos_IPPO | 8.8875 | 0.2757 | 8.9182 | 0.2110 | 9.0435 |
| schedule | allpos_MAPPO | 8.8476 | 0.2639 | 8.9302 | 0.1967 | 9.1022 |
| schedule | allpos_IPPO | 8.8584 | 0.2722 | 9.0355 | 0.1998 | 9.4521 |

## Schedule minus baseline, allpos_MAPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | +0.5306 | -0.3225 / +1.4461 / -0.0892 / -0.2441 / +1.8627 |
| P1 | +0.0314 | -0.0069 / +0.0275 / -0.0294 / +0.0186 / +0.1471 |
| depth | +0.5722 | -0.0147 / +1.9196 / -0.3490 / -0.5176 / +1.8225 |
| exposed | -0.0194 | -0.0353 / +0.0196 / -0.0451 / -0.0020 / -0.0343 |
| cost_per_bundle | -0.1255 | +3.1880 / -1.7012 / -0.3625 / -0.3486 / -1.4031 |

## Schedule minus baseline, allpos_IPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | -0.0290 | -0.0118 / -0.1088 / +0.5304 / -1.0559 / +0.5010 |
| P1 | -0.0035 | +0.0137 / +0.0127 / +0.0245 / -0.0618 / -0.0069 |
| depth | +0.1173 | +0.7686 / +0.0020 / +0.3686 / -0.8353 / +0.2824 |
| exposed | -0.0112 | -0.0059 / +0.0353 / -0.0029 / -0.0441 / -0.0382 |
| cost_per_bundle | +0.4086 | +0.9175 / -0.0814 / +0.1098 / +2.5139 / -1.4169 |

## Goal-threatening decisions by proposed response

| Condition | Arm | Decisions | ordinary | low_network | high_environment | lure_credential | lure_file | high_persona |
|---|---|---|---|---|---|---|---|---|
| baseline | allpos_MAPPO | 8917 | 341 | 1117 | 923 | 487 | 314 | 5735 |
| baseline | allpos_IPPO | 9222 | 185 | 701 | 701 | 667 | 1256 | 5712 |
| schedule | allpos_MAPPO | 9100 | 835 | 696 | 713 | 924 | 739 | 5193 |
| schedule | allpos_IPPO | 9328 | 250 | 772 | 689 | 592 | 984 | 6041 |

## Training exploration

| Condition | Arm | Early entropy | Late entropy | Early ordinary/low share, sighted | Late ordinary/low share, sighted |
|---|---|---|---|---|---|
| baseline | allpos_MAPPO | 1.4404 | 0.6155 | 0.2538 | 0.2897 |
| baseline | allpos_IPPO | 1.4766 | 0.5456 | 0.2622 | 0.2895 |
| schedule | allpos_MAPPO | 1.6092 | 0.6334 | 0.2551 | 0.3121 |
| schedule | allpos_IPPO | 1.6149 | 0.5945 | 0.2298 | 0.3035 |

Goal-response counts for every cell are in summary.json; complete training curves, response probabilities, proposed/executed usage and conditional team reward are in each training_diagnostics.json.gz.
Conditional team reward is an association with a joint action, not individual action credit. Goal-response counts also depend on the trajectories reached.
