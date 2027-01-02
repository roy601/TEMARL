# KYPO third-dataset labelling protocol (EEMARL v3, Step 3) — DRAFT

**Status: DRAFT.** This document must be reviewed and frozen (a committed SHA, like CRITERIA_v3) **before** any model,
split, or score is computed on KYPO. It defines how raw KYPO shell commands become the same kind of labelled,
zoned, time-ordered step corpus as `casinolimit_real/out/steps.jsonl`, so the frozen CL‑D1.0 world and encoder read it
unchanged.

Written for: the thesis committee and the two human labellers (Apurba Roy and Tushit Roy).

## 1. Why KYPO needs its own protocol

CasinoLimit ships **its own reviewed ATT&CK technique labels** — the dataset's `output/system_labels/<instance>.json`,
produced by the CasinoLimit authors (`labelled_by`: auto-triggers, validation1, validation2). The thesis only
extracted and time-ordered them (`dataset_survey/casinolimit_steps.py`).

The KYPO dataset (Švábenský et al., 2021; Zenodo 8136017) ships **no technique labels** — only raw shell commands with
a timestamp, host, IP and working directory. Therefore every KYPO label is **made by this thesis**. To make that
defensible:

1. the labels are produced by a **written, deterministic rule** (`kypo_label.py`), frozen with this document;
2. the rule's output is checked against a **human double-labelling** of 400 commands by two people (Apurba, Tushit),
   independently, measuring Cohen's κ (target **κ ≥ 0.70**) and the rule-vs-human agreement;
3. every known limitation is declared here in advance (Section 6).

KYPO is a **verification** dataset (does the CasinoLimit story replicate on an independent Linux-CTF corpus?), not a
primary result. Its labels being thesis-made, not author-provided, is the reason it is verification, not headline.

## 2. Source and integrity

* File: `data.zip` of Zenodo record **8136017** (v4), CC BY 4.0.
  MD5 `a11b58d28a4c7d16482e84ed9540e238`, SHA‑256 `f1922981…4d6f176`, 411,710 bytes. `kypo_source.verify_zip` refuses
  anything else.
* Citation (required by CC BY): V. Švábenský, J. Vykopal, P. Seda, P. Čeleda. *Dataset of shell commands used by
  participants of hands-on cybersecurity training.* Data in Brief 38:107398, 2021. doi:10.1016/j.dib.2021.107398.
* 275 sandbox files, 21,108 command records, 7 training scenarios (House of cards, Junior hacker, Junior hacker
  adaptive, Locust 3302, SQL injection, Secret laboratory, Webmin exploit practice).

## 3. Unit, order and zone (`kypo_source.py`)

* **Run** = one sandbox file = one trainee's attempt at one training. Run id = `<training code>-<date>-s<sandbox>`
  (e.g. `jha-2021-05-25-s234`). A run is never split across folds.
* **Order** = UTC time of each record, ties broken by the record's line order in its file. The files group records by
  host, so file order is *not* command order; sorting by UTC interleaves the hosts correctly. Host clocks differ in
  timezone (attacker logs a local `+01:00`/`+02:00` offset, targets log `Z`); all are converted to UTC. A stamp with no
  timezone is refused.
* **Zone (machine)** = the host that **recorded** the command, resolved by its **IP** in the training's `topology.yml`:
  attacker→`attacker`, server/web/target→`server`, client→`client`. This is the same rule CasinoLimit uses (the
  machine of each step's own event). The four world zones are `(attacker, server, client, unused)`; KYPO sandboxes have
  at most three hosts, so the fourth zone is never occupied. Each training's topology is parsed from the zip and must
  equal the pinned table in `kypo_source.TOPOLOGY`.

This is the "যে যন্ত্রে চলেছে" (the machine it ran on) zone rule chosen on 2027‑01‑02, identical in spirit to CasinoLimit.

## 4. Label space and rules (`kypo_label.py`)

* **Label space = CasinoLimit's 66 parent techniques** (`casinolimit_real/out/vocab.json`). KYPO therefore shares one
  ATT&CK taxonomy with CasinoLimit, and the frozen encoder/world (NT = 66) read it with no change.
* A command's label is a **set** of techniques (a command may carry 0, 1, 2 or 3). The rule matches on the command's
  first token (its head; path, leading `./`, a leading `sudo`, and a trailing `.py/.sh/.rb/.pl` are stripped), then adds
  techniques from a small set of argument refinements (e.g. a path `/etc/shadow` adds Credential Access T1003). Inside
  Metasploit (`cmd_type == "msf-command"`) only `use …exploit…`/`exploit`/`run` (→ T1210 Exploitation of Remote
  Services) and `search`/`show`/`info`/`check` (→ T1046+T1595) carry a technique; `set`/`use auxiliary`/`sessions`/
  `options`/`connect`/`back` are configuration and carry none.
* The rule **mirrors CasinoLimit's measured head→technique conventions** (the modal mapping the CasinoLimit authors'
  labels produce per command head), extended to KYPO-only tools in the **same** taxonomy (e.g. `john`,`hashcat`,
  `ssh2john`,`hydra` → Brute Force T1110; `nmap`,`nikto`,`wpscan` → T1046+T1595; `sqlmap` → T1210).
* A command that would need a technique **outside the 66** is left **unlabelled** by design — it never invents a 67th
  technique. The two cases that matter: a bash exploit launcher (`python CVE…`, `./webmin.sh`) would be ATT&CK T1203
  (Exploitation for Client Execution), and a web-app exploit would be T1190 (Exploit Public-Facing Application); neither
  is in CasinoLimit's 66, so both stay unlabelled on the bash side (the equivalent inside Metasploit is labelled T1210,
  which *is* in the 66). The audit counts these.

`kypo_label.verify()` checks that every technique any rule can emit is one of the 66.

## 5. Measured coverage (rule labeller 0.1 DRAFT, for review — not a frozen number)

On all 21,108 commands:

* **labelled 13,918 (65.9 %)**; labels per command 0:7,190 · 1:10,291 · 2:3,604 · 3:23.
* the rules use **30 of the 66** techniques on KYPO (KYPO is a narrower Linux‑CTF corpus than CasinoLimit).
* of the 7,190 unlabelled, **≈75 % are commands that carry no ATT&CK technique** (navigation `cd`/`pwd`, `exit`/`clear`/
  `man`/`help`, and 2,739 Metasploit configuration records `set`/`use`/`sessions`/`options`); most of the rest are
  **pasted private-key / base64 fragments** logged line-by-line as pseudo-commands, not real commands.

The top technique counts (T1083 file discovery 4,405; T1595+T1046 scanning ≈2,890; T1210 exploitation 1,325; T1110
brute force 1,248; T1059 execution 1,086; T1021 remote services 1,062; T1003 credentials 763; T1570 tool transfer 758)
trace a coherent CTF kill chain, consistent with CasinoLimit.

## 6. Declared limitations (before any model sees KYPO)

1. **Thesis-made labels.** Unlike CasinoLimit, KYPO labels are not author-provided. Mitigated by the frozen rule + the
   human κ check; KYPO is reported as verification only.
2. **No attacker goal.** KYPO records no goal, exactly like CasinoLimit. v3's `privesc` goal rule (Privilege
   Escalation technique on the target machine) applies unchanged; P1 is expected to be near the floor, as on CasinoLimit.
3. **Exploit launchers unlabelled on the bash side** (T1203/T1190 not in the 66). This undercounts "exploitation" on
   trainings driven from bash scripts rather than Metasploit. Declared, not hidden.
4. **Pasted multi-line content** (SSH keys, base64) appears as separate pseudo-commands and inflates run length. A
   future cleanup may collapse it; the frozen step builder (Step 3b) will state whether it did.
5. **Timezone/clock skew** between hosts: 33 of 275 files have at least one out-of-order pair across hosts; UTC
   conversion plus the line-order tie-break fixes ordering within a host. A handful of target-host clocks drift up to a
   few minutes from the attacker's; this can misorder adjacent cross-host commands but not the overall sequence.

## 7. Human double-labelling (Apurba + Tushit)

* `kypo_audit.py … --out DIR` writes `DIR/sample.tsv`: **400 commands**, stratified by training (exact Hamilton quota)
  and spread across command heads, deterministic (seed `30110202`, declared here before drawing). Columns: the command,
  the rule's own label, and two empty columns `labeller_A`, `labeller_B`.
* Each person fills **their** column independently, without seeing the other's, writing a space-separated set of
  technique ids (e.g. `T1046 T1595`) or `-` for no technique. They may use the rule label as a hint but must decide
  themselves.
* `kypo_audit.py … --kappa DIR/sample.filled.tsv` reports exact-set agreement, Cohen's κ (set-as-category), mean
  per-technique κ and mean Jaccard. **Target: mean per-technique κ ≥ 0.70.** If it is below target, the rule and the
  protocol are revised and the sample re-labelled; the revision is recorded here before re-drawing.

## 8. Files

| File | What it is |
|---|---|
| `kypo_source.py` | reads the zip: integrity, topology check, UTC order, zone by IP. Reads only. |
| `kypo_label.py` | the frozen rule labeller (command → technique set over the 66). |
| `kypo_audit.py` | coverage audit, the 400-command sample sheet, and the κ calculation. |
| `test_kypo.py` | self-test (determinism, zone rule, vocabulary, κ maths, sample size). |
| `LABELING_PROTOCOL.md` | this document. |

Not built yet (Step 3b, after this protocol is frozen): the KYPO step builder (writes `out/steps.jsonl` + `vocab.json`
in the CasinoLimit format), the split (by trainee, stratified by training), and the v3 world wrapper.
