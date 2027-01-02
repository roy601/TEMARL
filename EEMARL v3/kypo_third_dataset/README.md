# kypo_third_dataset — EEMARL v3 Step 3 (KYPO verification dataset)

A third, independent Linux-CTF corpus to **verify** the CasinoLimit result: the KYPO shell-command dataset
(Švábenský, Vykopal, Seda, Čeleda, *Data in Brief* 38:107398, 2021; Zenodo record **8136017**, CC BY 4.0).

**Step 3a (this folder) is built, self-tested, and the labelling protocol is FROZEN (2027‑01‑02).** See
[`LABELING_PROTOCOL.md`](LABELING_PROTOCOL.md) for the full specification, the pinned file hashes, and the measured
coverage. Step 3b (step builder, split, world) may now be built against it.

## Get the data (not committed; 402 KB)

    https://zenodo.org/records/8136017/files/data.zip?download=1
    MD5 a11b58d28a4c7d16482e84ed9540e238   SHA-256 f1922981d9e96f8b02ac4e1a4608468189d8fe59a28228c3e0e6be27f4d6f176

Keep it in its own folder (untrusted downloaded data) and run everything with `python -I`, passing the zip path as an
argument.

## Commands

    # coverage audit + the 400-command human sample sheet
    python -I kypo_audit.py PATH/TO/data.zip --out OUTDIR

    # after Apurba and Tushit each fill their column of OUTDIR/sample.tsv, independently:
    python -I kypo_audit.py PATH/TO/data.zip --out OUTDIR --kappa OUTDIR/sample.filled.tsv

    # self-test (fast part needs no zip)
    python -I test_kypo.py PATH/TO/data.zip
    python -I test_kypo.py --fast

## What is here

| File | What it does |
|---|---|
| `kypo_source.py` | reads the zip: integrity check, topology check, UTC time order, zone by IP. Reads only. |
| `kypo_label.py` | the rule labeller (command → set of CasinoLimit's 66 ATT&CK techniques). FROZEN 1.1. |
| `kypo_crosscheck.py` | independent AI cross-check of the rule (exploratory, NOT frozen, NOT human κ). |
| `kypo_audit.py` | label-coverage audit, the stratified 400-command sample, and Cohen's κ. |
| `test_kypo.py` | 25-check self-test (determinism, zone rule, vocabulary, κ maths, sample size). |
| `LABELING_PROTOCOL.md` | the frozen protocol (status, pinned hashes, revision log). |

## Not built yet (Step 3b+, after the protocol is frozen)

The KYPO step builder (`out/steps.jsonl` + `vocab.json` in the CasinoLimit format), the trainee split (stratified by
training), the v3 world wrapper, and the deployable-headroom gates — then a frozen confirmation opened once, like
CasinoLimit.
