# KYPO third-dataset labelling protocol (EEMARL v3, Step 3) — FROZEN

**Status: FROZEN 2027‑01‑02.** This document and the rule labeller it governs are fixed. Any change from here on is a
new, separately recorded revision (noted in Section 9) — never a silent edit. It defines how raw KYPO shell commands
become the same kind of labelled, zoned, time-ordered step corpus as `casinolimit_real/out/steps.jsonl`, so the frozen
CL‑D1.0 world and encoder read it unchanged.

**Frozen artifacts** (SHA‑256 over LF‑normalised bytes, so the hash is independent of Git's line-ending checkout):

| File | SHA‑256 (LF-normalised) |
|---|---|
| `kypo_source.py` | `04f71d5db1732798407eb904ff949a2dd277ffdd5ccfb7c2bb21cf65717fc509` |
| `kypo_label.py`  | `746ba2bb71b737234342cca569f5634c0190eb0941484c8d32017321187c2631` |
| `kypo_audit.py`  | `8614b2619ec70c069dd5962255bbab8d34c41012cf6221cdb952a14eb4a7c8ba` |
| `test_kypo.py`   | `937e3da9bf73810f9b6ed42ba1071248a78e8ff958f2cd3dced914e3d89b8333` |

Verify with: `python -I -c "import hashlib; print(hashlib.sha256(open('kypo_label.py','rb').read().replace(b'\r\n',b'\n')).hexdigest())"`.
The self-test (`test_kypo.py`) passed 25/25 at freeze time. The coverage numbers in Section 5 were measured against the
pinned `data.zip` (Section 2) at freeze time and do not change unless a Section 9 revision re-measures them.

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
* 267 sandbox command files (plus 7 `topology.yml` and 1 readme = 275 zip entries), 21,108 command records, 7 training
  scenarios (House of cards, Junior hacker, Junior hacker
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
  Metasploit (`cmd_type == "msf-command"`, **labeller 1.1**) `use …(exploit|backdoor|auth_bypass|libssh|webmin|cve)…`/
  `exploit`/`run` → T1210 (Exploitation of Remote Services), and `db_nmap` → T1046+T1595 (it runs nmap); everything else
  — browsing the module DB (`search`/`show`/`info`/`check`), listing the workspace (`hosts`/`services`), and
  configuration/navigation (`set`/`use auxiliary`/`sessions`/`options`/`connect`/`back`) — carries none. (In 1.0,
  `search`/`show`/`info`/`check` were wrongly mapped to T1046+T1595; §9 revision 3 corrected this — there is no
  CasinoLimit msf convention to mirror, and browsing the module database is not network scanning.)
* The rule **mirrors CasinoLimit's measured head→technique conventions** (the modal mapping the CasinoLimit authors'
  labels produce per command head), extended to KYPO-only tools in the **same** taxonomy (e.g. `john`,`hashcat`,
  `ssh2john`,`hydra` → Brute Force T1110; `nmap`,`nikto`,`wpscan` → T1046+T1595; `sqlmap` → T1210). The `nmap`/`ping`
  choice to include **Active Scanning T1595** was checked against CasinoLimit's own author labels and is faithful:
  CasinoLimit `nmap` → T1046 (499) / T1595 (506), `ping` → T1018 (140) / T1595 (141). Dropping T1595 would make KYPO use
  a *different* convention from CasinoLimit and break the cross-corpus comparison, so it is kept on purpose.
* A command that would need a technique **outside the 66** is left **unlabelled** by design — it never invents a 67th
  technique. The two cases that matter: a bash exploit launcher (`python CVE…`, `./webmin.sh`) would be ATT&CK T1203
  (Exploitation for Client Execution), and a web-app exploit would be T1190 (Exploit Public-Facing Application); neither
  is in CasinoLimit's 66, so both stay unlabelled on the bash side (the equivalent inside Metasploit is labelled T1210,
  which *is* in the 66). The audit counts these.

`kypo_label.verify()` checks that every technique any rule can emit is one of the 66.

## 5. Measured coverage (rule labeller 1.1, frozen 2027‑01‑02)

On all 21,108 commands of the pinned `data.zip`:

* **labelled 12,929 (61.3 %)**; labels per command 0:8,179 · 1:10,347 · 2:2,559 · 3:23. (1.0 was 65.9 %; the drop is
  the 1.1 msf-browse fix — `search`/`show`/`info`/`check` are now correctly unlabelled.)
* the rules use **30 of the 66** techniques on KYPO (KYPO is a narrower Linux‑CTF corpus than CasinoLimit).
* of the 8,179 unlabelled, the great majority are commands that carry no ATT&CK technique (navigation `cd`/`pwd`,
  `exit`/`clear`/`man`/`help`, and Metasploit configuration/browsing `set`/`use`/`sessions`/`options`/`show`/`search`/
  `check`); most of the rest are **pasted private-key / base64 fragments** logged line-by-line as pseudo-commands, not
  real commands.

The top technique counts (T1083 file discovery 4,405; T1595 active scanning 1,847; T1046 service discovery 1,833;
T1210 exploitation 1,381; T1110 brute force 1,248; T1059 execution 1,086; T1021 remote services 1,062; T1003
credentials 763; T1570 tool transfer 758) trace a coherent CTF kill chain, consistent with CasinoLimit.

## 6. Declared limitations (before any model sees KYPO)

1. **Thesis-made labels, validated only by an AI cross-check (not human inter-rater).** Unlike CasinoLimit, KYPO labels
   are not author-provided. The human double-labelling originally planned in §7 was **waived by decision on 2027‑01‑02**
   (§9 revision 2); it was replaced by an independent AI labelling scheme whose agreement with the frozen rule is the
   only validation (`human_label/CROSSCHECK.md`: mean per-technique κ 0.594, below the 0.70 bar; exact-set 0.787,
   Jaccard 0.823). This is weaker than independent human raters and does **not** clear the 0.70 bar, so **no headline
   KYPO claim rests on label quality**; KYPO is reported as verification only and this limitation is stated wherever its
   labels are used.
2. **No attacker goal.** KYPO records no goal, exactly like CasinoLimit. v3's `privesc` goal rule (Privilege
   Escalation technique on the target machine) applies unchanged; P1 is expected to be near the floor, as on CasinoLimit.
3. **Exploit launchers unlabelled on the bash side** (T1203/T1190 not in the 66). This undercounts "exploitation" on
   trainings driven from bash scripts rather than Metasploit. Declared, not hidden.
4. **Pasted multi-line content** (SSH keys, base64) appears as separate pseudo-commands and inflates run length. A
   future cleanup may collapse it; the frozen step builder (Step 3b) will state whether it did.
5. **Timezone/clock skew** between hosts: 33 of the 267 command files have at least one out-of-order pair across hosts;
   UTC conversion plus the line-order tie-break fixes ordering within a host. A handful of target-host clocks drift up to
   a few minutes from the attacker's; this can misorder adjacent cross-host commands but not the overall sequence.

## 7. Label validation

**Decision 2027‑01‑02 (§9 revision 2):** the human double-labelling below was **waived**; neither Apurba nor Tushit
labels the sample. Validation is instead the **AI independent cross-check** of §7b. The human procedure is kept on
record as the stronger check that was not performed, and may be run later.

### 7a. Human double-labelling (planned, NOT performed)

* `kypo_audit.py … --out DIR` writes `DIR/sample.tsv`: **400 commands**, stratified by training (exact Hamilton quota)
  and spread across command heads, deterministic (seed `30110202`, declared here before drawing). Columns: the command,
  the rule's own label, and two empty columns `labeller_A`, `labeller_B`.
* Each person fills **their** column independently, without seeing the other's, writing a space-separated set of
  technique ids (e.g. `T1046 T1595`) or `-` for no technique. They may use the rule label as a hint but must decide
  themselves.
* `kypo_audit.py … --kappa DIR/sample.filled.tsv` reports exact-set agreement, Cohen's κ (set-as-category), mean
  per-technique κ and mean Jaccard. **Target: mean per-technique κ ≥ 0.70.** If it is below target, the rule and the
  protocol are revised and the sample re-labelled; the revision is recorded here before re-drawing.

### 7b. AI independent cross-check (performed 2027‑01‑02)

* `kypo_crosscheck.py` is a **second labelling scheme written independently from ATT&CK semantics** (version
  `kypo independent cross-check scheme 1.0`), over the same 66 techniques. `python -I kypo_crosscheck.py DIR/sample.tsv`
  compares it against the frozen rule using the **same κ maths** as §7a (it builds a throwaway sheet with
  `labeller_A` = rule, `labeller_B` = scheme, and calls `kypo_audit.kappa`).
* **This is weaker than independent human raters and is not a substitute for them:** both schemes share one author, so
  it cannot detect shared conceptual bias, and both are deterministic. It is an AI self-consistency / code-review check,
  reported as such, never as "human κ".
* Result against labeller **1.1** (400-command sample): exact-set agreement **0.787**, Cohen's κ **0.726**, mean
  per-technique κ **0.594** (below the 0.70 bar), mean Jaccard **0.823**; 85/400 disagreements. (Against 1.0 it was
  0.738 / 0.669 / 0.582 / 0.773, 105 disagreements; the 1.1 msf-browse fix removed ~20.) The remaining disagreements
  are localised to a few conventions where the **frozen rule is faithful to CasinoLimit and the cross-check scheme is
  not** (Active Scanning T1595 on nmap/ping ≈ 25 cases — CasinoLimit uses T1595 here, see §4), plus genuinely contested
  choices (bash exploit launcher T1059-vs-T1210; editing `nano` T1083-vs-none; private-key T1003-vs-T1552). Full
  write-up and table: `human_label/CROSSCHECK.md` + `CROSSCHECK.json`.
* **The bar is not cleared, and after the 1.1 revision the cross-check is no longer fully independent** (the rule was
  revised partly in response to the first cross-check, §9 revision 3). Because the check is not human it could not clear
  the bar as headline evidence regardless; it is used only to show the labels are mostly stable under independent
  re-derivation and to locate the contested command classes. `kypo_crosscheck.py` is **not part of the frozen set** (it
  may be revised); the frozen rule (the four pinned files) is validated by its own 25/25 self-test.

## 8. Files

| File | What it is |
|---|---|
| `kypo_source.py` | reads the zip: integrity, topology check, UTC order, zone by IP. Reads only. |
| `kypo_label.py` | the frozen rule labeller (command → technique set over the 66). |
| `kypo_audit.py` | coverage audit, the 400-command sample sheet, and the κ calculation. |
| `test_kypo.py` | self-test (determinism, zone rule, vocabulary, κ maths, sample size). |
| `kypo_crosscheck.py` | the independent AI cross-check scheme (§7b). **NOT frozen** — may be revised. |
| `human_label/CROSSCHECK.md` / `.json` | the cross-check write-up and machine-readable result. |
| `LABELING_PROTOCOL.md` | this document. |

Not built yet (Step 3b, now that this protocol is frozen): the KYPO step builder (writes `out/steps.jsonl` +
`vocab.json` in the CasinoLimit format), the split (by trainee, stratified by training), and the v3 world wrapper.

## 9. Revision log

A frozen protocol is not edited silently. Each change is a dated entry here with what changed and why; code-file
changes re-pin the Section-header SHA table.

* **2027‑01‑02 — freeze (rule labeller 1.0).** Initial freeze. Corrected the file count to 267 sandbox command files
  (275 zip entries = 267 command files + 7 `topology.yml` + 1 readme) from an earlier "275 sandbox files" wording; no
  rule or measured number changed. SHA table pinned.
* **2027‑01‑02 — revision 2: human labelling waived; AI cross-check substituted.** By user decision the §7 human
  double-labelling (Apurba + Tushit) is not performed. Validation is now the AI independent cross-check of §7b
  (`kypo_crosscheck.py`, exploratory, not frozen), which yields mean per-technique κ 0.582 — **below the 0.70 bar**. §6
  limitation 1 and §7 updated to say so; no frozen code file changed. This weakens KYPO's label validation: KYPO remains
  verification-only and no headline claim may rest on its label quality.
* **2027‑01‑02 — revision 3: rule → labeller 1.1 (one msf fix).** The first cross-check flagged that Metasploit
  *browsing* (`search`/`show`/`info`/`check`) was mapped to T1046+T1595; since there is no CasinoLimit msf convention to
  mirror and browsing the module DB is not scanning, 1.1 maps it to **none** (and `use …auth_bypass/libssh/webmin/cve`
  → T1210, `db_nmap` → T1046+T1595). Checked against CasinoLimit's own labels: the rule's T1595-on-nmap/ping and
  T1059-on-bash-exploit conventions are **faithful to CasinoLimit**, so they were **kept** — revising them toward the
  cross-check would break the cross-corpus comparison. Effect: coverage 65.9 % → 61.3 %; cross-check κ 0.582 → 0.594.
  `kypo_label.py` SHA re-pinned (`746ba2bb…`); 25/25 self-test re-run and passes. After this revision the cross-check is
  no longer fully independent of the rule (§7b).
