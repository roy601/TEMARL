# TADS-DQN — Tables 5 and 7 independent reconstruction

**Version:** 0.1.0 | **Status:** INDEPENDENT REIMPLEMENTATION — SYNTHETIC SMOKE EXECUTED; ORIGINAL EXPERIMENTS BLOCKED

**Source:** Zhihao Zhao, Xiran Wang, Leyi Shi and Juan Wang, “TADS-DQN: A Trigger-Based Adaptive Deception Strategy Evolution Method Using Deep Q-Networks,” *Modelling* 2026, 7(3), 110. [DOI](https://doi.org/10.3390/modelling7030110) · [Full-text mirror](https://www.researchgate.net/publication/405655836_TADS-DQN_A_Trigger-Based_Adaptive_Deception_Strategy_Evolution_Method_Using_Deep_Q-Networks). See sections 4.2–4.3, 5.1, 5.5–5.6, Tables 5, 7 and A1. The author data statement requires requesting data. Original code was not available for this package.

## 1. What was done and what is not done

The package implements an offline service-role model with 25 locations (five servers × five service types), a PyTorch DQN, prioritized replay, triggers, and independently coded discrete search approximations of the comparison algorithms. It generates new synthetic outcomes, computes ASR statistics and saves raw data and comparisons. It is not a real network emulator, does not connect to any network or produce traffic, and does not contain authors' original software or measurements. No published values are passed to the simulator or training algorithm; they are read only when making the comparison CSV.

- Table 5: all eight rows exercised, including PSO, omitted in an earlier discussion.
- Table 7: all seven rows exercised, including the no-PER variant, omitted in an earlier discussion.
- Smoke run: 28 method/seed executions (one shared full-model seed reused across tables), 560 cycle records, 1,680 step records, 6 passing unit tests, raw aggregation verified independently.
- Full-length protocol: implemented as a command, not executed. Training convergence, statistical agreement and original results are not verified.
- Published tables reproduced and validated: **0/2**. Synthetic table-shaped outputs: **2/2**. These are not interchangeable.
- The uploaded CAMLDS archive was listed, not modified, and no integration with TEMARL was attempted. This is a standalone project.

## 2. Folder and file explanation

```text
tads_dqn_reconstruction/
  README.md                    # This detailed guide
  requirements.txt             # NumPy and PyTorch dependencies
  run.py                       # CLI, training, evaluation, raw logging, aggregation
  audit.py                     # Independent CSV integrity checks
  tads/
    __init__.py                # Python package marker
    env.py                     # Offline model, reward, action encoding, counters
    dqn.py                     # Neural net, training, replay, target net, checkpoints
    baselines.py               # Random, Greedy, PSO, SA, GA, TS, ADE analogues
  reference/
    table5.csv                 # Published values; comparison-only
    table7.csv                 # Published values; comparison-only
  tests/
    test_core.py               # Six functional unit tests
  docs/
    ARTIFACT_RECOVERY.md       # What to request, and evidence gate for upgrading
  results/
    test.log                   # Actual unit-test output
    smoke.log                  # Actual run progress output
    smoke/
      manifest.json            # Versions, source hashes, seeds, settings and status
      integrity.json           # Independent raw-file audit
      raw/                     # One step CSV, cycle CSV, training JSON per method/seed
      models/                  # Locally trained smoke checkpoint weights (not author models)
      table5_simulated.csv     # 8 methods, 20 cycles each
      table5_comparison.csv    # Published versus simulated ASR statistics
      table7_per_run.csv       # 7 variants × 3 seed-level summaries
      table7_simulated.csv     # 7 variants, aggregates across three repeats
      table7_comparison.csv    # ASR comparisons; engineering metrics marked unavailable
```

## 3. Setup (Windows PowerShell)

Extract the ZIP. Open PowerShell in the extracted `tads_dqn_reconstruction` folder. Python 3.11–3.13 with a supported PyTorch wheel is recommended. CPU-only is sufficient; the code uses CPU, one Torch thread, and deterministic operations.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe run.py --profile smoke --table both --out results/my_smoke
.\.venv\Scripts\python.exe audit.py results/my_smoke
```

Use `py -3.11` or a supported installed version if `py -3.12` is unavailable. On Linux/macOS:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python run.py --profile smoke --table both --out results/my_smoke
python audit.py results/my_smoke
```

Dependencies use compatibility ranges, not an exact author lock. See `results/smoke/manifest.json` for the actual tested versions. To compare runs, use the same Python/NumPy/Torch versions, CPU architecture and config. A platform-specific PyTorch wheel may need to be selected from https://pytorch.org/get-started/locally/ . The installation can require internet access, but all experiments themselves are offline.

## 4. Running each experiment

### Table 5 only

```bash
python run.py --profile full --table 5 --out results/table5_full
python audit.py results/table5_full
```

### Table 7 only

```bash
python run.py --profile full --table 7 --out results/table7_full
python audit.py results/table7_full
```

### Both, sharing the first full-model run

```bash
python run.py --profile full --table both --out results/both_full
python audit.py results/both_full
```

On Windows, replace `python` with `.\.venv\Scripts\python.exe` unless the environment is activated. Every `--out` must be a new directory; existing results are never overwritten. The full profile uses 1,000 × 200 steps for each trained DQN, 20 evaluation cycles of 10 steps each, and 3 repetitions for Table 7. The number of evaluation steps per cycle is a reconstruction assumption, not a verified original setting. The smoke profile uses 2 × 50 training steps and 3 evaluation steps per cycle. Full mode may take substantial CPU time; no measured full-runtime estimate is available. Do not use smoke numbers as research results.

The fixed evaluation seeds are 1101, 1102, 1103; Table 5 uses 1101, and Table 7 uses all three. Synthetic workload and initial state are shared across methods at a given seed. Training streams are separate from evaluation, with nonoverlapping seed ranges across evaluation seeds. No seed search or numerical fitting to the paper is used. Checkpoints are saved for inspection but there is no checkpoint-resume command; interrupted runs retain partial CSVs and a manifest when a handled exception occurs. Restart in a fresh output directory. A hard process kill may leave a RUNNING manifest. Full training profiles need not converge, particularly with this simplified state representation.

## 5. Paper-to-code mapping

| Published component | Where implemented | Caveat |
|---|---|---|
| 5 × 5 service-state matrix | `env.py` | Randomized initialization; exactly two genuine replicas per service is our assumption |
| Closed, deceptive, genuine roles | `env.py` | Integer scalar representation 0/1/2, normalized to 0–1 |
| 25 input features; 256, 128 ReLU hidden layers | `dqn.py` | Paper describes 3-bit states but 25 inputs; scalar roles chosen explicitly |
| 10-action reduced space | `env.py:actions` | Five hottest locations × two alternate roles; authors' exact P/Q mapping missing |
| 75-action full space | `env.py:actions` | 25 locations × three roles, including unchanged roles |
| Role changes | `env.py:propose` | Swap real role with another location to maintain availability; not verified author migration code |
| Attack-intensity normalization | `env.py:score` | Synthetic counts divided by assumed capacity 4000; actual per-service capacities missing |
| Reward (state benefit minus switching loss) | `env.py:score` | Weights 0.7/0.3; role sign +1 decoy, −1 real, 0 closed; unit cost per changed cell is assumed |
| Dual trigger | `env.py:trigger` | Periodic every 10 steps (assumption), plus real-service count threshold 4000 |
| DQN | `dqn.py` | Adam 1e-4, gamma .99, batch 32, target update every 100 gradient updates |
| Exploration | `dqn.py` | Linear 1.0 → .01 over 5000 decisions, clipped |
| PER | `dqn.py` | Capacity 10000, exponent .6, beta .4 → 1, TD-error priority with 1e-6 floor; weighted squared TD error |
| Training | `dqn.py:train` | Decision-level transitions accumulate rewards across nondecision steps without time-discount correction; partially observed environment |
| Baseline fitness | `baselines.py` | Same immediate reward and action space; not the original host-chromosome implementations |

The data source is NumPy-generated integer workload counts for two abstract hosts. These are not captured packets, not generated network traffic, and not CAMLDS/CasinoLimit traces. The synthetic workload does not implement the authors' full adaptive attacker or VM dynamics. No packet-level or live-system reproduction is included. This simplification makes it possible for several greedy-like optimizers to converge to the same outcome; it must not be corrected by tuning the workload to match the published results.

## 6. Table 5: published targets and implementation

| Method | Mean ASR | Max | Min | Range | SD | Code |
|---|---:|---:|---:|---:|---:|---|
| PSO | 22.71 | 54.42 | 0.00 | 54.42 | 12.45 | Rounded-index particle swarm |
| SA | 23.56 | 40.50 | 8.26 | 32.24 | 12.19 | Annealed acceptance search |
| GA | 17.80 | 43.95 | 0.94 | 43.01 | 13.26 | Elitism, crossover/mutation analogue |
| Greedy | 23.22 | 40.10 | 1.05 | 39.05 | 11.35 | Highest immediate reward |
| TS | 29.60 | 51.51 | 7.28 | 44.23 | 10.66 | Tabu local-search analogue |
| TADS-DQN | 14.38 | 24.21 | 5.56 | 18.66 | 4.35 | Learned policy |
| ADE | 16.01 | 33.95 | 3.25 | 30.71 | 7.79 | Rounded-index adaptive differential evolution analogue |
| Random | 44.00 | 61.77 | 27.28 | 34.49 | 15.68 | Uniform valid action |

All ASR quantities are percentages; differences are percentage points. Published rounding/range inconsistencies are retained as printed. The original paper uses 20 DoS cycles and eight methods; the original per-cycle traffic, optimizer tuning, initial deployment and exact experiment timing were not made available here. The reconstructed search algorithms use a nominal budget parameter of 40, not equal measured objective-evaluation counts; this does not establish fair optimization-cost comparisons. The small discrete action encoding differs from the paper's population/host encoding.

For each cycle, ASR = 100 × synthetic units assigned to genuine service cells / total offered synthetic units. Counts hitting closed cells remain in the denominator and are separately logged. Cycle ASRs are averaged unweighted across 20 cycles. Standard deviation uses sample SD (ddof=1); original convention is not confirmed. The maximum, minimum and range are computed from these 20 observations, not fabricated from the publication. The decoy-rate metric is additionally logged, but the paper's Table 5 does not report it.

## 7. Table 7: published targets and ablation flags

| Variant key | ASR | SD | Time (ms) | Overhead (%) | Changed component |
|---|---:|---:|---:|---:|---|
| TADS-DQN | 14.38 | 4.35 | 72.5 | 22.7 | None |
| no_reduction | 14.12 | 4.28 | 216.3 | 23.1 | 75 output actions |
| no_event | 18.72 | 8.12 | 68.2 | 20.8 | Periodic trigger only |
| no_per | 16.48 | 6.15 | 81.2 | 22.4 | Uniform replay |
| no_cost | 12.30 | 5.12 | 75.2 | 27.5 | Removes cost penalty; keeps state reward scaling |
| random_switch | 31.20 | 12.45 | 65.6 | 21.8 | Random policy instead of DQN |
| basic_dqn | 22.14 | 9.23 | 70.5 | 21.5 | Full actions, periodic only, uniform replay, no cost |

Each variant is evaluated across 3 × 20 synthetic cycles. ASR and SD are calculated per repeat, then averaged across repeats. Exact author aggregation not verified. `table7_per_run.csv` preserves all repeats for independent analysis; it is preferable to the summary for statistical comparisons. Three runs do not establish robust confidence in relative rankings. No statistical significance claim is made; a future study should preregister a larger independent seed set and uncertainty procedure.

The original inference time is not reproducible on this synthetic backend. `local_decision_ms` measures local policy selection and mapping using a monotonic clock; it excludes network deployment, training and monitoring. It is not the original engineering metric. `switch_proxy_pct` is 100 × (changed roles + newly active roles) / (25 × steps × 2), only a normalized proxy for switching work, not measured CPU/RAM/network overhead. Therefore both engineering metrics in the comparison CSV are intentionally blank and labelled NOT_COMPARABLE.

## 8. Reading results and checking correctness

1. Open `manifest.json` and verify COMPLETED_SYNTHETIC_RUN, source hashes, environment and configuration.
2. Open `raw/*_training.json`. A DQN entry reports decision count, gradient updates and final loss. A heuristic entry has no model training. Training loss alone does not establish policy convergence.
3. Open `raw/*_steps.csv`: each row records method, seed, cycle, step, action, before/after state, counts, reward, switches and newly activated locations. State strings use the role codes in section 5.
4. Open `raw/*_cycles.csv`: one row per cycle with summed counts, ASR, decoy rate, timing and proxy. Confirm total = real + decoy + closed.
5. Run `audit.py` for independent step-to-cycle count and metric validation. It also checks expected execution coverage.
6. Inspect `table5_simulated.csv` and `table7_simulated.csv`; use `table7_per_run.csv` for variability across repeats.
7. `table*_comparison.csv` contains published targets, newly computed synthetic ASR statistics, absolute errors in percentage points, and status. UNVALIDATED_SYNTHETIC is not a pass. Blank NOT_COMPARABLE values are deliberate.
8. Keep test and execution logs. Do not discard failed seeds or select the closest result. If changing code or assumptions, increment version, document it and run to a new directory.

## 9. Limitations and exactly how to address them

| Blocker | Why it matters | Required resolution |
|---|---|---|
| No original code/checkpoints | Cannot claim author-code reproduction | Obtain versioned author repository and model artifacts; verify licenses and hashes |
| No original per-cycle records | ASR comparisons currently measure different data | Request packet-count summaries, timing, real/decoy mapping and raw cycle records for every method |
| Synthetic environment | Ignores adaptive feedback, real load and failures | Obtain author-validated offline environment or sanitized recordings with sufficient state/transition evidence; validate against held-out author observations |
| Unknown original initialization | Can shift ASR strongly | Recover 5×5 initial state and service availability constraints; replace random initialization in separate backend |
| 25 vs 75-bit inputs | Changes neural input meaning | Obtain actual encoding/preprocessing and checkpoint tensor shapes; add explicit versioned observation encoder |
| Action reduction ambiguity | Changes feasible decisions | Recover exact P/Q mapping, tie handling, allowed transitions and migration procedure; replace action mapping and test constraints |
| Trigger interval/capacity ambiguity | Changes how often action is possible | Obtain exact interval, per-service capacities, measurement units and threshold behavior; verify against recorded trigger events |
| Switching penalty not specified | Changes optimization target | Recover the actual cost matrix and units; replace assumed unit penalty, verify reward against original transitions |
| Baseline tuning/code missing | Rankings may be artifacts | Obtain original PSO, SA, GA, TS, ADE code and tuning logs; compare with common information/action constraints and fixed compute budget |
| Training protocol ambiguity | Changes learned policy | Confirm training episodes, terminal flags, time-discount convention, PER update convention and target update cadence; retrain only after verification |
| No original latency/overhead measurements | Cannot compare physical resource use | Obtain original timing scope, hardware, telemetry and overhead formula; compare like-for-like using authorized measurements |
| Small seed set and no original variances | No statistical reproduction claim | Recover paired raw outcomes, prespecify uncertainty/equivalence criteria, and preserve all seeds |
| No resume support | Long interrupted runs need restart | Add atomic optimizer/replay/RNG checkpoints and test restoration before relying on resume; currently run in separate directories |

See `docs/ARTIFACT_RECOVERY.md` for the prioritized artifact request and evidence gate. If author assets cannot be obtained, describe this as an independently implemented, synthetic benchmark. No amount of repeated testing can remedy an unidentifiable original environment.

## 10. Troubleshooting

- `ModuleNotFoundError`: install requirements with the same interpreter used for execution.
- Torch installation fails: select a supported Python and compatible CPU wheel from the official PyTorch installation selector; record versions.
- `FileExistsError`: choose a fresh output directory, e.g. `results/my_smoke_02`.
- Runtime error or interrupted training: preserve existing manifest/logs/raw data, fix the underlying implementation problem, rerun all prespecified conditions under a new directory. Do not tune by published target error.
- DQN seems worse than Greedy or several optimizers tie: this is possible in the simplified environment. Analyze state observability, search objective, fixed capacity and workload assumptions. Do not modify the environment to force a favorable ranking.
- Different local inference times: timing is not deterministic, even if the action trajectory is. Do not compare to the paper's VM timing.
- If no gradient updates occur during a short run: inspect trigger count and replay warmup (32). Do not claim training success based on checkpoint existence alone.

## 11. TEMARL integration — separate future research task

Do not use Table 5/7 percentages as if they were CAMLDS/CasinoLimit honeypot-capture rates. TADS-DQN uses a service-role switching abstraction and real-service hit rate; TEMARL uses sequential traces and its own attack-objective definitions. Keep the original-paper and common-environment evaluations separate.

A legitimate shared-environment benchmark would require a documented mapping from TADS-DQN roles/actions to TEMARL decoy deployment actions, equivalent observations and budgets, identical held-out attack trace partitions and metric definitions, a shared horizon, and a validated counterfactual environment. Compare newly measured common-environment performance rather than comparing published percentages across environments. This archive does not implement that mapping or modify the uploaded CAMLDS project.

## 12. Acceptance checklist

| Gate | Current result |
|---|---|
| Paper and reference values identified | Yes |
| Independent code present | Yes |
| Unit tests | 6/6 passed |
| Smoke run, all configurations | Completed |
| Raw integrity audit | Passed |
| Full independent run | Not executed |
| Original implementation/assets | Missing |
| Original metric equivalence | Not established |
| Published numerical agreement | Not validated |
| Fully reproduced original tables | 0/2 |

This package is useful as a transparent implementation starting point and experiment harness. It is not a completed scientific reproduction. If cited, state that it is an independent reconstruction under synthetic assumptions and disclose the deviations above.
